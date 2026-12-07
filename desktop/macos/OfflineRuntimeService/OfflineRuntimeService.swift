import Darwin
import Foundation
import Security

@objc(OfflineRuntimeXPCProtocol)
protocol OfflineRuntimeXPCProtocol {
  func getCapabilities(reply: @escaping (Data?) -> Void)
  func prepareStage(requestData: Data, reply: @escaping (Data?) -> Void)
  func discardStage(requestData: Data, reply: @escaping (Data?) -> Void)
  func writeWheelChunk(requestData: Data, filename: String, offset: UInt64, chunk: Data, isFinalChunk: Bool, reply: @escaping (Data?) -> Void)
  func verifyStage(requestData: Data, reply: @escaping (Data?) -> Void)
  func executeCommand(requestData: Data, reply: @escaping (Data?) -> Void)
  func runtimeOutputManifest(requestData: Data, reply: @escaping (Data?) -> Void)
  func readRuntimeOutputChunk(requestData: Data, relativePath: String, offset: UInt64, length: Int, reply: @escaping (Data?) -> Void)
}

private enum OfflineRuntimeStagingContainer {
  static func containerURL(fileManager: FileManager = .default) -> URL? {
    guard let teamIdentifier = Bundle.main.object(
      forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
    ) as? String,
          let expectedAppGroupIdentifier =
            OfflineRuntimeWorkerProtocol.macOSAppGroupIdentifier(forTeamIdentifier: teamIdentifier),
          let configuredAppGroupIdentifier = Bundle.main.object(
            forInfoDictionaryKey: "MyAgentOfflineRuntimeAppGroupIdentifier"
          ) as? String,
          configuredAppGroupIdentifier == expectedAppGroupIdentifier,
          let container = fileManager.containerURL(
            forSecurityApplicationGroupIdentifier: expectedAppGroupIdentifier
          ) else {
      return nil
    }
    var metadata = stat()
    let result = container.path.withCString { path in
      Darwin.lstat(path, &metadata)
    }
    guard result == 0,
          (metadata.st_mode & S_IFMT) == S_IFDIR,
          OfflineRuntimeStageStore.isSafeContainer(container) else {
      return nil
    }
    return container
  }

  static func isAvailable(fileManager: FileManager = .default) -> Bool {
    containerURL(fileManager: fileManager) != nil
  }
}

private enum OfflineRuntimeWorkerCodeVerifier {
  static let executableName = "OfflineRuntimeWorker"
  static let bundleIdentifier = "dev.miladshz.myagent.OfflineRuntimeWorker"

  static func executableURL(serviceBundleURL: URL) -> URL {
    OfflineRuntimeWorkerProtocol.workerExecutablePathComponents.reduce(serviceBundleURL) {
      $0.appendingPathComponent($1, isDirectory: $1 != executableName)
    }
  }

  private static func isRealDirectory(_ url: URL) -> Bool {
    var metadata = stat()
    let result = url.path.withCString { path in
      Darwin.lstat(path, &metadata)
    }
    return result == 0 && (metadata.st_mode & S_IFMT) == S_IFDIR
  }

  static func isValid(
    serviceBundleURL: URL,
    expectedTeamIdentifier: String
  ) -> Bool {
    guard expectedTeamIdentifier.range(
      of: "^[A-Z0-9]{10}$",
      options: .regularExpression
    ) != nil else {
      return false
    }

    // The worker path is fixed by the signed XPC bundle layout. No path or
    // executable name is accepted from an XPC caller or a request payload.
    let contentsURL = serviceBundleURL.appendingPathComponent(
      "Contents",
      isDirectory: true
    )
    let macOSURL = contentsURL.appendingPathComponent("MacOS", isDirectory: true)
    guard isRealDirectory(contentsURL), isRealDirectory(macOSURL) else {
      return false
    }

    let workerURL = executableURL(serviceBundleURL: serviceBundleURL)
    var metadata = stat()
    let pathResult = workerURL.path.withCString { path in
      Darwin.lstat(path, &metadata)
    }
    guard pathResult == 0,
          (metadata.st_mode & S_IFMT) == S_IFREG,
          (metadata.st_mode & 0o111) != 0
    else {
      return false
    }

    let requirementText = [
      "anchor apple generic and identifier \"\(bundleIdentifier)\" and",
      "certificate leaf[subject.OU] = \"\(expectedTeamIdentifier)\"",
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

    var staticCode: SecStaticCode?
    guard SecStaticCodeCreateWithPath(
      workerURL as CFURL,
      SecCSFlags(),
      &staticCode
    ) == errSecSuccess,
    let staticCode else {
      return false
    }

    guard SecStaticCodeCheckValidity(
      staticCode,
      SecCSFlags(rawValue: kSecCSStrictValidate),
      requirement
    ) == errSecSuccess else {
      return false
    }

    var signingInformation: CFDictionary?
    guard SecCodeCopySigningInformation(
      staticCode,
      SecCSFlags(rawValue: kSecCSSigningInformation),
      &signingInformation
    ) == errSecSuccess,
    let information = signingInformation as? [String: Any] else {
      return false
    }

    let entitlements = information["entitlements-dict"] as? [String: Any] ?? [:]
    return OfflineRuntimeWorkerProtocol.validatesSigningMetadata(
      identifier: information["identifier"] as? String,
      teamIdentifier: information["teamid"] as? String,
      entitlements: entitlements,
      expectedTeamIdentifier: expectedTeamIdentifier
    )
  }
}

private enum OfflineRuntimeWorkerRuntimeProbe {
  static func run(serviceBundleURL: URL) -> OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics {
    let process = Process()
    process.executableURL = OfflineRuntimeWorkerCodeVerifier.executableURL(
      serviceBundleURL: serviceBundleURL
    )
    process.arguments = ["--protocol-version"]
    process.environment = ["PATH": "/usr/bin:/bin", "LANG": "C"]
    process.currentDirectoryURL = serviceBundleURL
    let output = Pipe()
    process.standardOutput = output
    process.standardError = FileHandle.nullDevice
    process.standardInput = FileHandle.nullDevice
    let termination = DispatchSemaphore(value: 0)
    process.terminationHandler = { _ in termination.signal() }
    do {
      try process.run()
    } catch {
      return .notRun(failureCode: "worker_process_launch_failed")
    }
    guard termination.wait(timeout: .now() + 2) == .success else {
      process.terminate()
      if termination.wait(timeout: .now() + 1) == .timedOut {
        _ = Darwin.kill(process.processIdentifier, SIGKILL)
        _ = termination.wait(timeout: .now() + 1)
      }
      return OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics(
        failure_code: "worker_process_timed_out", process_launch_succeeded: true,
        process_timed_out: true, process_exit_status: nil,
        worker_response_received: false, worker_response_valid: false,
        entitlement_probe_available: nil, sandbox_enabled: nil,
        sandbox_inherited: nil, network_client_enabled: nil,
        managed_python_bundle_valid: nil, managed_python_probe_status: nil
      )
    }
    let exitStatus = Int(process.terminationStatus)
    if process.terminationReason != .exit {
      return OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics(
        failure_code: "worker_process_abnormal_termination", process_launch_succeeded: true,
        process_timed_out: false, process_exit_status: exitStatus,
        worker_response_received: false, worker_response_valid: false,
        entitlement_probe_available: nil, sandbox_enabled: nil,
        sandbox_inherited: nil, network_client_enabled: nil,
        managed_python_bundle_valid: nil, managed_python_probe_status: nil
      )
    }
    if exitStatus != 0 {
      return OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics(
        failure_code: "worker_process_nonzero_exit", process_launch_succeeded: true,
        process_timed_out: false, process_exit_status: exitStatus,
        worker_response_received: false, worker_response_valid: false,
        entitlement_probe_available: nil, sandbox_enabled: nil,
        sandbox_inherited: nil, network_client_enabled: nil,
        managed_python_bundle_valid: nil, managed_python_probe_status: nil
      )
    }
    let responseData: Data?
    do { responseData = try output.fileHandleForReading.read(upToCount: 1025) }
    catch { responseData = nil }
    guard let responseData, !responseData.isEmpty else {
      return OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics(
        failure_code: "worker_response_missing", process_launch_succeeded: true,
        process_timed_out: false, process_exit_status: exitStatus,
        worker_response_received: false, worker_response_valid: false,
        entitlement_probe_available: nil, sandbox_enabled: nil,
        sandbox_inherited: nil, network_client_enabled: nil,
        managed_python_bundle_valid: nil, managed_python_probe_status: nil
      )
    }
    if responseData.count > 1024 {
      return OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics(
        failure_code: "worker_response_oversized", process_launch_succeeded: true,
        process_timed_out: false, process_exit_status: exitStatus,
        worker_response_received: true, worker_response_valid: false,
        entitlement_probe_available: nil, sandbox_enabled: nil,
        sandbox_inherited: nil, network_client_enabled: nil,
        managed_python_bundle_valid: nil, managed_python_probe_status: nil
      )
    }
    guard let worker = OfflineRuntimeWorkerProtocol.decodeProbeDiagnostics(responseData) else {
      return OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics(
        failure_code: "worker_response_invalid", process_launch_succeeded: true,
        process_timed_out: false, process_exit_status: exitStatus,
        worker_response_received: true, worker_response_valid: false,
        entitlement_probe_available: nil, sandbox_enabled: nil,
        sandbox_inherited: nil, network_client_enabled: nil,
        managed_python_bundle_valid: nil, managed_python_probe_status: nil
      )
    }
    let pythonStatus = OfflineRuntimeWorkerProtocol.ManagedPythonProbeStatus(
      rawValue: worker.managed_python_probe_status
    ) ?? .notRun
    let failureCode: String
    if !worker.entitlement_probe_available {
      failureCode = "worker_entitlement_probe_unavailable"
    } else if !worker.sandbox_enabled {
      failureCode = "worker_sandbox_disabled"
    } else if !worker.sandbox_inherited {
      failureCode = "worker_sandbox_inheritance_disabled"
    } else if worker.network_client_enabled {
      failureCode = "worker_network_client_entitlement_enabled"
    } else {
      switch pythonStatus {
      case .notRun: failureCode = "managed_python_probe_not_run"
      case .bundleInvalid:
        let bundleFailure = worker.managed_python_bundle_failure_code ?? "bundle_invalid"
        failureCode = bundleFailure.hasPrefix("managed_python_")
          ? bundleFailure
          : "managed_python_\(bundleFailure)"
      case .launchFailed: failureCode = "managed_python_launch_failed"
      case .timedOut: failureCode = "managed_python_timed_out"
      case .abnormalTermination: failureCode = "managed_python_abnormal_termination"
      case .nonzeroExit: failureCode = "managed_python_nonzero_exit"
      case .outputUnavailable: failureCode = "managed_python_output_unavailable"
      case .unexpectedOutput: failureCode = "managed_python_output_invalid"
      case .ready: failureCode = "none"
      }
    }
    return OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics(
      failure_code: failureCode, process_launch_succeeded: true,
      process_timed_out: false, process_exit_status: exitStatus,
      worker_response_received: true, worker_response_valid: true,
      entitlement_probe_available: worker.entitlement_probe_available,
      sandbox_enabled: worker.sandbox_enabled,
      sandbox_inherited: worker.sandbox_inherited,
      network_client_enabled: worker.network_client_enabled,
      managed_python_bundle_valid: worker.managed_python_bundle_valid,
      managed_python_probe_status: worker.managed_python_probe_status
    )
  }
}

private final class OfflineRuntimeService: NSObject, OfflineRuntimeXPCProtocol {
  // Package execution is available only in a Debug build. Release/Profile
  // remain fail-closed; all signed-peer, inherited-sandbox, no-network,
  // verified-wheel and fixed-command checks remain mandatory in both builds.
  #if DEBUG
  private static let workerExecutionEnabled = true
  #else
  private static let workerExecutionEnabled = false
  #endif

  private func workerIsReady(stagingContainer: URL?) -> Bool {
    guard stagingContainer != nil,
          let teamIdentifier = Bundle.main.object(
            forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
          ) as? String,
          OfflineRuntimeWorkerCodeVerifier.isValid(
            serviceBundleURL: Bundle.main.bundleURL,
            expectedTeamIdentifier: teamIdentifier
          ) else {
      return false
    }
    return OfflineRuntimeWorkerRuntimeProbe.run(
      serviceBundleURL: Bundle.main.bundleURL
    ).failure_code == "none"
  }

  func getCapabilities(reply: @escaping (Data?) -> Void) {
    let stagingContainer = OfflineRuntimeStagingContainer.containerURL()
    let stagingAvailable = stagingContainer != nil
    let teamIdentifier = Bundle.main.object(
      forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
    ) as? String
    let workerSignatureValid = teamIdentifier.map {
      OfflineRuntimeWorkerCodeVerifier.isValid(
        serviceBundleURL: Bundle.main.bundleURL,
        expectedTeamIdentifier: $0
      )
    } ?? false
    let probeDiagnostics: OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics
    if !stagingAvailable {
      probeDiagnostics = .notRun(failureCode: "app_group_unavailable")
    } else if !workerSignatureValid {
      probeDiagnostics = .notRun(failureCode: "worker_signature_invalid")
    } else {
      probeDiagnostics = OfflineRuntimeWorkerRuntimeProbe.run(
        serviceBundleURL: Bundle.main.bundleURL
      )
    }
    let workerRuntimeProbePassed = probeDiagnostics.failure_code == "none"

    let executionEnabled = Self.workerExecutionEnabled && workerRuntimeProbePassed
    let status: String
    if !stagingAvailable {
      status = "app_group_unavailable"
    } else if !workerSignatureValid {
      status = "worker_signature_invalid"
    } else if !workerRuntimeProbePassed {
      status = "worker_runtime_probe_failed"
    } else if executionEnabled {
      status = "worker_verified_debug_execution_enabled"
    } else {
      status = "worker_verified_execution_disabled"
    }

    let payload: [String: Any] = [
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "staging_available": stagingAvailable,
      "worker_ready": workerRuntimeProbePassed,
      "execution_enabled": executionEnabled,
      "status": status,
      "diagnostics": [
        "failure_code": probeDiagnostics.failure_code,
        "process_launch_succeeded": probeDiagnostics.process_launch_succeeded,
        "process_timed_out": probeDiagnostics.process_timed_out,
        "process_exit_status": probeDiagnostics.process_exit_status as Any? ?? NSNull(),
        "worker_response_received": probeDiagnostics.worker_response_received,
        "worker_response_valid": probeDiagnostics.worker_response_valid,
        "entitlement_probe_available": probeDiagnostics.entitlement_probe_available as Any? ?? NSNull(),
        "sandbox_enabled": probeDiagnostics.sandbox_enabled as Any? ?? NSNull(),
        "sandbox_inherited": probeDiagnostics.sandbox_inherited as Any? ?? NSNull(),
        "network_client_enabled": probeDiagnostics.network_client_enabled as Any? ?? NSNull(),
        "managed_python_bundle_valid": probeDiagnostics.managed_python_bundle_valid as Any? ?? NSNull(),
        "managed_python_probe_status": probeDiagnostics.managed_python_probe_status as Any? ?? NSNull(),
      ],
    ]
    reply(try? JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys]))
  }

  func prepareStage(requestData: Data, reply: @escaping (Data?) -> Void) {
    guard requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .installWheels,
          let stagingContainer = OfflineRuntimeStagingContainer.containerURL(),
          workerIsReady(stagingContainer: stagingContainer) else {
      reply(nil)
      return
    }
    do {
      let response = try OfflineRuntimeStageStore(
        containerURL: stagingContainer
      ).prepare(requestData: requestData)
      reply(response)
    } catch {
      reply(nil)
    }
  }


  func discardStage(requestData: Data, reply: @escaping (Data?) -> Void) {
    guard requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          let stagingContainer = OfflineRuntimeStagingContainer.containerURL() else {
      reply(nil)
      return
    }
    do {
      let store = OfflineRuntimeStageStore(containerURL: stagingContainer)
      try store.discardWorkerWorkspace(requestData: requestData)
      let response = try store.discard(requestData: requestData)
      reply(response)
    } catch {
      reply(nil)
    }
  }


  func writeWheelChunk(
    requestData: Data,
    filename: String,
    offset: UInt64,
    chunk: Data,
    isFinalChunk: Bool,
    reply: @escaping (Data?) -> Void
  ) {
    guard requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          chunk.count <= OfflineRuntimeWorkerProtocol.maximumChunkBytes,
          let stagingContainer = OfflineRuntimeStagingContainer.containerURL() else {
      reply(nil)
      return
    }
    do {
      let response = try OfflineRuntimeStageStore(
        containerURL: stagingContainer
      ).writeWheelChunk(
        requestData: requestData,
        filename: filename,
        offset: offset,
        chunk: chunk,
        isFinalChunk: isFinalChunk
      )
      reply(response)
    } catch {
      reply(nil)
    }
  }


  func executeCommand(requestData: Data, reply: @escaping (Data?) -> Void) {
    guard Self.workerExecutionEnabled else {
      reply(executionFailureResponse(request: requestData, code: "worker_execution_disabled"))
      return
    }
    guard requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command != .probe else {
      reply(nil)
      return
    }
    guard let stagingContainer = OfflineRuntimeStagingContainer.containerURL() else {
      reply(executionFailureResponse(request: request, code: "worker_staging_unavailable"))
      return
    }
    guard workerIsReady(stagingContainer: stagingContainer) else {
      reply(executionFailureResponse(request: request, code: "worker_not_ready"))
      return
    }

    let store = OfflineRuntimeStageStore(containerURL: stagingContainer)
    let workspaceURL: URL
    do {
      workspaceURL = try store.beginWorkerCommand(requestData: requestData)
    } catch {
      reply(executionFailureResponse(request: request, code: "worker_workspace_prepare_failed"))
      return
    }

    DispatchQueue.global(qos: .userInitiated).async {
      let responseData = self.runWorkerCommand(
        requestData: requestData,
        request: request,
        workspaceURL: workspaceURL
      )
      let response = responseData.flatMap {
        OfflineRuntimeWorkerProtocol.decodeExecutionResponse(
          $0,
          expectedRequest: request
        )
      }
      let validResponseData = response == nil
        ? self.executionFailureResponse(request: request, code: "worker_response_invalid")
        : responseData
      let succeeded = response?.status == .succeeded
      do {
        try store.finishWorkerCommand(
          requestData: requestData,
          succeeded: succeeded
        )
      } catch {
        reply(self.executionFailureResponse(request: request, code: "worker_workspace_finalize_failed"))
        return
      }
      reply(validResponseData)
    }
  }

  private func executionFailureResponse(
    request: OfflineRuntimeWorkerProtocol.Request,
    code: String
  ) -> Data? {
    OfflineRuntimeWorkerProtocol.encodeResponse(
      OfflineRuntimeWorkerProtocol.Response(
        schemaVersion: OfflineRuntimeWorkerProtocol.protocolVersion,
        requestID: request.requestID,
        worker: OfflineRuntimeWorkerProtocol.identity,
        command: request.command,
        status: .failed,
        errorCode: code,
        elapsedMilliseconds: 0
      )
    )
  }

  private func executionFailureResponse(request data: Data, code: String) -> Data? {
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(data),
          request.command != .probe else {
      return nil
    }
    return executionFailureResponse(request: request, code: code)
  }

  private func runWorkerCommand(
    requestData: Data,
    request: OfflineRuntimeWorkerProtocol.Request,
    workspaceURL: URL
  ) -> Data? {
    guard let teamIdentifier = Bundle.main.object(
      forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
    ) as? String,
    OfflineRuntimeWorkerCodeVerifier.isValid(
      serviceBundleURL: Bundle.main.bundleURL,
      expectedTeamIdentifier: teamIdentifier
    ) else {
      return executionFailureResponse(request: request, code: "worker_signature_invalid")
    }

    let workerURL = OfflineRuntimeWorkerCodeVerifier.executableURL(
      serviceBundleURL: Bundle.main.bundleURL
    )
    let process = Process()
    process.executableURL = workerURL
    process.arguments = ["--execute-request"]
    process.environment = [
      "PATH": "/usr/bin:/bin",
      "LANG": "C",
      "LC_ALL": "C",
      // Preserve the XPC Service's sandbox-scoped temp root so the Worker
      // resolves the same service-owned workspace created by StageStore.
      "TMPDIR": FileManager.default.temporaryDirectory.path,
    ]
    process.currentDirectoryURL = workspaceURL

    let input = Pipe()
    let output = Pipe()
    process.standardInput = input
    process.standardOutput = output
    process.standardError = FileHandle.nullDevice

    let termination = DispatchSemaphore(value: 0)
    process.terminationHandler = { _ in termination.signal() }
    do {
      try process.run()
    } catch {
      return executionFailureResponse(request: request, code: "worker_process_launch_failed")
    }
    do {
      try input.fileHandleForWriting.write(contentsOf: requestData)
      try input.fileHandleForWriting.close()
    } catch {
      if process.isRunning {
        process.terminate()
        if termination.wait(timeout: .now() + 2) == .timedOut {
          _ = Darwin.kill(process.processIdentifier, SIGKILL)
          _ = termination.wait(timeout: .now() + 1)
        }
      }
      return executionFailureResponse(request: request, code: "worker_process_input_failed")
    }

    let outerDeadline = DispatchTime.now() + .seconds(request.timeoutSeconds + 5)
    guard termination.wait(timeout: outerDeadline) == .success else {
      process.terminate()
      if termination.wait(timeout: .now() + 2) == .timedOut {
        _ = Darwin.kill(process.processIdentifier, SIGKILL)
        _ = termination.wait(timeout: .now() + 1)
      }
      return executionFailureResponse(request: request, code: "worker_process_timed_out")
    }
    guard process.terminationReason == .exit else {
      return executionFailureResponse(request: request, code: "worker_process_abnormal_termination")
    }
    guard process.terminationStatus == 0 else {
      let failureCode = OfflineRuntimeWorkerProtocol.workerProcessExitFailureCode(
        process.terminationStatus
      )
      return executionFailureResponse(request: request, code: failureCode)
    }
    guard let responseData = try? output.fileHandleForReading.read(
      upToCount: OfflineRuntimeWorkerProtocol.maximumResponseBytes + 1
    ), !responseData.isEmpty,
       responseData.count <= OfflineRuntimeWorkerProtocol.maximumResponseBytes,
       OfflineRuntimeWorkerProtocol.decodeExecutionResponse(
         responseData,
         expectedRequest: request
       ) != nil else {
      return executionFailureResponse(request: request, code: "worker_response_invalid")
    }
    return responseData
  }


  func runtimeOutputManifest(requestData: Data, reply: @escaping (Data?) -> Void) {
    guard Self.workerExecutionEnabled,
          requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .validateEnvironment,
          let stagingContainer = OfflineRuntimeStagingContainer.containerURL(),
          workerIsReady(stagingContainer: stagingContainer) else {
      reply(nil)
      return
    }
    do {
      let data = try OfflineRuntimeStageStore(
        containerURL: stagingContainer
      ).runtimeOutputManifest(requestData: requestData)
      guard data.count <= OfflineRuntimeWorkerProtocol.maximumRuntimeOutputManifestBytes else {
        reply(nil)
        return
      }
      reply(data)
    } catch {
      reply(nil)
    }
  }

  func readRuntimeOutputChunk(
    requestData: Data,
    relativePath: String,
    offset: UInt64,
    length: Int,
    reply: @escaping (Data?) -> Void
  ) {
    guard Self.workerExecutionEnabled,
          requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          length > 0,
          length <= OfflineRuntimeWorkerProtocol.maximumChunkBytes,
          OfflineRuntimeWorkerProtocol.isSafeRuntimeOutputPath(relativePath),
          let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .validateEnvironment,
          let stagingContainer = OfflineRuntimeStagingContainer.containerURL(),
          workerIsReady(stagingContainer: stagingContainer) else {
      reply(nil)
      return
    }
    do {
      let data = try OfflineRuntimeStageStore(
        containerURL: stagingContainer
      ).readRuntimeOutputChunk(
        requestData: requestData,
        relativePath: relativePath,
        offset: offset,
        length: length
      )
      guard data.count == length else {
        reply(nil)
        return
      }
      reply(data)
    } catch {
      reply(nil)
    }
  }

  func verifyStage(requestData: Data, reply: @escaping (Data?) -> Void) {
    guard requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .installWheels,
          let stagingContainer = OfflineRuntimeStagingContainer.containerURL() else {
      reply(nil)
      return
    }
    let store = OfflineRuntimeStageStore(containerURL: stagingContainer)
    guard let response = store.verifyComplete(requestData: requestData),
          workerIsReady(stagingContainer: stagingContainer) else {
      reply(nil)
      return
    }
    do {
      _ = try store.prepareWorkerWorkspace(requestData: requestData)
      reply(response)
    } catch {
      reply(nil)
    }
  }

}

private final class OfflineRuntimeServiceListener: NSObject, NSXPCListenerDelegate {
  private let peerCodeSigningRequirement: String

  init(peerCodeSigningRequirement: String) {
    self.peerCodeSigningRequirement = peerCodeSigningRequirement
  }

  func listener(
    _ listener: NSXPCListener,
    shouldAcceptNewConnection connection: NSXPCConnection
  ) -> Bool {
    // Enforce the exact peer identity on each accepted connection before resume.
    // The listener-wide setter crashes in libxpc on the current macOS host.
    connection.setCodeSigningRequirement(peerCodeSigningRequirement)
    connection.exportedInterface = NSXPCInterface(with: OfflineRuntimeXPCProtocol.self)
    connection.exportedObject = OfflineRuntimeService()
    connection.invalidationHandler = {}
    connection.resume()
    return true
  }
}

@main
enum OfflineRuntimeServiceMain {
  static func main() {
    guard
      let teamIdentifier = Bundle.main.object(
        forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
      ) as? String,
      let requirement = OfflineRuntimeWorkerProtocol.acceptedClientCodeSigningRequirement(
        teamIdentifier: teamIdentifier
      )
    else {
      // Ad-hoc and unsigned builds do not get a Team-bound XPC trust boundary.
      return
    }

    // Validate the fixed requirement before passing it to the fatal-on-invalid
    // NSXPC API. The peer check itself is installed on every inbound connection.
    var parsedRequirement: SecRequirement?
    guard SecRequirementCreateWithString(
      requirement as CFString,
      SecCSFlags(),
      &parsedRequirement
    ) == errSecSuccess,
    parsedRequirement != nil else {
      return
    }

    let delegate = OfflineRuntimeServiceListener(
      peerCodeSigningRequirement: requirement
    )
    let listener = NSXPCListener.service()
    listener.delegate = delegate
    listener.resume()
    RunLoop.current.run()
  }
}
