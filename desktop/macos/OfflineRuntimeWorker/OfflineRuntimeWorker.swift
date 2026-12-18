import CryptoKit
import Darwin
import Foundation
import Security

enum OfflineRuntimeWorker {
  private static let maximumCommandOutputBytes = 256 * 1024
  private static let terminationGraceNanoseconds: UInt64 = 250_000_000

  private enum CommandResult {
    case succeeded
    case failed
    case timedOut
    case cancelled
    case outputLimit
    case launchFailed
  }

  private static let cancellationLock = NSLock()
  private static var cancellationRequested = false
  private static var terminationSignalSource: DispatchSourceSignal?

  private static func effectiveEntitlement(_ task: SecTask, _ name: String) -> Bool {
    guard let value = SecTaskCopyValueForEntitlement(task, name as CFString, nil) else {
      return false
    }
    return (value as? Bool) == true
  }

  private static func signingTeamIdentifier() -> String? {
    guard let executableURL = Bundle.main.executableURL else {
      return nil
    }

    var staticCode: SecStaticCode?
    guard SecStaticCodeCreateWithPath(
      executableURL as CFURL,
      SecCSFlags(),
      &staticCode
    ) == errSecSuccess,
    let staticCode else {
      return nil
    }

    var signingInformation: CFDictionary?
    guard SecCodeCopySigningInformation(
      staticCode,
      SecCSFlags(rawValue: kSecCSSigningInformation),
      &signingInformation
    ) == errSecSuccess,
    let information = signingInformation as? [String: Any] else {
      return nil
    }

    return OfflineRuntimeWorkerProtocol.teamIdentifier(
      fromCodeSigningInformation: information
    )
  }

  static func main(arguments: [String]) -> Never {
    guard let task = SecTaskCreateFromSelf(nil) else {
      if let response = OfflineRuntimeWorkerProtocol.response(
        arguments: arguments,
        entitlementProbeAvailable: false,
        managedPythonProbeStatus: .notRun
      ) {
        FileHandle.standardOutput.write(response)
        exit(EXIT_SUCCESS)
      }
      FileHandle.standardError.write(Data("worker entitlement probe unavailable\n".utf8))
      exit(78)
    }

    if arguments.count == 2, arguments[1] == "--execute-request" {
      let response = executeRequest(
        workerExecutableURL: URL(fileURLWithPath: arguments[0]),
        teamIdentifier: signingTeamIdentifier(),
        sandboxEnabled: effectiveEntitlement(task, "com.apple.security.app-sandbox"),
        sandboxInherited: effectiveEntitlement(task, "com.apple.security.inherit"),
        networkClientEnabled: effectiveEntitlement(task, "com.apple.security.network.client")
      )
      guard let response else {
        FileHandle.standardError.write(Data("invalid worker execution request\n".utf8))
        exit(64)
      }
      FileHandle.standardOutput.write(response)
      exit(EXIT_SUCCESS)
    }

    let sandboxEnabled = effectiveEntitlement(task, "com.apple.security.app-sandbox")
    let sandboxInherited = effectiveEntitlement(task, "com.apple.security.inherit")
    let networkClientEnabled = effectiveEntitlement(task, "com.apple.security.network.client")
    // Do not launch even the fixed Python version probe unless the Worker has
    // the required effective sandbox and network-denial posture.
    let workerExecutableURL = URL(fileURLWithPath: arguments[0])
    let pythonProbeStatus: OfflineRuntimeWorkerProtocol.ManagedPythonProbeStatus
    if sandboxEnabled && sandboxInherited && !networkClientEnabled {
      pythonProbeStatus = OfflineRuntimeWorkerProtocol.managedPythonRuntimeProbe(
        workerExecutableURL: workerExecutableURL
      )
    } else {
      pythonProbeStatus = .notRun
    }
    let bundleFailureCode = pythonProbeStatus == .bundleInvalid
      ? OfflineRuntimeWorkerProtocol.managedPythonBundleValidationFailure(
          workerExecutableURL: workerExecutableURL
        )?.rawValue
      : nil
    let response = OfflineRuntimeWorkerProtocol.response(
      arguments: arguments,
      entitlementProbeAvailable: true,
      sandboxEnabled: sandboxEnabled,
      sandboxInherited: sandboxInherited,
      networkClientEnabled: networkClientEnabled,
      managedPythonProbeStatus: pythonProbeStatus,
      managedPythonBundleFailureCode: bundleFailureCode
    )
    guard let response else {
      FileHandle.standardError.write(Data("unsupported worker invocation\n".utf8))
      exit(64)
    }
    FileHandle.standardOutput.write(response)
    exit(EXIT_SUCCESS)
  }

  private static func executeRequest(
    workerExecutableURL: URL,
    teamIdentifier: String?,
    sandboxEnabled: Bool,
    sandboxInherited: Bool,
    networkClientEnabled: Bool
  ) -> Data? {
    // Decode the bounded, request-bound envelope before reporting preflight
    // failures. This keeps invalid input fail-closed while avoiding an opaque
    // non-zero Worker process exit for a valid command request.
    guard let requestData = readBoundedStandardInput(),
          let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command != .probe else {
      return nil
    }

    let startedAt = DispatchTime.now().uptimeNanoseconds
    if let failureCode = OfflineRuntimeWorkerProtocol.executionPreflightFailureCode(
      sandboxEnabled: sandboxEnabled,
      sandboxInherited: sandboxInherited,
      networkClientEnabled: networkClientEnabled,
      trustedServiceParent: isTrustedServiceParent(teamIdentifier: teamIdentifier)
    ) {
      return encodeResponse(
        request: request,
        status: .failed,
        errorCode: failureCode,
        startedAt: startedAt
      )
    }
    let deadline = startedAt.addingReportingOverflow(
      UInt64(request.timeoutSeconds) * 1_000_000_000
    )
    guard !deadline.overflow else {
      return encodeResponse(
        request: request,
        status: .failed,
        errorCode: "worker_timeout_invalid",
        startedAt: startedAt
      )
    }
    installTerminationSignalHandler()
    let workspace = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)

    guard OfflineRuntimeWorkerProtocol.managedPythonRuntimeLaunches(
      workerExecutableURL: workerExecutableURL,
      pythonVersion: request.pythonVersion
    ) else {
      let cancelled = isCancellationRequested()
      let timedOut = DispatchTime.now().uptimeNanoseconds >= deadline.partialValue
      return encodeResponse(
        request: request,
        status: cancelled ? .cancelled : .failed,
        errorCode: cancelled
          ? "worker_cancelled"
          : (timedOut ? "worker_command_timed_out" : "managed_python_unavailable"),
        startedAt: startedAt
      )
    }

    guard let invocations = OfflineRuntimeWorkerProtocol.commandInvocations(
      for: request,
      workerExecutableURL: workerExecutableURL,
      workspaceURL: workspace
    ) else {
      return encodeResponse(
        request: request,
        status: .failed,
        errorCode: "worker_stage_or_command_invalid",
        startedAt: startedAt
      )
    }

    if request.command == .installWheels,
       !verifyWheelInventory(
        request.wheels,
        wheelhouseURL: workspace.appendingPathComponent("wheels", isDirectory: true),
        deadlineNanoseconds: deadline.partialValue
       ) {
      let cancelled = isCancellationRequested()
      let timedOut = DispatchTime.now().uptimeNanoseconds >= deadline.partialValue
      return encodeResponse(
        request: request,
        status: cancelled ? .cancelled : .failed,
        errorCode: cancelled
          ? "worker_cancelled"
          : (timedOut ? "worker_command_timed_out" : "worker_wheel_inventory_invalid"),
        startedAt: startedAt
      )
    }

    for invocation in invocations {
      if isCancellationRequested() {
        return encodeResponse(
          request: request,
          status: .cancelled,
          errorCode: "worker_cancelled",
          startedAt: startedAt
        )
      }
      let result = run(
        invocation,
        deadlineNanoseconds: deadline.partialValue
      )
      switch result {
      case .succeeded:
        continue
      case .failed, .launchFailed:
        return encodeResponse(
          request: request,
          status: .failed,
          errorCode: "worker_command_failed",
          startedAt: startedAt
        )
      case .timedOut:
        return encodeResponse(
          request: request,
          status: .failed,
          errorCode: "worker_command_timed_out",
          startedAt: startedAt
        )
      case .cancelled:
        return encodeResponse(
          request: request,
          status: .cancelled,
          errorCode: "worker_cancelled",
          startedAt: startedAt
        )
      case .outputLimit:
        return encodeResponse(
          request: request,
          status: .failed,
          errorCode: "worker_command_output_limit",
          startedAt: startedAt
        )
      }
    }

    if isCancellationRequested() {
      return encodeResponse(
        request: request,
        status: .cancelled,
        errorCode: "worker_cancelled",
        startedAt: startedAt
      )
    }
    if DispatchTime.now().uptimeNanoseconds >= deadline.partialValue {
      return encodeResponse(
        request: request,
        status: .failed,
        errorCode: "worker_command_timed_out",
        startedAt: startedAt
      )
    }
    return encodeResponse(
      request: request,
      status: .succeeded,
      errorCode: nil,
      startedAt: startedAt
    )
  }

  private static func encodeResponse(
    request: OfflineRuntimeWorkerProtocol.Request,
    status: OfflineRuntimeWorkerProtocol.Status,
    errorCode: String?,
    startedAt: UInt64
  ) -> Data? {
    let elapsed = DispatchTime.now().uptimeNanoseconds &- startedAt
    let milliseconds = Int(min(elapsed / 1_000_000, UInt64(Int.max)))
    let response = OfflineRuntimeWorkerProtocol.Response(
      schemaVersion: OfflineRuntimeWorkerProtocol.protocolVersion,
      requestID: request.requestID,
      worker: OfflineRuntimeWorkerProtocol.identity,
      command: request.command,
      status: status,
      errorCode: errorCode,
      elapsedMilliseconds: milliseconds
    )
    return OfflineRuntimeWorkerProtocol.encodeResponse(response)
  }

  private static func readBoundedStandardInput() -> Data? {
    OfflineRuntimeWorkerProtocol.collectBoundedRequestInput {
      try FileHandle.standardInput.read(
        upToCount: min(4096, OfflineRuntimeWorkerProtocol.maximumRequestBytes + 1)
      )
    }
  }

  private static func isTrustedServiceParent(teamIdentifier: String?) -> Bool {
    guard let teamIdentifier,
          teamIdentifier.range(of: "^[A-Z0-9]{10}$", options: .regularExpression) != nil else {
      return false
    }

    let requirementText = [
      "anchor apple generic and identifier \"dev.miladshz.myagent.OfflineRuntimeService\" and",
      "certificate leaf[subject.OU] = \"\(teamIdentifier)\"",
    ].joined(separator: " ")
    var requirement: SecRequirement?
    guard SecRequirementCreateWithString(
      requirementText as CFString,
      SecCSFlags(),
      &requirement
    ) == errSecSuccess,
    let requirement else {
      return false
    }

    let attributes = [
      kSecGuestAttributePid: NSNumber(value: getppid()),
    ] as CFDictionary
    var parentCode: SecCode?
    guard SecCodeCopyGuestWithAttributes(
      nil,
      attributes,
      SecCSFlags(),
      &parentCode
    ) == errSecSuccess,
    let parentCode else {
      return false
    }
    return SecCodeCheckValidity(
      parentCode,
      SecCSFlags(rawValue: kSecCSStrictValidate),
      requirement
    ) == errSecSuccess
  }

  private static func installTerminationSignalHandler() {
    cancellationLock.withLock {
      guard terminationSignalSource == nil else { return }
      signal(SIGTERM, SIG_IGN)
      let source = DispatchSource.makeSignalSource(
        signal: SIGTERM,
        queue: DispatchQueue.global(qos: .userInitiated)
      )
      source.setEventHandler {
        cancellationLock.withLock {
          cancellationRequested = true
        }
      }
      terminationSignalSource = source
      source.resume()
    }
  }

  private static func isCancellationRequested() -> Bool {
    cancellationLock.withLock { cancellationRequested }
  }

  private static func verifyWheelInventory(
    _ wheels: [OfflineRuntimeWorkerProtocol.WheelDescriptor],
    wheelhouseURL: URL,
    deadlineNanoseconds: UInt64
  ) -> Bool {
    let directoryFD = wheelhouseURL.path.withCString {
      open($0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard directoryFD >= 0 else { return false }
    defer { _ = close(directoryFD) }

    var directoryMetadata = stat()
    guard fstat(directoryFD, &directoryMetadata) == 0,
          (directoryMetadata.st_mode & S_IFMT) == S_IFDIR,
          directoryMetadata.st_uid == geteuid(),
          (directoryMetadata.st_mode & 0o777) == 0o700 else {
      return false
    }

    for wheel in wheels {
      if isCancellationRequested()
        || DispatchTime.now().uptimeNanoseconds >= deadlineNanoseconds {
        return false
      }
      let descriptor = wheel.filename.withCString {
        openat(directoryFD, $0, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
      }
      guard descriptor >= 0 else { return false }
      defer { _ = close(descriptor) }

      var metadata = stat()
      guard fstat(descriptor, &metadata) == 0,
            (metadata.st_mode & S_IFMT) == S_IFREG,
            metadata.st_uid == geteuid(),
            metadata.st_nlink == 1,
            (metadata.st_mode & 0o777) == 0o600,
            metadata.st_size >= 0,
            UInt64(metadata.st_size) == wheel.sizeBytes else {
        return false
      }

      var hasher = SHA256()
      var buffer = [UInt8](repeating: 0, count: 1024 * 1024)
      var total: UInt64 = 0
      while true {
        if isCancellationRequested()
          || DispatchTime.now().uptimeNanoseconds >= deadlineNanoseconds {
          return false
        }
        let count = buffer.withUnsafeMutableBufferPointer { bytes in
          read(descriptor, bytes.baseAddress, bytes.count)
        }
        if count < 0 && errno == EINTR { continue }
        guard count >= 0 else { return false }
        if count == 0 { break }
        let (nextTotal, overflow) = total.addingReportingOverflow(UInt64(count))
        guard !overflow, nextTotal <= wheel.sizeBytes else { return false }
        hasher.update(data: Data(buffer.prefix(count)))
        total = nextTotal
      }
      let digest = hasher.finalize().map { String(format: "%02x", $0) }.joined()
      guard total == wheel.sizeBytes, digest == wheel.sha256 else { return false }
    }
    return true
  }

  private static func run(
    _ invocation: OfflineRuntimeWorkerProtocol.CommandInvocation,
    deadlineNanoseconds: UInt64
  ) -> CommandResult {
    let currentDirectory = URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
    let requestedDirectory = URL(fileURLWithPath: invocation.workingDirectoryPath)
    guard currentDirectory.resolvingSymlinksInPath().standardizedFileURL
      == requestedDirectory.resolvingSymlinksInPath().standardizedFileURL else {
      return .launchFailed
    }

    var stdoutPipe = [Int32](repeating: -1, count: 2)
    var stderrPipe = [Int32](repeating: -1, count: 2)
    guard pipe(&stdoutPipe) == 0, pipe(&stderrPipe) == 0 else {
      closePipe(stdoutPipe)
      closePipe(stderrPipe)
      return .launchFailed
    }
    let nullInput = open("/dev/null", O_RDONLY | O_CLOEXEC)
    guard nullInput >= 0 else {
      closePipe(stdoutPipe)
      closePipe(stderrPipe)
      return .launchFailed
    }
    defer { _ = close(nullInput) }

    for descriptor in [stdoutPipe[0], stderrPipe[0]] {
      let flags = fcntl(descriptor, F_GETFL)
      if flags < 0 || fcntl(descriptor, F_SETFL, flags | O_NONBLOCK) < 0 {
        closePipe(stdoutPipe)
        closePipe(stderrPipe)
        return .launchFailed
      }
    }

    var actions: posix_spawn_file_actions_t? = nil
    guard posix_spawn_file_actions_init(&actions) == 0 else {
      closePipe(stdoutPipe)
      closePipe(stderrPipe)
      return .launchFailed
    }
    defer { posix_spawn_file_actions_destroy(&actions) }
    var attributes: posix_spawnattr_t? = nil
    guard posix_spawnattr_init(&attributes) == 0 else {
      closePipe(stdoutPipe)
      closePipe(stderrPipe)
      return .launchFailed
    }
    defer { posix_spawnattr_destroy(&attributes) }

    let actionResults = [
      posix_spawn_file_actions_adddup2(&actions, nullInput, STDIN_FILENO),
      posix_spawn_file_actions_adddup2(&actions, stdoutPipe[1], STDOUT_FILENO),
      posix_spawn_file_actions_adddup2(&actions, stderrPipe[1], STDERR_FILENO),
      posix_spawn_file_actions_addclose(&actions, stdoutPipe[0]),
      posix_spawn_file_actions_addclose(&actions, stderrPipe[0]),
      posix_spawn_file_actions_addclose(&actions, stdoutPipe[1]),
      posix_spawn_file_actions_addclose(&actions, stderrPipe[1]),
      posix_spawn_file_actions_addclose(&actions, nullInput),
    ]
    guard actionResults.allSatisfy({ $0 == 0 }),
          posix_spawnattr_setflags(&attributes, Int16(POSIX_SPAWN_SETPGROUP)) == 0,
          posix_spawnattr_setpgroup(&attributes, 0) == 0 else {
      closePipe(stdoutPipe)
      closePipe(stderrPipe)
      return .launchFailed
    }

    var argumentPointers = ([invocation.executablePath] + invocation.arguments)
      .map { strdup($0) } + [nil]
    var environmentPointers = invocation.environment.keys.sorted().map {
      strdup("\($0)=\(invocation.environment[$0] ?? "")")
    } + [nil]
    defer {
      argumentPointers.compactMap { $0 }.forEach { free($0) }
      environmentPointers.compactMap { $0 }.forEach { free($0) }
    }

    var processID: pid_t = 0
    let spawnResult = invocation.executablePath.withCString { executablePath in
      argumentPointers.withUnsafeMutableBufferPointer { arguments in
        environmentPointers.withUnsafeMutableBufferPointer { environment in
          posix_spawn(
            &processID,
            executablePath,
            &actions,
            &attributes,
            arguments.baseAddress,
            environment.baseAddress
          )
        }
      }
    }
    _ = close(stdoutPipe[1])
    stdoutPipe[1] = -1
    _ = close(stderrPipe[1])
    stderrPipe[1] = -1
    guard spawnResult == 0, processID > 0 else {
      closePipe(stdoutPipe)
      closePipe(stderrPipe)
      return .launchFailed
    }

    var stdoutBytes = 0
    var stderrBytes = 0
    var stdoutEOF = false
    var stderrEOF = false
    var childExited = false
    var childStatus: Int32 = 0
    var terminalResult: CommandResult?

    while !childExited || !stdoutEOF || !stderrEOF {
      if isCancellationRequested() {
        terminalResult = .cancelled
        break
      }
      if DispatchTime.now().uptimeNanoseconds >= deadlineNanoseconds {
        terminalResult = .timedOut
        break
      }

      var descriptors = [
        pollfd(fd: stdoutEOF ? -1 : stdoutPipe[0], events: Int16(POLLIN | POLLHUP), revents: 0),
        pollfd(fd: stderrEOF ? -1 : stderrPipe[0], events: Int16(POLLIN | POLLHUP), revents: 0),
      ]
      let pollResult = poll(&descriptors, nfds_t(descriptors.count), 50)
      if pollResult < 0 && errno != EINTR {
        terminalResult = .failed
        break
      }

      if !stdoutEOF,
         !drainOutput(
          descriptor: stdoutPipe[0],
          eof: &stdoutEOF,
          byteCount: &stdoutBytes
         ) {
        terminalResult = .outputLimit
        break
      }
      if !stderrEOF,
         !drainOutput(
          descriptor: stderrPipe[0],
          eof: &stderrEOF,
          byteCount: &stderrBytes
         ) {
        terminalResult = .outputLimit
        break
      }

      if !childExited {
        let waited = waitpid(processID, &childStatus, WNOHANG)
        if waited == processID {
          childExited = true
          if kill(-processID, 0) == 0 || errno != ESRCH {
            terminalResult = .failed
            break
          }
        } else if waited < 0 && errno != EINTR {
          terminalResult = .failed
          break
        }
      }
    }

    if let terminalResult {
      terminateProcessGroup(processID, childExited: childExited, childStatus: &childStatus)
      closePipe(stdoutPipe)
      closePipe(stderrPipe)
      return terminalResult
    }

    closePipe(stdoutPipe)
    closePipe(stderrPipe)
    // Darwin's wait-status macros are unavailable to Swift. POSIX encodes a
    // normal exit in the low seven bits and the exit code in bits 8...15.
    let exitedNormally = (childStatus & 0x7f) == 0
    let exitStatus = (childStatus >> 8) & 0xff
    guard childExited, exitedNormally, exitStatus == 0 else {
      return .failed
    }
    return .succeeded
  }

  private static func drainOutput(
    descriptor: Int32,
    eof: inout Bool,
    byteCount: inout Int
  ) -> Bool {
    var buffer = [UInt8](repeating: 0, count: 8192)
    while true {
      let count = buffer.withUnsafeMutableBufferPointer { bytes in
        read(descriptor, bytes.baseAddress, bytes.count)
      }
      if count > 0 {
        let (nextCount, overflow) = byteCount.addingReportingOverflow(count)
        guard !overflow, nextCount <= maximumCommandOutputBytes else { return false }
        byteCount = nextCount
        continue
      }
      if count == 0 {
        eof = true
        return true
      }
      if errno == EINTR { continue }
      if errno == EAGAIN || errno == EWOULDBLOCK { return true }
      return false
    }
  }

  private static func terminateProcessGroup(
    _ processID: pid_t,
    childExited: Bool,
    childStatus: inout Int32
  ) {
    _ = kill(-processID, SIGTERM)
    let graceDeadline = DispatchTime.now().uptimeNanoseconds
      &+ terminationGraceNanoseconds
    var exited = childExited
    while !exited && DispatchTime.now().uptimeNanoseconds < graceDeadline {
      let waited = waitpid(processID, &childStatus, WNOHANG)
      if waited == processID { exited = true }
      else if waited < 0 && errno != EINTR { exited = true }
      if !exited { usleep(10_000) }
    }
    _ = kill(-processID, SIGKILL)
    if !exited {
      while waitpid(processID, &childStatus, 0) < 0 && errno == EINTR {}
    }
  }

  private static func closePipe(_ descriptors: [Int32]) {
    for descriptor in descriptors where descriptor >= 0 {
      _ = close(descriptor)
    }
  }

  private static func isPrivateOwnedDirectory(_ url: URL) -> Bool {
    var metadata = stat()
    let result = url.path.withCString { lstat($0, &metadata) }
    return result == 0
      && (metadata.st_mode & S_IFMT) == S_IFDIR
      && metadata.st_uid == geteuid()
      && (metadata.st_mode & 0o777) == 0o700
  }
}

@main
enum OfflineRuntimeWorkerMain {
  static func main() {
    OfflineRuntimeWorker.main(arguments: CommandLine.arguments)
  }
}
