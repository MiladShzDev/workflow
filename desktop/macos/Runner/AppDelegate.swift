import Cocoa
import FlutterMacOS
import Security
import ApplicationServices
import CoreGraphics
import ScreenCaptureKit
import Darwin

/// Keeps one native capture reservation per Operation until its Task actually exits.
/// Cancellation signals the Task but never releases the reservation prematurely.
/// All access is confined to the Runner's main-actor capture handlers.
final class OperationVisualCaptureTaskRegistry {
  private var tasks: [String: Task<Void, Never>] = [:]

  func contains(_ operationID: String) -> Bool {
    tasks[operationID] != nil
  }

  func register(_ task: Task<Void, Never>, for operationID: String) {
    precondition(tasks[operationID] == nil, "A visual capture is already registered for this Operation.")
    tasks[operationID] = task
  }

  @discardableResult
  func cancel(_ operationID: String) -> Bool {
    guard let task = tasks[operationID] else { return false }
    task.cancel()
    return true
  }

  func finish(_ operationID: String) {
    tasks.removeValue(forKey: operationID)
  }

  /// Signals every outstanding capture to stop without releasing its reservation.
  /// Each reservation is removed only by that Task's defer after it exits.
  func cancelAll() {
    for task in tasks.values {
      task.cancel()
    }
  }
}

@main
class AppDelegate: FlutterAppDelegate {
  static func isOfflineRuntimeCapabilitiesDiagnosticInvocation(_ arguments: [String]) -> Bool {
    arguments.count == 2 && arguments[1] == "--offline-runtime-capabilities"
  }

  override func applicationDidFinishLaunching(_ notification: Notification) {
    if Self.isOfflineRuntimeHelperRelayInvocation(CommandLine.arguments) {
      runOfflineRuntimeHelperRelay(arguments: CommandLine.arguments)
    }

#if COMFYUI_ISOLATION_PROBE
    // This entry point exists only in the dedicated probe-enabled Release build.
    // Running the app normally (outside XCTest) makes launchd start the embedded
    // XPC service with its declared production entitlements, not XCTest additions.
    if CommandLine.arguments.count == 2,
       CommandLine.arguments[1] == "--comfyui-isolation-probe" {
      runComfyUIIsolationProbe()
      return
    }
#endif

    // The capability-only invocation must not initialize Flutter: Flutter startup
    // also initializes the normal Desktop/backend path and can require the Debug
    // local-client token. This diagnostic is deliberately independent of that path.
    guard Self.isOfflineRuntimeCapabilitiesDiagnosticInvocation(CommandLine.arguments) else {
      super.applicationDidFinishLaunching(notification)
      return
    }

    // Run from the sandboxed Runner process itself. The separately signed
    // OfflineRuntimeClient has the inherit entitlement and must not be launched
    // directly by Terminal as a standalone process.
    Task { @MainActor in
      do {
        let capabilities = try await OfflineRuntimeXPCClient().getCapabilities()
        let data = try OfflineRuntimeXPCClient.diagnosticJSONData(for: capabilities)
        FileHandle.standardOutput.write(data)
        FileHandle.standardOutput.write(Data([0x0a]))
        Darwin.exit(0)
      } catch {
        let code = OfflineRuntimeXPCClient.diagnosticErrorCode(for: error)
        FileHandle.standardError.write(Data("xpc_capability_probe_failed:\(code)\n".utf8))
        Darwin.exit(68)
      }
    }
  }
#if COMFYUI_ISOLATION_PROBE
  private func runComfyUIIsolationProbe() {
    Task {
      guard let teamIdentifier = Bundle.main.object(
        forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
      ) as? String,
      teamIdentifier.range(
        of: "^[A-Z0-9]{10}$",
        options: .regularExpression
      ) != nil else {
        FileHandle.standardError.write(Data("comfyui_probe_team_id_unavailable\\n".utf8))
        Darwin.exit(69)
      }

      do {
        let probe = try await ComfyUIHostXPCClient().runIsolationProbeEvidence()
        let evidence = probe.evidence
        let output = [
          "MYAGENT_COMFYUI_PROBE_PID=\\(evidence.processIdentifier)",
          "MYAGENT_COMFYUI_PROBE_PEER_PID=\\(probe.peerProcessIdentifier)",
          "MYAGENT_COMFYUI_TCP_SOCKET_ERRNO=\\(evidence.ipv4TCPSocketErrno)",
          "MYAGENT_COMFYUI_TCP_CONNECT_ERRNO=\\(evidence.ipv4TCPConnectErrno)",
        ].joined(separator: "\\n") + "\\n"
        FileHandle.standardOutput.write(Data(output.utf8))

        let networkDenied = evidence.ipv4TCPConnectErrno == EPERM
          || evidence.ipv4TCPConnectErrno == EACCES
        guard evidence.processIdentifier > 0,
              probe.peerProcessIdentifier == evidence.processIdentifier,
              evidence.processIdentifier != getpid(),
              evidence.bundleIdentifier == ComfyUIHostXPCClient.serviceName,
              evidence.teamIdentifier == teamIdentifier,
              evidence.unixSocketRoundTripSucceeded,
              evidence.ipv4TCPSocketErrno == 0,
              networkDenied,
              Self.comfyUIProbeServiceIdentityIsValid(
                pid: evidence.processIdentifier,
                teamIdentifier: teamIdentifier
              ) else {
          FileHandle.standardError.write(Data("comfyui_probe_evidence_rejected\\n".utf8))
          Darwin.exit(70)
        }
        Darwin.exit(0)
      } catch {
        FileHandle.standardError.write(Data("comfyui_probe_xpc_failed\\n".utf8))
        Darwin.exit(69)
      }
    }
  }

  private static func comfyUIProbeServiceIdentityIsValid(
    pid: Int32,
    teamIdentifier: String
  ) -> Bool {
    let attributes = [
      kSecGuestAttributePid: NSNumber(value: pid),
    ] as CFDictionary
    var guestCode: SecCode?
    guard SecCodeCopyGuestWithAttributes(
      nil,
      attributes,
      SecCSFlags(),
      &guestCode
    ) == errSecSuccess,
    let guestCode else {
      return false
    }

    let requirementText = [
      "anchor apple generic and identifier \\"dev.miladshz.myagent.ComfyUIHostService\\" and",
      "certificate leaf[subject.OU] = \\"\\(teamIdentifier)\\"",
    ].joined(separator: " ")
    var requirement: SecRequirement?
    guard SecRequirementCreateWithString(
      requirementText as CFString,
      SecCSFlags(),
      &requirement
    ) == errSecSuccess,
    let requirement,
    SecCodeCheckValidity(guestCode, SecCSFlags(), requirement) == errSecSuccess else {
      return false
    }

    var staticCode: SecStaticCode?
    guard SecCodeCopyStaticCode(
      guestCode,
      SecCSFlags(),
      &staticCode
    ) == errSecSuccess,
    let staticCode else {
      return false
    }
    var signingInformation: CFDictionary?
    guard SecCodeCopySigningInformation(
      staticCode,
      SecCSFlags(rawValue: kSecCSSigningInformation),
      &signingInformation
    ) == errSecSuccess,
    let values = signingInformation as? [String: Any] else {
      return false
    }
    return values["identifier"] as? String == ComfyUIHostXPCClient.serviceName
      && values["teamid"] as? String == teamIdentifier
  }
#endif

  /// The Debug Flutter engine prints `flutter: ...` lines to stdout while the nib
  /// loads, before the relay runs. In relay mode that stdout is the Helper's
  /// binary/JSON protocol stream, so the engine output is redirected to
  /// /dev/null and the original descriptor is kept for the relay only.
  private static var offlineRuntimeRelayStdoutDescriptor: Int32 = -1

  static func isolateOfflineRuntimeRelayStdoutIfNeeded() {
    guard offlineRuntimeRelayStdoutDescriptor < 0,
          isOfflineRuntimeHelperRelayInvocation(CommandLine.arguments) else {
      return
    }
    let saved = dup(STDOUT_FILENO)
    let null = open("/dev/null", O_WRONLY)
    guard saved >= 0, null >= 0, dup2(null, STDOUT_FILENO) >= 0 else {
      if saved >= 0 { close(saved) }
      if null >= 0 { close(null) }
      return
    }
    close(null)
    offlineRuntimeRelayStdoutDescriptor = saved
  }

  static func offlineRuntimeRelayStdoutHandle() -> FileHandle {
    offlineRuntimeRelayStdoutDescriptor >= 0
      ? FileHandle(fileDescriptor: offlineRuntimeRelayStdoutDescriptor, closeOnDealloc: false)
      : FileHandle.standardOutput
  }

  static let offlineRuntimeRelayMaximumHeaderBytes = 64 * 1024
  static let offlineRuntimeRelayMaximumInputBytes: UInt64 = 2 * 1024 * 1024 * 1024
  static let offlineRuntimeRelayMaximumOutputBytes: UInt64 =
    8 * 1024 * 1024 * 1024 + 8 * 1024 * 1024 + 4 * 1024

  static func offlineRuntimeRelayHeaderLength(prefix: Data) -> Int? {
    guard prefix.count == 4 else { return nil }
    let bytes = [UInt8](prefix)
    let length = (UInt32(bytes[0]) << 24)
      | (UInt32(bytes[1]) << 16)
      | (UInt32(bytes[2]) << 8)
      | UInt32(bytes[3])
    guard length > 0, length <= offlineRuntimeRelayMaximumHeaderBytes else {
      return nil
    }
    return Int(length)
  }

  static func isOfflineRuntimeRelayOutputWithinLimits(
    stdoutBytes: Int,
    stderrBytes: Int
  ) -> Bool {
    guard stdoutBytes >= 0, stderrBytes >= 0, stderrBytes <= 4_096 else {
      return false
    }
    return UInt64(stdoutBytes) <= offlineRuntimeRelayMaximumOutputBytes
  }

  static func isOfflineRuntimeRelayInputWithinLimits(
    payloadBytes: UInt64,
    expectedPayloadBytes: UInt64,
    command: String
  ) -> Bool {
    let maximum = command == "--transfer-wheelhouse"
      ? offlineRuntimeRelayMaximumInputBytes : 0
    return expectedPayloadBytes <= maximum && payloadBytes <= expectedPayloadBytes
  }

  /// Returns the Helper's own short reason token (for example
  /// `source_wheel_invalid`) when its first stderr line is a bounded
  /// `[a-z0-9_]` token. Anything else is ignored.
  static func offlineRuntimeRelayHelperReasonToken(stderr: Data) -> String? {
    guard stderr.count <= 4_096,
          let text = String(data: stderr, encoding: .ascii),
          let firstLine = text.split(whereSeparator: { $0.isNewline }).first else {
      return nil
    }
    let token = String(firstLine).trimmingCharacters(in: .whitespaces)
    guard token.range(of: "^[a-z0-9_]{1,48}$", options: .regularExpression) != nil else {
      return nil
    }
    return token
  }

  /// Maps why the relay rejected the Helper stream to a fixed, non-sensitive
  /// `offline_runtime_runner_[a-z0-9_]{1,80}` code the Backend can surface.
  static func offlineRuntimeRelayFailureCode(
    stdoutLimitExceeded: Bool,
    stderrLimitExceeded: Bool,
    stdoutWriteFailed: Bool,
    inputFailureKind: String?,
    helperExitStatus: Int32,
    helperStderr: Data
  ) -> String {
    if stdoutLimitExceeded { return "offline_runtime_runner_helper_stdout_limit" }
    if stderrLimitExceeded { return "offline_runtime_runner_helper_stderr_limit" }
    if stdoutWriteFailed { return "offline_runtime_runner_helper_stdout_write_failed" }
    if let inputFailureKind {
      if let reason = offlineRuntimeRelayHelperReasonToken(stderr: helperStderr) {
        return "offline_runtime_runner_helper_rejected_\(reason)"
      }
      return "offline_runtime_runner_helper_input_\(inputFailureKind)_exit_\(max(0, Int(helperExitStatus)))"
    }
    return "offline_runtime_runner_helper_stream_invalid"
  }

  static func isOfflineRuntimeHelperRelayInvocation(_ arguments: [String]) -> Bool {
    guard arguments.count == 4, arguments[1] == "--offline-runtime-helper" else {
      return false
    }
    let command = arguments[2]
    let stageID = arguments[3]
    return [
      "--transfer-wheelhouse", "--discard-stage",
      "--execute-command", "--collect-runtime-output",
    ].contains(command)
      && stageID.range(of: "^[0-9a-f]{32}$", options: .regularExpression) != nil
  }

  private func runOfflineRuntimeHelperRelay(arguments: [String]) -> Never {
    func fail(_ code: String, status: Int32 = 69) -> Never {
      FileHandle.standardError.write(Data("\(code)\n".utf8))
      Darwin.exit(status)
    }

    func readExactly(_ count: Int) throws -> Data? {
      var data = Data()
      while data.count < count {
        guard let chunk = try FileHandle.standardInput.read(
          upToCount: count - data.count
        ), !chunk.isEmpty else {
          return nil
        }
        data.append(chunk)
      }
      return data
    }

    guard Self.isOfflineRuntimeHelperRelayInvocation(arguments) else {
      fail("offline_runtime_runner_request_invalid", status: 64)
    }
    guard
      let teamID = Bundle.main.object(forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier") as? String,
      teamID.range(of: "^[A-Z0-9]{10}$", options: .regularExpression) != nil,
      let groupID = Bundle.main.object(forInfoDictionaryKey: "MyAgentOfflineRuntimeAppGroupIdentifier") as? String,
      groupID == "\(teamID).dev.miladshz.myagent.offline-runtime",
      let groupURL = FileManager.default.containerURL(
        forSecurityApplicationGroupIdentifier: groupID
      )
    else {
      fail("offline_runtime_runner_container_unavailable")
    }

    let helperURL = Bundle.main.bundleURL
      .appendingPathComponent("Contents/MacOS/OfflineRuntimeClient", isDirectory: false)
    do {
      let values = try helperURL.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey])
      let attributes = try FileManager.default.attributesOfItem(atPath: helperURL.path)
      let permissions = (attributes[.posixPermissions] as? NSNumber)?.intValue ?? 0
      guard values.isRegularFile == true,
            values.isSymbolicLink != true,
            permissions & 0o022 == 0,
            FileManager.default.isExecutableFile(atPath: helperURL.path) else {
        fail("offline_runtime_runner_helper_untrusted")
      }
    } catch {
      fail("offline_runtime_runner_helper_unavailable")
    }

    var signedHelper: SecStaticCode?
    var teamRequirement: SecRequirement?
    let requirementText = "certificate leaf[subject.OU] = \"\(teamID)\""
    guard SecStaticCodeCreateWithPath(
      helperURL as CFURL,
      SecCSFlags(),
      &signedHelper
    ) == errSecSuccess,
    let signedHelper,
    SecRequirementCreateWithString(
      requirementText as CFString,
      SecCSFlags(),
      &teamRequirement
    ) == errSecSuccess,
    let teamRequirement,
    SecStaticCodeCheckValidity(
      signedHelper,
      SecCSFlags(),
      teamRequirement
    ) == errSecSuccess else {
      fail("offline_runtime_runner_helper_signature_invalid")
    }

    // The relay protocol is a four-byte big-endian header length, bounded JSON
    // request, then an optional binary payload. The exact frame is forwarded to
    // the signed Helper; payload bytes are never accumulated in Runner memory.
    let prefix: Data
    let requestData: Data
    do {
      guard let readPrefix = try readExactly(4),
            let headerLength = Self.offlineRuntimeRelayHeaderLength(prefix: readPrefix),
            let readHeader = try readExactly(headerLength) else {
        fail("offline_runtime_runner_request_invalid", status: 64)
      }
      prefix = readPrefix
      requestData = readHeader
    } catch {
      fail("offline_runtime_runner_input_unavailable")
    }

    let command = arguments[2]
    let stageID = arguments[3]
    let requestObject = (try? JSONSerialization.jsonObject(with: requestData)) as? [String: Any]
    guard let requestObject,
          requestObject["stage_id"] as? String == stageID,
          (requestObject["schema_version"] as? NSNumber)?.intValue == 1 else {
      fail("offline_runtime_runner_request_invalid", status: 64)
    }
    let timeoutSeconds = (requestObject["timeout_seconds"] as? NSNumber)?.intValue ?? 60
    guard (1...1800).contains(timeoutSeconds) else {
      fail("offline_runtime_runner_timeout_invalid", status: 64)
    }

    var expectedPayloadBytes: UInt64 = 0
    if command == "--transfer-wheelhouse" {
      guard let wheels = requestObject["wheels"] as? [[String: Any]],
            !wheels.isEmpty, wheels.count <= 128 else {
        fail("offline_runtime_runner_request_invalid", status: 64)
      }
      for wheel in wheels {
        guard let size = wheel["size_bytes"] as? NSNumber,
              size.uint64Value > 0,
              size.uint64Value <= Self.offlineRuntimeRelayMaximumInputBytes,
              expectedPayloadBytes <= Self.offlineRuntimeRelayMaximumInputBytes - size.uint64Value else {
          fail("offline_runtime_runner_request_invalid", status: 64)
        }
        expectedPayloadBytes += size.uint64Value
      }
    }

    let process = Process()
    let input = Pipe()
    let output = Pipe()
    let errors = Pipe()
    process.executableURL = helperURL
    process.arguments = [command, stageID]
    process.standardInput = input
    process.standardOutput = output
    process.standardError = errors
    process.environment = [
      "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
      "HOME": NSHomeDirectory(),
      "MYAGENT_EXPECTED_TEAM_IDENTIFIER": teamID,
      "MYAGENT_OFFLINE_RUNTIME_APP_GROUP_PATH": groupURL.path,
    ]

    let relayStdout = Self.offlineRuntimeRelayStdoutHandle()
    let exited = DispatchSemaphore(value: 0)
    let outputDrained = DispatchGroup()
    let inputForwarded = DispatchGroup()
    let relayLock = NSLock()
    var stdoutBytes: UInt64 = 0
    var stderrData = Data()
    var outputExceeded = false
    var inputFailed = false
    // Distinguish why the relay rejected the stream so the real cause reaches
    // the Backend instead of one opaque "stream_invalid" code.
    var stdoutLimitExceeded = false
    var stderrLimitExceeded = false
    var stdoutWriteFailed = false
    var inputFailureKind: String?

    // Stream helper stdout directly to the Backend-facing stdout. Retain only
    // bounded stderr diagnostics. Both child pipes are drained concurrently.
    outputDrained.enter()
    output.fileHandleForReading.readabilityHandler = { handle in
      let chunk = handle.availableData
      if chunk.isEmpty {
        handle.readabilityHandler = nil
        outputDrained.leave()
        return
      }
      relayLock.lock()
      let next = stdoutBytes.addingReportingOverflow(UInt64(chunk.count))
      if next.overflow || next.partialValue > Self.offlineRuntimeRelayMaximumOutputBytes {
        outputExceeded = true
        stdoutLimitExceeded = true
      } else {
        stdoutBytes = next.partialValue
      }
      let shouldTerminate = outputExceeded
      relayLock.unlock()

      if shouldTerminate {
        if process.isRunning { process.terminate() }
        return
      }
      do {
        try relayStdout.write(contentsOf: chunk)
      } catch {
        relayLock.lock()
        outputExceeded = true
        stdoutWriteFailed = true
        relayLock.unlock()
        if process.isRunning { process.terminate() }
      }
    }

    outputDrained.enter()
    errors.fileHandleForReading.readabilityHandler = { handle in
      let chunk = handle.availableData
      if chunk.isEmpty {
        handle.readabilityHandler = nil
        outputDrained.leave()
        return
      }
      relayLock.lock()
      if chunk.count > 4_096 || stderrData.count > 4_096 - chunk.count {
        outputExceeded = true
        stderrLimitExceeded = true
      } else if !outputExceeded {
        stderrData.append(chunk)
      }
      let shouldTerminate = outputExceeded
      relayLock.unlock()
      if shouldTerminate && process.isRunning {
        process.terminate()
      }
    }

    process.terminationHandler = { _ in exited.signal() }
    do {
      try process.run()
    } catch {
      fail("offline_runtime_runner_helper_launch_failed")
    }

    inputForwarded.enter()
    DispatchQueue.global(qos: .utility).async {
      defer {
        try? input.fileHandleForWriting.close()
        inputForwarded.leave()
      }
      do {
        try input.fileHandleForWriting.write(contentsOf: prefix)
        try input.fileHandleForWriting.write(contentsOf: requestData)
        var forwarded: UInt64 = 0
        while let chunk = try FileHandle.standardInput.read(upToCount: 64 * 1024),
              !chunk.isEmpty {
          let next = forwarded.addingReportingOverflow(UInt64(chunk.count))
          guard !next.overflow,
                Self.isOfflineRuntimeRelayInputWithinLimits(
                  payloadBytes: next.partialValue,
                  expectedPayloadBytes: expectedPayloadBytes,
                  command: command
                ) else {
            relayLock.lock()
            inputFailed = true
            if inputFailureKind == nil { inputFailureKind = "limit" }
            relayLock.unlock()
            if process.isRunning { process.terminate() }
            return
          }
          try input.fileHandleForWriting.write(contentsOf: chunk)
          forwarded = next.partialValue
        }
        guard forwarded == expectedPayloadBytes else {
          relayLock.lock()
          inputFailed = true
          if inputFailureKind == nil { inputFailureKind = "short" }
          relayLock.unlock()
          if process.isRunning { process.terminate() }
          return
        }
      } catch {
        relayLock.lock()
        inputFailed = true
        if inputFailureKind == nil { inputFailureKind = "write" }
        relayLock.unlock()
        if process.isRunning { process.terminate() }
      }
    }

    if exited.wait(timeout: .now() + .seconds(timeoutSeconds + 15)) == .timedOut {
      process.terminate()
      if exited.wait(timeout: .now() + .seconds(1)) == .timedOut {
        _ = kill(process.processIdentifier, SIGKILL)
        _ = exited.wait(timeout: .now() + .seconds(1))
      }
      fail("offline_runtime_runner_helper_timeout", status: 70)
    }
    guard inputForwarded.wait(timeout: .now() + .seconds(2)) == .success,
          outputDrained.wait(timeout: .now() + .seconds(2)) == .success else {
      output.fileHandleForReading.readabilityHandler = nil
      errors.fileHandleForReading.readabilityHandler = nil
      fail("offline_runtime_runner_helper_output_unavailable", status: 70)
    }

    relayLock.lock()
    let stderr = stderrData
    let exceeded = outputExceeded
    let failedInput = inputFailed
    let forwardedStdoutBytes = stdoutBytes
    let stdoutLimit = stdoutLimitExceeded
    let stderrLimit = stderrLimitExceeded
    let stdoutWrite = stdoutWriteFailed
    let inputKind = inputFailureKind
    relayLock.unlock()
    guard !exceeded, !failedInput,
          Self.isOfflineRuntimeRelayOutputWithinLimits(
            stdoutBytes: Int(min(forwardedStdoutBytes, UInt64(Int.max))),
            stderrBytes: stderr.count
          ) else {
      fail(
        Self.offlineRuntimeRelayFailureCode(
          stdoutLimitExceeded: stdoutLimit,
          stderrLimitExceeded: stderrLimit,
          stdoutWriteFailed: stdoutWrite,
          inputFailureKind: failedInput ? (inputKind ?? "failed") : nil,
          helperExitStatus: process.terminationStatus,
          helperStderr: stderr
        ),
        status: 70
      )
    }
    if !stderr.isEmpty {
      FileHandle.standardError.write(stderr)
    }
    Darwin.exit(process.terminationStatus)
  }

  private let backendChannelName = "com.myagent/backend-supervisor"
  private var backendChannel: FlutterMethodChannel?
  private var backendProcess: Process?
  private var localClientToken: String?
  private var managedModelStorageAccesses: [String: URL] = [:]
  private let visualCaptureTasks = OperationVisualCaptureTaskRegistry()

  // Register against the actual Flutter engine created by MainFlutterWindow.
  // FlutterAppDelegate is not itself a FlutterPluginRegistry.
  func registerBackendChannel(binaryMessenger: FlutterBinaryMessenger) {
    let channel = FlutterMethodChannel(
      name: backendChannelName,
      binaryMessenger: binaryMessenger
    )
    backendChannel = channel
    channel.setMethodCallHandler { [weak self] call, result in
      if call.method == "getLocalClientToken" {
        do {
          result(try self?.resolveLocalClientToken())
        } catch {
          result(FlutterError(code: "local_client_auth_unavailable", message: "The local Desktop authentication token is unavailable.", details: nil))
        }
        return
      }
      if call.method == "beginManagedModelStorageAccess" {
        guard let arguments = call.arguments as? [String: Any],
              let expectedPath = arguments["expectedPath"] as? String,
              expectedPath.hasPrefix("/") else {
          result(FlutterError(
            code: "managed_model_storage_path_invalid",
            message: "The configured model storage path is invalid.",
            details: nil
          ))
          return
        }
        Task { @MainActor [weak self] in
          guard let self = self else {
            result(FlutterError(
              code: "managed_model_storage_unavailable",
              message: "MyAgent is no longer available to grant model storage access.",
              details: nil
            ))
            return
          }
          let expectedURL = URL(fileURLWithPath: expectedPath, isDirectory: true)
            .standardizedFileURL
          let panel = NSOpenPanel()
          panel.title = "Grant MyAgent Access to Model Storage"
          panel.message = "Select the exact model storage folder configured in MyAgent. Access is temporary and used only for this import."
          panel.prompt = "Grant Access"
          panel.canChooseFiles = false
          panel.canChooseDirectories = true
          panel.allowsMultipleSelection = false
          panel.canCreateDirectories = false
          panel.directoryURL = expectedURL.deletingLastPathComponent()
          panel.nameFieldStringValue = expectedURL.lastPathComponent
          guard panel.runModal() == .OK, let selectedURL = panel.url else {
            result(nil)
            return
          }
          guard selectedURL.startAccessingSecurityScopedResource() else {
            result(FlutterError(
              code: "managed_model_storage_access_denied",
              message: "macOS did not grant MyAgent temporary access to the selected model storage folder.",
              details: nil
            ))
            return
          }

          let selectedPath = selectedURL.standardizedFileURL.path
          guard selectedPath == expectedURL.path else {
            selectedURL.stopAccessingSecurityScopedResource()
            result(FlutterError(
              code: "managed_model_storage_selection_mismatch",
              message: "Select the exact model storage folder configured in MyAgent.",
              details: nil
            ))
            return
          }
          var isDirectory: ObjCBool = false
          guard FileManager.default.fileExists(
            atPath: selectedURL.path,
            isDirectory: &isDirectory
          ), isDirectory.boolValue else {
            selectedURL.stopAccessingSecurityScopedResource()
            result(FlutterError(
              code: "managed_model_storage_unavailable",
              message: "The selected model storage folder is unavailable.",
              details: nil
            ))
            return
          }

          let accessToken = UUID().uuidString
          self.managedModelStorageAccesses[accessToken] = selectedURL
          result(accessToken)
        }
        return
      }
      if call.method == "endManagedModelStorageAccess" {
        guard let arguments = call.arguments as? [String: Any],
              let accessToken = arguments["accessToken"] as? String,
              accessToken.range(
                of: "^[0-9A-Fa-f]{8}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{4}-[0-9A-Fa-f]{12}$",
                options: .regularExpression
              ) != nil else {
          result(false)
          return
        }
        Task { @MainActor [weak self] in
          guard let selectedURL = self?.managedModelStorageAccesses.removeValue(
            forKey: accessToken
          ) else {
            result(false)
            return
          }
          selectedURL.stopAccessingSecurityScopedResource()
          result(true)
        }
        return
      }
      if call.method == "getAppBundlePath" {
        result(Bundle.main.bundleURL.path)
        return
      }
      if call.method == "getAccessibilityAuthorizationStatus" {
        result(AXIsProcessTrusted())
        return
      }
      if call.method == "cancelApprovedVisualWindow" {
        guard let arguments = call.arguments as? [String: Any],
              let operationID = arguments["operationId"] as? String,
              operationID.range(of: "^[A-Za-z0-9_-]{32,128}$", options: .regularExpression) != nil else {
          result(FlutterError(code: "visual_capture_invalid_scope", message: "The Operation identity is invalid.", details: nil))
          return
        }
        Task { @MainActor [weak self] in
          guard let self = self else {
            result(false)
            return
          }
          // Keep the Operation reserved until the capture Task's defer runs.
          // ScreenCaptureKit may still be awaiting a system call after cancellation.
          result(self.visualCaptureTasks.cancel(operationID))
        }
        return
      }
      if call.method == "captureApprovedVisualWindow" {
        guard let arguments = call.arguments as? [String: Any],
              let applicationID = arguments["applicationId"] as? String,
              applicationID.range(of: "^[A-Za-z0-9.-]{1,255}$", options: .regularExpression) != nil,
              let operationID = arguments["operationId"] as? String,
              operationID.range(of: "^[A-Za-z0-9_-]{32,128}$", options: .regularExpression) != nil else {
          result(FlutterError(code: "visual_capture_invalid_scope", message: "The approved application or Operation scope is invalid.", details: nil))
          return
        }
        guard CGPreflightScreenCaptureAccess() else {
          result(FlutterError(code: "visual_capture_tcc_denied", message: "Screen Recording permission is not granted to MyAgent.", details: nil))
          return
        }
        Task { @MainActor [weak self] in
          guard let self = self else {
            result(FlutterError(code: "visual_capture_unavailable", message: "The Runner is unavailable.", details: nil))
            return
          }
          guard !self.visualCaptureTasks.contains(operationID) else {
            result(FlutterError(code: "visual_capture_already_running", message: "A capture is already active for this Operation.", details: nil))
            return
          }
          let captureTask = Task { @MainActor [weak self] in
            defer { self?.visualCaptureTasks.finish(operationID) }
            do {
              try Task.checkCancellation()
              guard NSWorkspace.shared.frontmostApplication?.bundleIdentifier == applicationID else {
                throw NSError(domain: "MyAgentVisualCapture", code: 1)
              }
              let shareable = try await SCShareableContent.excludingDesktopWindows(
                false,
                onScreenWindowsOnly: true
              )
              try Task.checkCancellation()
              let candidates = shareable.windows.filter {
                $0.isOnScreen && $0.owningApplication?.bundleIdentifier == applicationID
                  && $0.frame.width > 0 && $0.frame.height > 0
              }
              guard candidates.count == 1, let window = candidates.first else {
                throw NSError(domain: "MyAgentVisualCapture", code: candidates.isEmpty ? 2 : 3)
              }
              let captureFrame = window.frame
              let filter = SCContentFilter(desktopIndependentWindow: window)
              let configuration = SCStreamConfiguration()
              let scale = min(
                CGFloat(1),
                min(CGFloat(2048) / window.frame.width, CGFloat(2048) / window.frame.height)
              )
              configuration.width = max(1, Int(window.frame.width * scale))
              configuration.height = max(1, Int(window.frame.height * scale))
              configuration.capturesAudio = false
              configuration.showsCursor = false
              let image = try await SCScreenshotManager.captureImage(
                contentFilter: filter,
                configuration: configuration
              )
              try Task.checkCancellation()
              let finalShareable = try await SCShareableContent.excludingDesktopWindows(
                false,
                onScreenWindowsOnly: true
              )
              try Task.checkCancellation()
              let finalCandidates = finalShareable.windows.filter {
                $0.isOnScreen && $0.owningApplication?.bundleIdentifier == applicationID
                  && $0.frame.width > 0 && $0.frame.height > 0
              }
              guard NSWorkspace.shared.frontmostApplication?.bundleIdentifier == applicationID,
                    finalCandidates.count == 1,
                    finalCandidates.first?.windowID == window.windowID,
                    let finalWindow = finalCandidates.first,
                    abs(finalWindow.frame.origin.x - captureFrame.origin.x) <= 0.5,
                    abs(finalWindow.frame.origin.y - captureFrame.origin.y) <= 0.5,
                    abs(finalWindow.frame.width - captureFrame.width) <= 0.5,
                    abs(finalWindow.frame.height - captureFrame.height) <= 0.5 else {
                throw NSError(domain: "MyAgentVisualCapture", code: 5)
              }
              let representation = NSBitmapImageRep(cgImage: image)
              guard let png = representation.representation(using: .png, properties: [:]),
                    png.count <= 4 * 1024 * 1024 else {
                throw NSError(domain: "MyAgentVisualCapture", code: 4)
              }
              try Task.checkCancellation()
              result([
                "image": FlutterStandardTypedData(bytes: png),
                "window_id": Int(window.windowID),
                "window_frame": [
                  "x": Double(captureFrame.origin.x),
                  "y": Double(captureFrame.origin.y),
                  "width": Double(captureFrame.width),
                  "height": Double(captureFrame.height),
                ],
              ])
            } catch is CancellationError {
              result(FlutterError(
                code: "visual_capture_cancelled",
                message: "The Operation visual capture was cancelled.",
                details: nil
              ))
            } catch {
              result(FlutterError(
                code: "visual_capture_failed",
                message: "A bounded one-shot capture of the uniquely identified application window was unavailable.",
                details: nil
              ))
            }
          }
          self.visualCaptureTasks.register(captureTask, for: operationID)
        }
        return
      }
      if call.method == "getScreenRecordingAuthorizationStatus" {
        // Passive check in the actual MyAgent Runner process; never prompts.
        result(CGPreflightScreenCaptureAccess())
        return
      }
      if call.method == "requestScreenRecordingAuthorization" {
        // Called only after an explicit user action in Settings.
        result(CGRequestScreenCaptureAccess())
        return
      }
      if call.method == "requestAccessibilityAuthorization" {
        // This is invoked only after an explicit user action in MyAgent Settings.
        // TCC consent remains a macOS decision; a false result means the user
        // must complete the system prompt/settings step and then refresh status.
        let options = [
          kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: true
        ] as CFDictionary
        result(AXIsProcessTrustedWithOptions(options))
        return
      }
      if call.method == "requestAutomationAuthorization" {
        // A fixed, read-only Apple Event is sent only after an explicit user action.
        // Never accept script text or target identifiers from Flutter/provider input.
        guard let script = NSAppleScript(
          source: #"tell application id "com.apple.systemevents" to get name"#
        ) else {
          result(["status": "error"])
          return
        }
        var executionError: NSDictionary?
        let response = script.executeAndReturnError(&executionError)
        if let executionError {
          let errorNumber = executionError["NSAppleScriptErrorNumber"] as? Int
          if errorNumber == -1743 {
            result(["status": "denied"])
          } else if errorNumber == -600 || errorNumber == -10814 {
            result(["status": "unavailable"])
          } else {
            result(["status": "error"])
          }
          return
        }
        result(response.stringValue == "System Events"
          ? ["status": "authorized"]
          : ["status": "error"])
        return
      }
      guard call.method == "startBackend" else {
        result(FlutterMethodNotImplemented)
        return
      }
      guard let self else {
        result(FlutterError(
          code: "backend_supervisor_unavailable",
          message: "The backend supervisor is unavailable.",
          details: nil
        ))
        return
      }
      self.startBackend(result: result)
    }
  }

  private func startBackend(result: @escaping FlutterResult) {
    if backendProcess?.isRunning == true {
      result(nil)
      return
    }

    #if DEBUG
    // Debug backend lifecycle is external to Flutter. Developers start Uvicorn
    // from the source checkout; the supervisor must not spawn a second process.
    result(FlutterError(
      code: "backend_external_in_debug_mode",
      message: "In Debug, start the source-checkout backend separately.",
      details: nil
    ))
    return
    #else

    guard let resources = Bundle.main.resourceURL else {
      result(FlutterError(code: "backend_bundle_unavailable",
                          message: "Application resources are unavailable.",
                          details: nil))
      return
    }
    let executable = resources.appendingPathComponent("backend/myagent-backend")
    var isDirectory: ObjCBool = false
    guard FileManager.default.fileExists(atPath: executable.path, isDirectory: &isDirectory),
          !isDirectory.boolValue,
          !isSymbolicLink(executable),
          FileManager.default.isExecutableFile(atPath: executable.path) else {
      result(FlutterError(code: "backend_executable_missing",
                          message: "The packaged backend executable is missing or unsafe.",
                          details: nil))
      return
    }

    do {
      let appStateRoot = try applicationStateRoot()
      let process = Process()
      process.executableURL = executable
      process.currentDirectoryURL = executable.deletingLastPathComponent()
      var childEnvironment = [
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": NSHomeDirectory(),
        "TMPDIR": NSTemporaryDirectory(),
        "MYAGENT_APP_STATE_ROOT": appStateRoot.path,
        "MYAGENT_APP_BUNDLE_PATH": Bundle.main.bundleURL.path,
        "MYAGENT_LOCAL_CLIENT_TOKEN": try resolveLocalClientToken()
      ]
      if let teamIdentifier = Bundle.main.object(
        forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
      ) as? String {
        childEnvironment["MYAGENT_EXPECTED_TEAM_IDENTIFIER"] = teamIdentifier
      }
      if let teamIdentifier = Bundle.main.object(
        forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
      ) as? String,
         let expectedAppGroupIdentifier =
          OfflineRuntimeWorkerProtocol.macOSAppGroupIdentifier(forTeamIdentifier: teamIdentifier),
         let configuredAppGroupIdentifier = Bundle.main.object(
          forInfoDictionaryKey: "MyAgentOfflineRuntimeAppGroupIdentifier"
         ) as? String,
         configuredAppGroupIdentifier == expectedAppGroupIdentifier,
         let appGroupURL = FileManager.default.containerURL(
          forSecurityApplicationGroupIdentifier: expectedAppGroupIdentifier
         ) {
        childEnvironment["MYAGENT_OFFLINE_RUNTIME_APP_GROUP_PATH"] = appGroupURL.path
      }
      let offlineRuntimeClient = Bundle.main.bundleURL
        .appendingPathComponent("Contents/MacOS/OfflineRuntimeClient", isDirectory: false)
      if !isSymbolicLink(offlineRuntimeClient),
         FileManager.default.isExecutableFile(atPath: offlineRuntimeClient.path) {
        childEnvironment["MYAGENT_OFFLINE_RUNTIME_CLIENT_PATH"] = offlineRuntimeClient.path
      }
      if let appVersion = Bundle.main.infoDictionary?["CFBundleShortVersionString"] as? String,
         appVersion.range(of: #"^\d+\.\d+\.\d+(?:[-+][0-9A-Za-z.-]+)?$"#, options: .regularExpression) != nil {
        childEnvironment["MYAGENT_APP_VERSION"] = appVersion
      }
      #if DEBUG
      // Debug builds accept only an explicit external Development config. Never
      // inherit a raw trust document or fall back to a Release trust resource.
      childEnvironment["MYAGENT_RUNTIME_DEBUG_MODE"] = "1"
      if let debugConfigPath = ProcessInfo.processInfo.environment[
        "MYAGENT_DEBUG_RUNTIME_ACQUISITION_CONFIG_PATH"
      ], debugConfigPath.hasPrefix("/"), !debugConfigPath.contains("\0") {
        let debugConfigURL = URL(fileURLWithPath: debugConfigPath, isDirectory: false)
        if let acquisitionConfig = RuntimeAcquisitionConfigResource.readDebug(
          from: debugConfigURL,
          outsideBundle: Bundle.main.bundleURL
        ) {
          childEnvironment["MYAGENT_RUNTIME_ACQUISITION_CONFIG"] = acquisitionConfig
        }
      }
      #else
      // Release trust is sourced only from the bounded app-bundle resource.
      // Missing/invalid resources leave acquisition unavailable; caller env is ignored.
      let acquisitionConfigURL = Bundle.main.resourceURL?.appendingPathComponent(
        "runtime-acquisition-config.json",
        isDirectory: false
      )
      if let acquisitionConfig = RuntimeAcquisitionConfigResource.read(from: acquisitionConfigURL) {
        childEnvironment["MYAGENT_RUNTIME_ACQUISITION_CONFIG"] = acquisitionConfig
      }
      #endif
      #if DEBUG
      // Debug Extension trust is external and isolated; Release bundle trust is never inherited.
      if let debugExtensionConfigPath = ProcessInfo.processInfo.environment[
        "MYAGENT_DEBUG_RUNTIME_EXTENSION_TRUST_CONFIG_PATH"
      ], debugExtensionConfigPath.hasPrefix("/"), !debugExtensionConfigPath.contains("\0") {
        let debugExtensionConfigURL = URL(
          fileURLWithPath: debugExtensionConfigPath,
          isDirectory: false
        )
        if let extensionConfig = RuntimeExtensionTrustConfigResource.readDebug(
          from: debugExtensionConfigURL,
          outsideBundle: Bundle.main.bundleURL
        ) {
          childEnvironment["MYAGENT_RUNTIME_EXTENSION_TRUST_CONFIG"] = extensionConfig
        }
      }
      #else
      let extensionConfigURL = Bundle.main.resourceURL?.appendingPathComponent(
        "runtime-extension-trust-config.json",
        isDirectory: false
      )
      if let extensionConfig = RuntimeExtensionTrustConfigResource.read(from: extensionConfigURL) {
        childEnvironment["MYAGENT_RUNTIME_EXTENSION_TRUST_CONFIG"] = extensionConfig
      }
      #endif
      process.environment = childEnvironment
      process.standardInput = FileHandle.nullDevice
      let logHandles = try backendLogHandles(appStateRoot: appStateRoot)
      process.standardOutput = logHandles.stdout
      process.standardError = logHandles.stderr
      process.terminationHandler = { [weak self, stdoutLog = logHandles.stdout, stderrLog = logHandles.stderr] terminated in
        try? stdoutLog.close()
        try? stderrLog.close()
        DispatchQueue.main.async {
          if self?.backendProcess === terminated {
            self?.backendProcess = nil
          }
        }
      }
      try process.run()
      backendProcess = process
      result(nil)
    } catch {
      result(FlutterError(code: "backend_launch_failed",
                          message: "The packaged backend could not be started.",
                          details: nil))
    }
    #endif
  }

  private func resolveLocalClientToken() throws -> String {
    if let localClientToken { return localClientToken }
    #if DEBUG
    guard let token = ProcessInfo.processInfo.environment["MYAGENT_LOCAL_CLIENT_TOKEN"],
          token.range(of: "^[0-9a-f]{64}$", options: .regularExpression) != nil else {
      throw NSError(domain: "MyAgentBackendSupervisor", code: 20)
    }
    localClientToken = token
    return token
    #else
    var bytes = [UInt8](repeating: 0, count: 32)
    let status = bytes.withUnsafeMutableBytes { buffer in
      guard let baseAddress = buffer.baseAddress else { return errSecParam }
      return SecRandomCopyBytes(kSecRandomDefault, buffer.count, baseAddress)
    }
    guard status == errSecSuccess else {
      throw NSError(domain: "MyAgentBackendSupervisor", code: 21)
    }
    let token = bytes.map { String(format: "%02x", $0) }.joined()
    localClientToken = token
    return token
    #endif
  }
  // Keep backend startup failures inspectable instead of discarding Python/Uvicorn output.
  // Logs live in the app's private Application Support area.
  private func backendLogHandles(appStateRoot: URL) throws -> (stdout: FileHandle, stderr: FileHandle) {
    let fileManager = FileManager.default
    let logDirectory = appStateRoot.appendingPathComponent("logs", isDirectory: true)
    if fileManager.fileExists(atPath: logDirectory.path) {
      guard !isSymbolicLink(logDirectory) else {
        throw NSError(domain: "MyAgentBackendSupervisor", code: 10)
      }
      var isDirectory: ObjCBool = false
      guard fileManager.fileExists(atPath: logDirectory.path, isDirectory: &isDirectory),
            isDirectory.boolValue else {
        throw NSError(domain: "MyAgentBackendSupervisor", code: 11)
      }
    } else {
      try fileManager.createDirectory(
        at: logDirectory,
        withIntermediateDirectories: true,
        attributes: [.posixPermissions: 0o700]
      )
    }
    try fileManager.setAttributes([.posixPermissions: 0o700], ofItemAtPath: logDirectory.path)

    func openLog(_ name: String) throws -> FileHandle {
      let url = logDirectory.appendingPathComponent(name, isDirectory: false)
      if fileManager.fileExists(atPath: url.path) {
        guard !isSymbolicLink(url) else {
          throw NSError(domain: "MyAgentBackendSupervisor", code: 12)
        }
        var isDirectory: ObjCBool = false
        guard fileManager.fileExists(atPath: url.path, isDirectory: &isDirectory),
              !isDirectory.boolValue else {
          throw NSError(domain: "MyAgentBackendSupervisor", code: 13)
        }
      } else if !fileManager.createFile(
        atPath: url.path,
        contents: Data(),
        attributes: [.posixPermissions: 0o600]
      ) {
        throw NSError(domain: "MyAgentBackendSupervisor", code: 14)
      }
      try fileManager.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
      let handle = try FileHandle(forWritingTo: url)
      try handle.seekToEnd()
      return handle
    }

    return (try openLog("backend.stdout.log"), try openLog("backend.stderr.log"))
  }

  private func applicationStateRoot() throws -> URL {
    guard let supportDirectory = FileManager.default.urls(
      for: .applicationSupportDirectory, in: .userDomainMask
    ).first else {
      throw NSError(domain: "MyAgentBackendSupervisor", code: 1)
    }
    let root = supportDirectory.appendingPathComponent("MyAgent", isDirectory: true)
    if FileManager.default.fileExists(atPath: root.path) {
      guard !isSymbolicLink(root) else {
        throw NSError(domain: "MyAgentBackendSupervisor", code: 2)
      }
      var isDirectory: ObjCBool = false
      guard FileManager.default.fileExists(atPath: root.path, isDirectory: &isDirectory),
            isDirectory.boolValue else {
        throw NSError(domain: "MyAgentBackendSupervisor", code: 3)
      }
    } else {
      try FileManager.default.createDirectory(
        at: root,
        withIntermediateDirectories: true,
        attributes: [.posixPermissions: 0o700]
      )
    }
    try FileManager.default.setAttributes(
      [.posixPermissions: 0o700],
      ofItemAtPath: root.path
    )
    return root
  }

  private func isSymbolicLink(_ url: URL) -> Bool {
    do {
      let values = try url.resourceValues(forKeys: [.isSymbolicLinkKey])
      return values.isSymbolicLink == true
    } catch {
      return true
    }
  }

  override func applicationWillTerminate(_ notification: Notification) {
    visualCaptureTasks.cancelAll()
    for selectedURL in managedModelStorageAccesses.values {
      selectedURL.stopAccessingSecurityScopedResource()
    }
    managedModelStorageAccesses.removeAll()
    if let process = backendProcess, process.isRunning {
      process.terminate()
      process.waitUntilExit()
    }
    backendProcess = nil
    super.applicationWillTerminate(notification)
  }

  override func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
    return true
  }

  override func applicationSupportsSecureRestorableState(_ app: NSApplication) -> Bool {
    return true
  }
}

