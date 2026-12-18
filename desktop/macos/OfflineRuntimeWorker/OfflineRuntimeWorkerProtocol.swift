#if canImport(Darwin)
import Darwin
import CoreFoundation
#elseif canImport(Glibc)
import Glibc
#endif
import Foundation

enum OfflineRuntimeWorkerProtocol {
  static let protocolVersion = 1
  static let identity = "managed-offline-runtime-worker"
  static let macOSAppGroupSuffix = "dev.miladshz.myagent.offline-runtime"
  static let workerExecutablePathComponents = ["Contents", "MacOS", "OfflineRuntimeWorker"]

  static func teamIdentifier(fromCodeSigningInformation information: [String: Any]?) -> String? {
    guard let teamIdentifier = information?["teamid"] as? String,
          teamIdentifier.range(of: "^[A-Z0-9]{10}$", options: .regularExpression) != nil else {
      return nil
    }
    return teamIdentifier
  }

  static func acceptedClientCodeSigningRequirement(teamIdentifier: String?) -> String? {
    guard let teamIdentifier,
          teamIdentifier.range(of: "^[A-Z0-9]{10}$", options: .regularExpression) != nil else {
      return nil
    }
    let runner = [
      "anchor apple generic and identifier \"dev.miladshz.myagent\" and",
      "certificate leaf[subject.OU] = \"\(teamIdentifier)\"",
    ].joined(separator: " ")
    let helper = [
      "anchor apple generic and identifier \"dev.miladshz.myagent.OfflineRuntimeClient\" and",
      "certificate leaf[subject.OU] = \"\(teamIdentifier)\"",
    ].joined(separator: " ")
    return "(\(runner)) or (\(helper))"
  }

  static func macOSAppGroupIdentifier(forTeamIdentifier teamIdentifier: String?) -> String? {
    guard let teamIdentifier,
          teamIdentifier.range(of: "^[A-Z0-9]{10}$", options: .regularExpression) != nil else {
      return nil
    }
    return "\(teamIdentifier).\(macOSAppGroupSuffix)"
  }
  static func collectBoundedRequestInput(
    readChunk: () throws -> Data?
  ) -> Data? {
    var data = Data()
    while data.count <= maximumRequestBytes {
      let remaining = maximumRequestBytes + 1 - data.count
      let chunk: Data?
      do {
        chunk = try readChunk()
      } catch {
        return nil
      }
      // A nil chunk is EOF. Preserve bytes already read and let the
      // request decoder validate the complete bounded payload.
      guard let chunk, !chunk.isEmpty else { break }
      guard chunk.count <= remaining else { return nil }
      data.append(chunk)
    }
    guard !data.isEmpty, data.count <= maximumRequestBytes else { return nil }
    return data
  }

  static let maximumRequestBytes = 64 * 1024
  static let maximumResponseBytes = 4 * 1024
  static let maximumWheelCount = 128
  static let maximumWheelSizeBytes: UInt64 = 2 * 1024 * 1024 * 1024
  static let maximumWheelhouseSizeBytes: UInt64 = 2 * 1024 * 1024 * 1024
  static let maximumChunkBytes = 256 * 1024
  static let maximumRuntimeOutputEntries = 50_000
  static let maximumRuntimeOutputBytes: UInt64 = 8 * 1024 * 1024 * 1024
  static let maximumRuntimeOutputManifestBytes = 8 * 1024 * 1024
  static let runtimeOutputManifestVersion = 2
  static let maximumTimeoutSeconds = 30 * 60
  static let managedPythonVersion = "3.14.10"
  static let managedPythonAsset = "cpython-3.14.10+20261124-aarch64-apple-darwin-install_only.tar.gz"
  static let managedPythonAssetID = "788331023"
  static let managedPythonAssetSizeBytes = 27_090_882
  static let managedPythonAssetSHA256 = "4fc4f7f83df874d623ae6aa700d6024a10bc7c401ef35df8b1117778616ec420"
  static let comfyUIManagedPythonVersion = "3.13.18"
  static let comfyUIManagedPythonAsset = "cpython-3.13.18+20261124-aarch64-apple-darwin-install_only.tar.gz"
  static let comfyUIManagedPythonAssetID = "788328707"
  static let comfyUIManagedPythonAssetSizeBytes = 25_656_016
  static let comfyUIManagedPythonAssetSHA256 = "ae7030747b3daddea6925f4e270918c5d977f0347fe5d03adae94ce3a630ed74"
  static let maximumProvenanceBytes = 4 * 1024

  enum Command: String, Codable {
    case probe
    case createEnvironment = "create_environment"
    case installWheels = "install_wheels"
    case validateEnvironment = "validate_environment"
  }

  enum Status: String, Codable {
    case succeeded
    case failed
    case cancelled
  }

  struct WheelDescriptor: Codable, Equatable {
    let filename: String
    let sizeBytes: UInt64
    let sha256: String

    enum CodingKeys: String, CodingKey {
      case filename
      case sizeBytes = "size_bytes"
      case sha256
    }
  }

  struct Request: Codable, Equatable {
    let schemaVersion: Int
    let requestID: String
    let command: Command
    let stageID: String
    let bundleFingerprint: String
    let runtimeID: String
    let pythonVersion: String
    let timeoutSeconds: Int
    let wheels: [WheelDescriptor]

    enum CodingKeys: String, CodingKey {
      case schemaVersion = "schema_version"
      case requestID = "request_id"
      case command
      case stageID = "stage_id"
      case bundleFingerprint = "bundle_fingerprint"
      case runtimeID = "runtime_id"
      case pythonVersion = "python_version"
      case timeoutSeconds = "timeout_seconds"
      case wheels
    }
  }

  struct WheelChunkResponse: Decodable {
    let schema_version: Int
    let stage_id: String
    let filename: String
    let next_offset: UInt64
    let complete: Bool
  }

  struct StageVerifyResponse: Decodable {
    let schema_version: Int
    let stage_id: String
    let status: String
  }

  struct StagePrepareResponse: Decodable {
    let schema_version: Int
    let stage_id: String
    let status: String
  }

  enum ManagedPythonProbeStatus: String, Codable {
    case notRun = "not_run"
    case bundleInvalid = "bundle_invalid"
    case launchFailed = "launch_failed"
    case timedOut = "timed_out"
    case abnormalTermination = "abnormal_termination"
    case nonzeroExit = "nonzero_exit"
    case outputUnavailable = "output_unavailable"
    case unexpectedOutput = "unexpected_output"
    case ready
  }

  enum ManagedPythonBundleFailureCode: String, Codable, CaseIterable {
    case bundlePathInvalid = "bundle_path_invalid"
    case bundleDirectoryInvalid = "bundle_directory_invalid"
    case workerExecutableInvalid = "worker_executable_invalid"
    case resourcesDirectoryInvalid = "resources_directory_invalid"
    case managedPythonDirectoryInvalid = "managed_python_directory_invalid"
    case pythonDirectoryInvalid = "python_directory_invalid"
    case binDirectoryInvalid = "bin_directory_invalid"
    case libDirectoryInvalid = "lib_directory_invalid"
    case standardLibraryDirectoryInvalid = "standard_library_directory_invalid"
    case interpreterInvalid = "interpreter_invalid"
    case interpreterArchitectureInvalid = "interpreter_architecture_invalid"
    case interpreterOpenFailed = "interpreter_open_failed"
    case interpreterMetadataInvalid = "interpreter_metadata_invalid"
    case interpreterHeaderUnreadable = "interpreter_header_unreadable"
    case sharedLibraryInvalid = "shared_library_invalid"
    case sharedLibraryArchitectureInvalid = "shared_library_architecture_invalid"
    case sharedLibraryOpenFailed = "shared_library_open_failed"
    case sharedLibraryMetadataInvalid = "shared_library_metadata_invalid"
    case sharedLibraryHeaderUnreadable = "shared_library_header_unreadable"
    case licenseInvalid = "license_invalid"
    case provenanceUnreadable = "provenance_unreadable"
    case provenanceJSONInvalid = "provenance_json_invalid"
    case provenanceSchemaInvalid = "provenance_schema_invalid"
    case provenanceValueMismatch = "provenance_value_mismatch"
  }

  struct ProbeResponse: Decodable {
    let schema_version: Int
    let worker: String
    let protocol_version: Int
    let worker_ready: Bool
    let entitlement_probe_available: Bool
    let sandbox_enabled: Bool
    let sandbox_inherited: Bool
    let network_client_enabled: Bool
    let managed_python_bundle_valid: Bool?
    let managed_python_bundle_failure_code: String?
    let managed_python_probe_status: String
    let execution_enabled: Bool
  }

  struct RuntimeProbeDiagnostics: Codable, Equatable {
    let failure_code: String
    let process_launch_succeeded: Bool
    let process_timed_out: Bool
    let process_exit_status: Int?
    let worker_response_received: Bool
    let worker_response_valid: Bool
    let entitlement_probe_available: Bool?
    let sandbox_enabled: Bool?
    let sandbox_inherited: Bool?
    let network_client_enabled: Bool?
    let managed_python_bundle_valid: Bool?
    let managed_python_probe_status: String?

    static func notRun(failureCode: String) -> RuntimeProbeDiagnostics {
      RuntimeProbeDiagnostics(
        failure_code: failureCode,
        process_launch_succeeded: false,
        process_timed_out: false,
        process_exit_status: nil,
        worker_response_received: false,
        worker_response_valid: false,
        entitlement_probe_available: nil,
        sandbox_enabled: nil,
        sandbox_inherited: nil,
        network_client_enabled: nil,
        managed_python_bundle_valid: nil,
        managed_python_probe_status: nil
      )
    }

    var isValid: Bool {
      let allowedFailureCodes: Set<String> = [
        "none", "app_group_unavailable", "worker_signature_invalid",
        "worker_process_launch_failed", "worker_process_timed_out",
        "worker_process_abnormal_termination", "worker_process_nonzero_exit",
        "worker_response_missing", "worker_response_oversized",
        "worker_response_invalid", "worker_entitlement_probe_unavailable",
        "worker_sandbox_disabled", "worker_sandbox_inheritance_disabled",
        "worker_network_client_entitlement_enabled",
        "managed_python_bundle_invalid", "managed_python_launch_failed",
        "managed_python_bundle_path_invalid",
        "managed_python_bundle_directory_invalid",
        "managed_python_worker_executable_invalid",
        "managed_python_resources_directory_invalid",
        "managed_python_directory_invalid",
        "managed_python_python_directory_invalid",
        "managed_python_bin_directory_invalid",
        "managed_python_lib_directory_invalid",
        "managed_python_standard_library_directory_invalid",
        "managed_python_interpreter_invalid",
        "managed_python_interpreter_architecture_invalid",
        "managed_python_interpreter_open_failed",
        "managed_python_interpreter_metadata_invalid",
        "managed_python_interpreter_header_unreadable",
        "managed_python_shared_library_invalid",
        "managed_python_shared_library_architecture_invalid",
        "managed_python_shared_library_open_failed",
        "managed_python_shared_library_metadata_invalid",
        "managed_python_shared_library_header_unreadable",
        "managed_python_license_invalid",
        "managed_python_provenance_unreadable",
        "managed_python_provenance_json_invalid",
        "managed_python_provenance_schema_invalid",
        "managed_python_provenance_value_mismatch",
        "managed_python_timed_out", "managed_python_abnormal_termination",
        "managed_python_nonzero_exit", "managed_python_output_unavailable",
        "managed_python_output_invalid", "managed_python_probe_not_run",
      ]
      guard allowedFailureCodes.contains(failure_code),
            process_exit_status.map({ (0...255).contains($0) }) ?? true,
            managed_python_probe_status.map({
              ManagedPythonProbeStatus(rawValue: $0) != nil
            }) ?? true else {
        return false
      }
      if worker_response_valid {
        return process_launch_succeeded
          && !process_timed_out
          && process_exit_status == 0
          && worker_response_received
          && entitlement_probe_available != nil
          && sandbox_enabled != nil
          && sandbox_inherited != nil
          && network_client_enabled != nil
          && managed_python_probe_status != nil
          && (managed_python_probe_status == ManagedPythonProbeStatus.notRun.rawValue
            ? managed_python_bundle_valid == nil
            : managed_python_bundle_valid != nil)
      }
      return true
    }
  }

  struct Response: Codable, Equatable {
    let schemaVersion: Int
    let requestID: String
    let worker: String
    let command: Command
    let status: Status
    let errorCode: String?
    let elapsedMilliseconds: Int

    enum CodingKeys: String, CodingKey {
      case schemaVersion = "schema_version"
      case requestID = "request_id"
      case worker
      case command
      case status
      case errorCode = "error_code"
      case elapsedMilliseconds = "elapsed_ms"
    }
  }

  struct CommandInvocation: Equatable {
    let executablePath: String
    let arguments: [String]
    let workingDirectoryPath: String
    let environment: [String: String]
  }

  static func workerWorkspaceRootURL(temporaryDirectory: URL = FileManager.default.temporaryDirectory) -> URL {
    temporaryDirectory
      .appendingPathComponent("myagent-offline-runtime-worker", isDirectory: true)
      .standardizedFileURL
  }

  static func workerWorkspaceURL(
    stageID: String,
    temporaryDirectory: URL = FileManager.default.temporaryDirectory
  ) -> URL? {
    guard isIdentifier(stageID) else { return nil }
    return workerWorkspaceRootURL(temporaryDirectory: temporaryDirectory)
      .appendingPathComponent(stageID, isDirectory: true)
      .standardizedFileURL
  }

  static func executionPreflightFailureCode(
    sandboxEnabled: Bool,
    sandboxInherited: Bool,
    networkClientEnabled: Bool,
    trustedServiceParent: Bool
  ) -> String? {
    guard sandboxEnabled else { return "worker_sandbox_disabled" }
    guard sandboxInherited else { return "worker_sandbox_inheritance_disabled" }
    guard !networkClientEnabled else { return "worker_network_client_enabled" }
    guard trustedServiceParent else { return "worker_service_parent_invalid" }
    return nil
  }

  // This is the single command allowlist for the embedded Worker. Paths are
  // derived from the fixed app bundle and service-owned workspace; no request
  // field can select an executable, argument, environment variable or path.
  static func commandInvocations(
    for request: Request,
    workerExecutableURL: URL,
    workspaceURL: URL,
    temporaryDirectory: URL = FileManager.default.temporaryDirectory
  ) -> [CommandInvocation]? {
    guard request.command != .probe,
          let expectedWorkspace = workerWorkspaceURL(
            stageID: request.stageID,
            temporaryDirectory: temporaryDirectory
          ),
          workspaceURL.resolvingSymlinksInPath().standardizedFileURL
            == expectedWorkspace.resolvingSymlinksInPath().standardizedFileURL,
          isPrivateOwnedDirectory(workerWorkspaceRootURL(temporaryDirectory: temporaryDirectory)),
          isPrivateOwnedDirectory(expectedWorkspace),
          isPrivateOwnedDirectory(expectedWorkspace.appendingPathComponent("wheels", isDirectory: true)),
          isPrivateOwnedDirectory(expectedWorkspace.appendingPathComponent("tmp", isDirectory: true)),
          isPrivateOwnedDirectory(expectedWorkspace.appendingPathComponent("home", isDirectory: true))
    else {
      return nil
    }

    let basePython = managedPythonExecutableURL(
      workerExecutableURL: workerExecutableURL,
      pythonVersion: request.pythonVersion
    )
    let venvRoot = expectedWorkspace
      .appendingPathComponent("runtime", isDirectory: true)
      .appendingPathComponent("venv", isDirectory: true)
    let venvPython = venvRoot.appendingPathComponent("bin", isDirectory: true)
      .appendingPathComponent("python")

    let executable: URL
    var arguments: [String]
    switch request.command {
    case .probe:
      return nil
    case .createEnvironment:
      guard !fileExistsWithoutFollowingSymlinks(
        expectedWorkspace.appendingPathComponent("runtime", isDirectory: true)
      ) else { return nil }
      executable = basePython
      arguments = ["-I", "-m", "venv", "--copies", venvRoot.path]
    case .installWheels:
      guard !request.wheels.isEmpty,
            isOwnedDirectory(expectedWorkspace.appendingPathComponent("runtime", isDirectory: true)),
            isOwnedDirectory(venvRoot),
            isOwnedDirectory(venvRoot.appendingPathComponent("bin", isDirectory: true)),
            isRegularOwnedExecutable(venvPython),
            request.wheels.allSatisfy({
              isVerifiedWheelFile($0, wheelhouseURL: expectedWorkspace.appendingPathComponent("wheels", isDirectory: true))
            }) else { return nil }
      executable = venvPython
      arguments = [
        "-I", "-m", "pip", "install",
        "--no-index", "--no-deps", "--no-cache-dir",
        "--disable-pip-version-check", "--no-input", "--no-compile",
      ] + request.wheels.map {
        expectedWorkspace.appendingPathComponent("wheels", isDirectory: true)
          .appendingPathComponent($0.filename).path
      }
    case .validateEnvironment:
      guard request.wheels.isEmpty,
            isOwnedDirectory(expectedWorkspace.appendingPathComponent("runtime", isDirectory: true)),
            isOwnedDirectory(venvRoot),
            isOwnedDirectory(venvRoot.appendingPathComponent("bin", isDirectory: true)),
            isRegularOwnedExecutable(venvPython) else {
        return nil
      }
      executable = venvPython
      let common = [
        "PATH": "/usr/bin:/bin",
        "LANG": "C",
        "LC_ALL": "C",
        "HOME": expectedWorkspace.appendingPathComponent("home", isDirectory: true).path,
        "TMPDIR": expectedWorkspace.appendingPathComponent("tmp", isDirectory: true).path,
        "PYTHONNOUSERSITE": "1",
        "PYTHONDONTWRITEBYTECODE": "1",
        "PIP_CONFIG_FILE": "/dev/null",
        "PIP_NO_INDEX": "1",
        "PIP_DISABLE_PIP_VERSION_CHECK": "1",
        "PIP_NO_INPUT": "1",
      ]
      let validationArguments = request.runtimeID == "diffusers"
        ? [
          "-I", "-c",
          "import accelerate, diffusers, torch, transformers",
        ]
        : ["-I", "-m", "pip", "--version"]
      return [
        CommandInvocation(
          executablePath: executable.path,
          arguments: ["-I", "-m", "pip", "check"],
          workingDirectoryPath: expectedWorkspace.path,
          environment: common
        ),
        CommandInvocation(
          executablePath: executable.path,
          arguments: validationArguments,
          workingDirectoryPath: expectedWorkspace.path,
          environment: common
        ),
      ]
    }

    let environment = [
      "PATH": "/usr/bin:/bin",
      "LANG": "C",
      "LC_ALL": "C",
      "HOME": expectedWorkspace.appendingPathComponent("home", isDirectory: true).path,
      "TMPDIR": expectedWorkspace.appendingPathComponent("tmp", isDirectory: true).path,
      "PYTHONNOUSERSITE": "1",
      "PYTHONDONTWRITEBYTECODE": "1",
      "PIP_CONFIG_FILE": "/dev/null",
      "PIP_NO_INDEX": "1",
      "PIP_DISABLE_PIP_VERSION_CHECK": "1",
      "PIP_NO_INPUT": "1",
    ]
    return [
      CommandInvocation(
        executablePath: executable.path,
        arguments: arguments,
        workingDirectoryPath: expectedWorkspace.path,
        environment: environment
      ),
    ]
  }

  static func managedPythonExecutableURL(
    workerExecutableURL: URL,
    pythonVersion: String = "3.14"
  ) -> URL {
    // The runtime lives in the XPC Service's own bundle
    // (OfflineRuntimeService.xpc/Contents/Resources). The Worker inherits the
    // Service's App Sandbox, which can read and execute its own bundle but
    // cannot open files in the host app's Contents/Resources.
    let runtimeDirectory = pythonVersion == "3.13"
      ? "managed-cpython-3.13"
      : "managed-cpython"
    let executable = pythonVersion == "3.13" ? "python3.13" : "python3.14"
    let workerURL = workerExecutableURL.standardizedFileURL
    return workerURL
      .deletingLastPathComponent()  // Contents/MacOS
      .deletingLastPathComponent()  // Contents
      .appendingPathComponent("Resources", isDirectory: true)
      .appendingPathComponent(runtimeDirectory, isDirectory: true)
      .appendingPathComponent("python", isDirectory: true)
      .appendingPathComponent("bin", isDirectory: true)
      .appendingPathComponent(executable)
  }

  private static func fileExistsWithoutFollowingSymlinks(_ url: URL) -> Bool {
    var metadata = stat()
    return url.path.withCString { lstat($0, &metadata) } == 0
  }

  private static func isPrivateOwnedDirectory(_ url: URL) -> Bool {
    var metadata = stat()
    let result = url.path.withCString { lstat($0, &metadata) }
    return result == 0
      && (metadata.st_mode & S_IFMT) == S_IFDIR
      && metadata.st_uid == geteuid()
      && (metadata.st_mode & 0o777) == 0o700
  }

  private static func isOwnedDirectory(_ url: URL) -> Bool {
    var metadata = stat()
    let result = url.path.withCString { lstat($0, &metadata) }
    return result == 0
      && (metadata.st_mode & S_IFMT) == S_IFDIR
      && metadata.st_uid == geteuid()
      && (metadata.st_mode & 0o022) == 0
  }

  private static func isRegularOwnedExecutable(_ url: URL) -> Bool {
    var metadata = stat()
    let result = url.path.withCString { lstat($0, &metadata) }
    return result == 0
      && (metadata.st_mode & S_IFMT) == S_IFREG
      && metadata.st_uid == geteuid()
      && metadata.st_nlink == 1
      && (metadata.st_mode & 0o111) != 0
  }

  private static func isVerifiedWheelFile(
    _ wheel: WheelDescriptor,
    wheelhouseURL: URL
  ) -> Bool {
    var metadata = stat()
    let result = wheelhouseURL.appendingPathComponent(wheel.filename).path.withCString {
      lstat($0, &metadata)
    }
    return result == 0
      && (metadata.st_mode & S_IFMT) == S_IFREG
      && metadata.st_uid == geteuid()
      && metadata.st_nlink == 1
      && (metadata.st_mode & 0o777) == 0o600
      && metadata.st_size >= 0
      && UInt64(metadata.st_size) == wheel.sizeBytes
  }

  // The capability probe reports only bounded, fixed diagnostic categories.
  static func response(
    arguments: [String],
    entitlementProbeAvailable: Bool = true,
    sandboxEnabled: Bool = false,
    sandboxInherited: Bool = false,
    networkClientEnabled: Bool = false,
    managedPythonProbeStatus: ManagedPythonProbeStatus = .notRun,
    managedPythonBundleFailureCode: String? = nil
  ) -> Data? {
    guard arguments.count == 2, arguments[1] == "--protocol-version" else {
      return nil
    }
    let managedPythonBundleValidity: Any
    if managedPythonProbeStatus == .notRun {
      managedPythonBundleValidity = NSNull()
    } else {
      managedPythonBundleValidity = managedPythonProbeStatus != .bundleInvalid
    }
    let bundleFailureCode: String?
    if managedPythonProbeStatus == .bundleInvalid {
      let candidate = managedPythonBundleFailureCode
        ?? ManagedPythonBundleFailureCode.bundlePathInvalid.rawValue
      guard ManagedPythonBundleFailureCode(rawValue: candidate) != nil else { return nil }
      bundleFailureCode = candidate
    } else {
      guard managedPythonBundleFailureCode == nil else { return nil }
      bundleFailureCode = nil
    }
    let workerReady = entitlementProbeAvailable
      && sandboxEnabled && sandboxInherited && !networkClientEnabled
      && managedPythonProbeStatus == .ready
    let payload: [String: Any] = [
      "schema_version": protocolVersion,
      "worker": identity,
      "protocol_version": protocolVersion,
      "worker_ready": workerReady,
      "entitlement_probe_available": entitlementProbeAvailable,
      "sandbox_enabled": sandboxEnabled,
      "sandbox_inherited": sandboxInherited,
      "network_client_enabled": networkClientEnabled,
      "managed_python_bundle_valid": managedPythonBundleValidity,
      "managed_python_bundle_failure_code": bundleFailureCode as Any? ?? NSNull(),
      "managed_python_probe_status": managedPythonProbeStatus.rawValue,
      "execution_enabled": false,
    ]
    guard let data = try? JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys]),
          !data.isEmpty, data.count <= 1024 else { return nil }
    return data
  }

  static func managedPythonRuntimeLaunches(
    workerExecutableURL: URL,
    pythonVersion: String = "3.14"
  ) -> Bool {
    managedPythonRuntimeProbe(
      workerExecutableURL: workerExecutableURL,
      pythonVersion: pythonVersion
    ) == .ready
  }

  static func managedPythonRuntimeProbe(
    workerExecutableURL: URL,
    pythonVersion: String = "3.14"
  ) -> ManagedPythonProbeStatus {
    guard managedPythonRuntimeIsValid(
      workerExecutableURL: workerExecutableURL,
      pythonVersion: pythonVersion
    ) else {
      return .bundleInvalid
    }
    let workerURL = workerExecutableURL.standardizedFileURL
    let interpreter = managedPythonExecutableURL(
      workerExecutableURL: workerURL,
      pythonVersion: pythonVersion
    )
    let process = Process()
    process.executableURL = interpreter
    process.arguments = ["--version"]
    process.environment = [
      "PATH": "/usr/bin:/bin", "LANG": "C", "LC_ALL": "C",
      "PYTHONNOUSERSITE": "1", "PYTHONDONTWRITEBYTECODE": "1",
    ]
    process.currentDirectoryURL = workerURL.deletingLastPathComponent()
    let output = Pipe()
    process.standardOutput = output
    process.standardError = output
    process.standardInput = FileHandle.nullDevice
    let terminated = DispatchSemaphore(value: 0)
    process.terminationHandler = { _ in terminated.signal() }
    do {
      try process.run()
    } catch {
      return .launchFailed
    }
    guard terminated.wait(timeout: .now() + 1) == .success else {
      process.terminate()
      if terminated.wait(timeout: .now() + 0.25) == .timedOut {
        _ = kill(process.processIdentifier, SIGKILL)
        _ = terminated.wait(timeout: .now() + 0.25)
      }
      return .timedOut
    }
    guard process.terminationReason == .exit else { return .abnormalTermination }
    guard process.terminationStatus == 0 else { return .nonzeroExit }
    guard let response = try? output.fileHandleForReading.read(upToCount: 65),
          !response.isEmpty else { return .outputUnavailable }
    return isExpectedManagedPythonVersionOutput(
      response,
      pythonVersion: pythonVersion
    ) ? .ready : .unexpectedOutput
  }

  static func decodeProbeDiagnostics(_ data: Data) -> ProbeResponse? {
    guard !data.isEmpty, data.count <= 1024,
          let object = try? JSONSerialization.jsonObject(with: data),
          let dictionary = object as? [String: Any],
          Set(dictionary.keys) == Set([
            "schema_version", "worker", "protocol_version", "worker_ready",
            "entitlement_probe_available", "sandbox_enabled", "sandbox_inherited",
            "network_client_enabled", "managed_python_bundle_valid",
            "managed_python_bundle_failure_code", "managed_python_probe_status",
            "execution_enabled",
          ]),
          let response = try? JSONDecoder().decode(ProbeResponse.self, from: data),
          let pythonStatus = ManagedPythonProbeStatus(rawValue: response.managed_python_probe_status)
    else { return nil }
    let expectedBundleValidity: Bool? = pythonStatus == .notRun
      ? nil
      : (pythonStatus != .bundleInvalid)
    let expectedBundleFailureValid: Bool
    if pythonStatus == .bundleInvalid {
      expectedBundleFailureValid = response.managed_python_bundle_failure_code.map {
        ManagedPythonBundleFailureCode(rawValue: $0) != nil
      } ?? false
    } else {
      expectedBundleFailureValid = response.managed_python_bundle_failure_code == nil
    }
    let expectedReady = response.entitlement_probe_available
      && response.sandbox_enabled && response.sandbox_inherited
      && !response.network_client_enabled && pythonStatus == .ready
    guard response.schema_version == protocolVersion,
          response.protocol_version == protocolVersion,
          response.worker == identity,
          response.managed_python_bundle_valid == expectedBundleValidity,
          expectedBundleFailureValid,
          response.worker_ready == expectedReady,
          !response.execution_enabled else { return nil }
    return response
  }

  static func decodeProbeResponse(_ data: Data) -> Bool {
    decodeProbeDiagnostics(data)?.worker_ready ?? false
  }

  static func isExpectedManagedPythonVersionOutput(_ data: Data) -> Bool {
    data.count <= 64 && data == Data("Python \(managedPythonVersion)\n".utf8)
  }

  static func isExpectedManagedPythonVersionOutput(
    _ data: Data,
    pythonVersion: String
  ) -> Bool {
    let expected = pythonVersion == "3.13"
      ? comfyUIManagedPythonVersion
      : managedPythonVersion
    return data.count <= 64 && data == Data("Python \(expected)\n".utf8)
  }

  static func managedPythonRuntimeIsValid(
    workerExecutableURL: URL,
    pythonVersion: String = "3.14"
  ) -> Bool {
    managedPythonBundleValidationFailure(
      workerExecutableURL: workerExecutableURL,
      pythonVersion: pythonVersion
    ) == nil
  }

  static func managedPythonBundleValidationFailure(
    workerExecutableURL: URL,
    pythonVersion: String = "3.14"
  ) -> ManagedPythonBundleFailureCode? {
    let supportedVersion = pythonVersion == "3.13" || pythonVersion == "3.14"
    guard supportedVersion else { return .provenanceValueMismatch }
    let isComfyUIRuntime = pythonVersion == "3.13"
    let runtimeDirectory = isComfyUIRuntime
      ? "managed-cpython-3.13"
      : "managed-cpython"
    let standardLibraryName = "python\(pythonVersion)"
    let interpreterName = "python\(pythonVersion)"
    let sharedLibraryName = "libpython\(pythonVersion).dylib"
    let expectedVersion = isComfyUIRuntime
      ? comfyUIManagedPythonVersion
      : managedPythonVersion
    let expectedAsset = isComfyUIRuntime
      ? comfyUIManagedPythonAsset
      : managedPythonAsset
    let expectedAssetID = isComfyUIRuntime
      ? comfyUIManagedPythonAssetID
      : managedPythonAssetID
    let expectedAssetSize = isComfyUIRuntime
      ? comfyUIManagedPythonAssetSizeBytes
      : managedPythonAssetSizeBytes
    let expectedAssetSHA256 = isComfyUIRuntime
      ? comfyUIManagedPythonAssetSHA256
      : managedPythonAssetSHA256
    let workerURL = workerExecutableURL.standardizedFileURL
    let macOSDirectory = workerURL.deletingLastPathComponent()
    let serviceContents = macOSDirectory.deletingLastPathComponent()
    let serviceBundle = serviceContents.deletingLastPathComponent()
    let xpcServices = serviceBundle.deletingLastPathComponent()
    let appContents = xpcServices.deletingLastPathComponent()
    let appBundle = appContents.deletingLastPathComponent()

    guard workerURL.lastPathComponent == "OfflineRuntimeWorker",
          macOSDirectory.lastPathComponent == "MacOS",
          serviceContents.lastPathComponent == "Contents",
          serviceBundle.lastPathComponent == "OfflineRuntimeService.xpc",
          xpcServices.lastPathComponent == "XPCServices",
          appContents.lastPathComponent == "Contents",
          appBundle.pathExtension == "app" else {
      return .bundlePathInvalid
    }
    guard [
      appBundle, appContents, xpcServices, serviceBundle,
      serviceContents, macOSDirectory,
    ].allSatisfy(isRealDirectory) else {
      return .bundleDirectoryInvalid
    }
    guard isRegularFile(workerURL, executable: true) else {
      return .workerExecutableInvalid
    }

    let resources = serviceContents.appendingPathComponent("Resources", isDirectory: true)
    let managedRoot = resources.appendingPathComponent(runtimeDirectory, isDirectory: true)
    let pythonRoot = managedRoot.appendingPathComponent("python", isDirectory: true)
    let binRoot = pythonRoot.appendingPathComponent("bin", isDirectory: true)
    let libRoot = pythonRoot.appendingPathComponent("lib", isDirectory: true)
    let standardLibrary = libRoot.appendingPathComponent(standardLibraryName, isDirectory: true)
    guard isRealDirectory(resources) else { return .resourcesDirectoryInvalid }
    guard isRealDirectory(managedRoot) else { return .managedPythonDirectoryInvalid }
    guard isRealDirectory(pythonRoot) else { return .pythonDirectoryInvalid }
    guard isRealDirectory(binRoot) else { return .binDirectoryInvalid }
    guard isRealDirectory(libRoot) else { return .libDirectoryInvalid }
    guard isRealDirectory(standardLibrary) else {
      return .standardLibraryDirectoryInvalid
    }

    let interpreter = binRoot.appendingPathComponent(interpreterName)
    let sharedLibrary = libRoot.appendingPathComponent(sharedLibraryName)
    let license = standardLibrary.appendingPathComponent("LICENSE.txt")
    let provenance = managedRoot.appendingPathComponent("PROVENANCE.json")

    guard isRegularFile(interpreter, executable: true) else { return .interpreterInvalid }
    if let failure = machOValidationFailure(interpreter) {
      switch failure {
      case .openFailed: return .interpreterOpenFailed
      case .metadataInvalid: return .interpreterMetadataInvalid
      case .headerUnreadable: return .interpreterHeaderUnreadable
      case .architectureMismatch: return .interpreterArchitectureInvalid
      }
    }
    guard isRegularFile(sharedLibrary) else { return .sharedLibraryInvalid }
    if let failure = machOValidationFailure(sharedLibrary) {
      switch failure {
      case .openFailed: return .sharedLibraryOpenFailed
      case .metadataInvalid: return .sharedLibraryMetadataInvalid
      case .headerUnreadable: return .sharedLibraryHeaderUnreadable
      case .architectureMismatch: return .sharedLibraryArchitectureInvalid
      }
    }
    guard isRegularFile(license) else { return .licenseInvalid }

    guard let provenanceData = readBoundedRegularFile(
      provenance,
      maximumBytes: maximumProvenanceBytes
    ) else {
      return .provenanceUnreadable
    }
    guard let object = try? JSONSerialization.jsonObject(with: provenanceData),
          let metadata = object as? [String: Any] else {
      return .provenanceJSONInvalid
    }
    guard Set(metadata.keys) == Set([
      "schema_version", "upstream", "release", "asset", "asset_id",
      "asset_size_bytes", "asset_sha256", "python_version", "target",
      "gil_enabled", "verification",
    ]), metadata["schema_version"] as? Int == 1 else {
      return .provenanceSchemaInvalid
    }
    guard metadata["upstream"] as? String == "astral-sh/python-build-standalone",
          metadata["release"] as? String == "20261124",
          metadata["asset"] as? String == expectedAsset,
          metadata["asset_id"] as? String == expectedAssetID,
          metadata["asset_size_bytes"] as? Int == expectedAssetSize,
          metadata["asset_sha256"] as? String == expectedAssetSHA256,
          metadata["python_version"] as? String == expectedVersion,
          metadata["target"] as? String == "macos-arm64",
          metadata["gil_enabled"] as? Bool == true,
          metadata["verification"] as? String == "sha256_verified_before_extraction" else {
      return .provenanceValueMismatch
    }
    return nil
  }

  private static func isRealDirectory(_ url: URL) -> Bool {
    var metadata = stat()
    let result = url.path.withCString { path in
      lstat(path, &metadata)
    }
    return result == 0 && (metadata.st_mode & S_IFMT) == S_IFDIR
  }

  private static func isRegularFile(_ url: URL, executable: Bool = false) -> Bool {
    var metadata = stat()
    let result = url.path.withCString { path in
      lstat(path, &metadata)
    }
    guard result == 0, (metadata.st_mode & S_IFMT) == S_IFREG else {
      return false
    }
    return !executable || (metadata.st_mode & 0o111) != 0
  }

  // The packaged artifact is specifically macOS arm64. Provenance alone does
  // not prove that the extracted executable and shared library have the
  // expected Mach-O CPU type, so inspect their headers without executing them.
  private enum MachOValidationFailure {
    case openFailed
    case metadataInvalid
    case headerUnreadable
    case architectureMismatch
  }

  private static func machOValidationFailure(
    _ url: URL
  ) -> MachOValidationFailure? {
    let descriptor = url.path.withCString { path in
      open(path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard descriptor >= 0 else { return .openFailed }
    defer { _ = close(descriptor) }

    var metadata = stat()
    guard fstat(descriptor, &metadata) == 0,
          (metadata.st_mode & S_IFMT) == S_IFREG,
          metadata.st_size >= 32 else {
      return .metadataInvalid
    }

    var header = [UInt8](repeating: 0, count: 8)
    var offset = 0
    while offset < header.count {
      let count = header.withUnsafeMutableBufferPointer { bytes in
        read(descriptor, bytes.baseAddress?.advanced(by: offset), bytes.count - offset)
      }
      if count < 0 && errno == EINTR { continue }
      guard count > 0 else { return .headerUnreadable }
      offset += count
    }

    // MH_MAGIC_64 little-endian followed by CPU_TYPE_ARM64 (0x0100000c).
    guard header == [0xcf, 0xfa, 0xed, 0xfe, 0x0c, 0x00, 0x00, 0x01] else {
      return .architectureMismatch
    }
    return nil
  }

  private static func readBoundedRegularFile(
    _ url: URL,
    maximumBytes: Int
  ) -> Data? {
    let descriptor = url.path.withCString { path in
      open(path, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard descriptor >= 0 else { return nil }
    defer { _ = close(descriptor) }

    var metadata = stat()
    guard fstat(descriptor, &metadata) == 0,
          (metadata.st_mode & S_IFMT) == S_IFREG,
          metadata.st_size > 0,
          metadata.st_size <= off_t(maximumBytes) else {
      return nil
    }

    var data = Data()
    data.reserveCapacity(Int(metadata.st_size))
    var buffer = [UInt8](repeating: 0, count: 1024)
    while true {
      let count = buffer.withUnsafeMutableBufferPointer { bytes in
        read(descriptor, bytes.baseAddress, bytes.count)
      }
      if count < 0 && errno == EINTR { continue }
      guard count >= 0 else { return nil }
      if count == 0 { break }
      guard data.count <= maximumBytes - count else { return nil }
      data.append(contentsOf: buffer.prefix(count))
    }
    return data.count == Int(metadata.st_size) ? data : nil
  }

  static func decodeWheelChunkResponse(
    _ data: Data,
    expectedStageID: String,
    expectedFilename: String,
    expectedNextOffset: UInt64,
    expectedComplete: Bool
  ) -> Bool {
    guard !data.isEmpty, data.count <= 1024,
          isIdentifier(expectedStageID),
          isSafeWheelFilename(expectedFilename),
          let object = try? JSONSerialization.jsonObject(with: data),
          let dictionary = object as? [String: Any],
          Set(dictionary.keys) == Set([
            "schema_version", "stage_id", "filename", "next_offset", "complete",
          ]),
          let response = try? JSONDecoder().decode(WheelChunkResponse.self, from: data)
    else {
      return false
    }
    return response.schema_version == protocolVersion
      && response.stage_id == expectedStageID
      && response.filename == expectedFilename
      && response.next_offset == expectedNextOffset
      && response.complete == expectedComplete
  }

  static func decodeVerifiedStageResponse(_ data: Data, expectedStageID: String) -> Bool {
    guard !data.isEmpty, data.count <= 512,
          isIdentifier(expectedStageID),
          let object = try? JSONSerialization.jsonObject(with: data),
          let dictionary = object as? [String: Any],
          Set(dictionary.keys) == Set(["schema_version", "stage_id", "status"]),
          let response = try? JSONDecoder().decode(StageVerifyResponse.self, from: data)
    else {
      return false
    }
    return response.schema_version == protocolVersion
      && response.stage_id == expectedStageID
      && response.status == "verified"
  }

  static func decodeDiscardedStageResponse(_ data: Data, expectedStageID: String) -> Bool {
    guard !data.isEmpty, data.count <= 512,
          isIdentifier(expectedStageID),
          let object = try? JSONSerialization.jsonObject(with: data),
          let dictionary = object as? [String: Any],
          Set(dictionary.keys) == Set(["schema_version", "stage_id", "status"]),
          let response = try? JSONDecoder().decode(StagePrepareResponse.self, from: data)
    else {
      return false
    }
    return response.schema_version == protocolVersion
      && response.stage_id == expectedStageID
      && response.status == "discarded"
  }

  static func decodePreparedStageResponse(_ data: Data, expectedStageID: String) -> Bool {
    guard !data.isEmpty, data.count <= 512,
          isIdentifier(expectedStageID),
          let object = try? JSONSerialization.jsonObject(with: data),
          let dictionary = object as? [String: Any],
          Set(dictionary.keys) == Set(["schema_version", "stage_id", "status"]),
          let response = try? JSONDecoder().decode(StagePrepareResponse.self, from: data)
    else {
      return false
    }
    return response.schema_version == protocolVersion
      && response.stage_id == expectedStageID
      && response.status == "prepared"
  }

  static func decodeRequest(_ data: Data) -> Request? {
    guard !data.isEmpty, data.count <= maximumRequestBytes else { return nil }
    guard
      let object = try? JSONSerialization.jsonObject(with: data),
      let dictionary = object as? [String: Any],
      Set(dictionary.keys) == Set([
        "schema_version", "request_id", "command", "stage_id",
        "bundle_fingerprint", "runtime_id", "python_version",
        "timeout_seconds", "wheels",
      ]),
      let wheelEntries = dictionary["wheels"] as? [[String: Any]],
      wheelEntries.allSatisfy({
        Set($0.keys) == Set(["filename", "size_bytes", "sha256"])
      })
    else {
      return nil
    }

    guard let request = try? JSONDecoder().decode(Request.self, from: data) else {
      return nil
    }
    guard request.schemaVersion == protocolVersion,
          isIdentifier(request.requestID),
          isIdentifier(request.stageID),
          isFingerprint(request.bundleFingerprint),
          (request.runtimeID == "diffusers" && request.pythonVersion == "3.14")
            || (request.runtimeID == "comfyui" && request.pythonVersion == "3.13"),
          (1...maximumTimeoutSeconds).contains(request.timeoutSeconds),
          request.wheels.count <= maximumWheelCount,
          request.wheels.allSatisfy({
            isSafeWheelFilename($0.filename)
              && $0.sizeBytes > 0
              && $0.sizeBytes <= maximumWheelSizeBytes
              && isFingerprint($0.sha256)
          }),
          Set(request.wheels.map(\.filename)).count == request.wheels.count,
          request.wheels.map(\.filename) == request.wheels.map(\.filename).sorted()
    else {
      return nil
    }

    let (wheelhouseSize, wheelhouseOverflow) = request.wheels.reduce(into: (UInt64(0), false)) {
      total, wheel in
      let (nextTotal, overflow) = total.0.addingReportingOverflow(wheel.sizeBytes)
      total = (overflow ? UInt64.max : nextTotal, total.1 || overflow)
    }
    guard !wheelhouseOverflow,
          wheelhouseSize <= maximumWheelhouseSizeBytes else {
      return nil
    }

    if request.command == .installWheels {
      guard !request.wheels.isEmpty else { return nil }
    } else if !request.wheels.isEmpty {
      return nil
    }
    return request
  }


  static func decodeRuntimeOutputManifest(
    _ data: Data,
    expectedRequest: Request
  ) -> Bool {
    guard expectedRequest.command == .validateEnvironment,
          expectedRequest.wheels.isEmpty,
          !data.isEmpty,
          data.count <= maximumRuntimeOutputManifestBytes,
          let payload = try? JSONSerialization.jsonObject(with: data) as? [String: Any],
          Set(payload.keys) == Set([
            "schema_version", "request_id", "stage_id", "bundle_fingerprint",
            "entries", "total_bytes",
          ]),
          let schemaNumber = payload["schema_version"] as? NSNumber,
          CFGetTypeID(schemaNumber) != CFBooleanGetTypeID(),
          schemaNumber.int64Value == Int64(runtimeOutputManifestVersion),
          schemaNumber.doubleValue == Double(runtimeOutputManifestVersion),
          payload["request_id"] as? String == expectedRequest.requestID,
          payload["stage_id"] as? String == expectedRequest.stageID,
          payload["bundle_fingerprint"] as? String == expectedRequest.bundleFingerprint,
          let entries = payload["entries"] as? [[String: Any]],
          !entries.isEmpty,
          entries.count <= maximumRuntimeOutputEntries,
          let totalNumber = payload["total_bytes"] as? NSNumber,
          CFGetTypeID(totalNumber) != CFBooleanGetTypeID(),
          totalNumber.int64Value >= 0,
          totalNumber.doubleValue == Double(totalNumber.int64Value) else {
      return false
    }
    var seen = Set<String>()
    var entryTypes = [String: String]()
    var total: UInt64 = 0
    for entry in entries {
      guard Set(entry.keys) == Set(["path", "type", "mode", "size_bytes", "sha256"]),
            let path = entry["path"] as? String,
            isSafeRuntimeOutputPath(path),
            seen.insert(path).inserted,
            let type = entry["type"] as? String,
            let modeNumber = entry["mode"] as? NSNumber,
            CFGetTypeID(modeNumber) != CFBooleanGetTypeID(),
            modeNumber.int64Value >= 0,
            modeNumber.int64Value <= 0o777,
            modeNumber.doubleValue == Double(modeNumber.int64Value),
            let sizeNumber = entry["size_bytes"] as? NSNumber,
            CFGetTypeID(sizeNumber) != CFBooleanGetTypeID(),
            sizeNumber.int64Value >= 0,
            sizeNumber.doubleValue == Double(sizeNumber.int64Value),
            let digest = entry["sha256"] as? String else {
        return false
      }
      let mode = Int(modeNumber.int64Value)
      guard (mode & 0o7022) == 0, (mode & 0o400) != 0 else { return false }
      entryTypes[path] = type
      let size = UInt64(sizeNumber.int64Value)
      if type == "directory" {
        guard (mode & 0o500) == 0o500, size == 0, digest.isEmpty else { return false }
      } else if type == "file" {
        guard digest.range(
          of: "^[0-9a-f]{64}$",
          options: .regularExpression
        ) != nil,
        size <= maximumRuntimeOutputBytes,
        total <= maximumRuntimeOutputBytes - size else {
          return false
        }
        total += size
      } else {
        return false
      }
    }
    for path in entryTypes.keys {
      let parent = path.split(separator: "/").dropLast().joined(separator: "/")
      if !parent.isEmpty && entryTypes[parent] != "directory" {
        return false
      }
    }
    return total == UInt64(totalNumber.int64Value)
  }

  static func isSafeRuntimeOutputPath(_ path: String) -> Bool {
    guard !path.isEmpty, path.utf8.count <= 4096,
          !path.hasPrefix("/"), !path.contains("\\") else {
      return false
    }
    let components = path.split(separator: "/", omittingEmptySubsequences: false)
    return !components.isEmpty && components.count <= 64
      && !path.unicodeScalars.contains(where: { $0.value == 0 })
      && components.allSatisfy {
        !$0.isEmpty && $0 != "." && $0 != ".." && $0.utf8.count <= 255
      }
  }

  static func decodeExecutionResponse(
    _ data: Data,
    expectedRequest: Request
  ) -> Response? {
    guard !data.isEmpty,
          data.count <= maximumResponseBytes,
          let object = try? JSONSerialization.jsonObject(with: data),
          let dictionary = object as? [String: Any],
          (Set(dictionary.keys) == Set([
            "schema_version", "request_id", "worker", "command",
            "status", "elapsed_ms",
          ]) || Set(dictionary.keys) == Set([
            "schema_version", "request_id", "worker", "command",
            "status", "error_code", "elapsed_ms",
          ])),
          let response = try? JSONDecoder().decode(Response.self, from: data),
          response.schemaVersion == protocolVersion,
          response.requestID == expectedRequest.requestID,
          response.worker == identity,
          response.command == expectedRequest.command,
          response.elapsedMilliseconds >= 0 else {
      return nil
    }
    switch response.status {
    case .succeeded:
      return response.errorCode == nil ? response : nil
    case .failed, .cancelled:
      guard let errorCode = response.errorCode, isSafeErrorCode(errorCode) else {
        return nil
      }
      return response
    }
  }

  static func encodeResponse(_ response: Response) -> Data? {
    guard response.schemaVersion == protocolVersion,
          isIdentifier(response.requestID),
          response.worker == identity,
          response.elapsedMilliseconds >= 0
    else {
      return nil
    }
    if let errorCode = response.errorCode, !isSafeErrorCode(errorCode) {
      return nil
    }
    guard let data = try? JSONEncoder().encode(response),
          !data.isEmpty,
          data.count <= maximumResponseBytes
    else {
      return nil
    }
    return data
  }

  static func validatesSigningMetadata(
    identifier: String?,
    teamIdentifier: String?,
    entitlements: [String: Any],
    expectedTeamIdentifier: String
  ) -> Bool {
    guard identifier == "dev.miladshz.myagent.OfflineRuntimeWorker",
          let teamIdentifier,
          teamIdentifier == expectedTeamIdentifier,
          teamIdentifier.range(
            of: "^[A-Z0-9]{10}$",
            options: .regularExpression
          ) != nil,
          entitlements["com.apple.security.app-sandbox"] as? Bool == true,
          entitlements["com.apple.security.inherit"] as? Bool == true
    else {
      return false
    }

    // Permit only the two required sandbox entitlements and an optional
    // false get-task-allow value. Network, file-picker and automation
    // capabilities are never accepted for this worker.
    let allowedKeys: Set<String> = [
      "com.apple.security.app-sandbox",
      "com.apple.security.inherit",
      "com.apple.security.get-task-allow",
    ]
    guard Set(entitlements.keys).isSubset(of: allowedKeys) else {
      return false
    }
    if let getTaskAllow = entitlements["com.apple.security.get-task-allow"],
       (getTaskAllow as? Bool) != false {
      return false
    }
    return true
  }

  private static func isFingerprint(_ value: String) -> Bool {
    value.utf8.count == 64 && value.utf8.allSatisfy { byte in
      (48...57).contains(byte) || (97...102).contains(byte)
    }
  }

  static func isIdentifier(_ value: String) -> Bool {
    value.utf8.count == 32 && value.utf8.allSatisfy { byte in
      (48...57).contains(byte) || (97...102).contains(byte)
    }
  }

  private static func isSafeWheelFilename(_ value: String) -> Bool {
    guard value.utf8.count <= 255,
          value.hasSuffix(".whl"),
          !value.contains(".."),
          !value.contains("/"),
          !value.contains("\\")
    else {
      return false
    }
    guard let first = value.utf8.first,
          (48...57).contains(first) || (65...90).contains(first)
            || (97...122).contains(first)
    else {
      return false
    }
    return value.utf8.allSatisfy { byte in
      (48...57).contains(byte) || (65...90).contains(byte)
        || (97...122).contains(byte) || [45, 46, 43, 95, 33].contains(byte)
    }
  }

  static func workerProcessExitFailureCode(_ status: Int32) -> String {
    switch status {
    case 64: return "worker_execution_request_invalid"
    case 78: return "worker_entitlement_probe_unavailable"
    default: return "worker_process_nonzero_exit"
    }
  }

  private static func isSafeErrorCode(_ value: String) -> Bool {
    !value.isEmpty && value.utf8.count <= 64 && value.utf8.allSatisfy { byte in
      (48...57).contains(byte) || (97...122).contains(byte) || byte == 95
    }
  }
}


enum OfflineRuntimeStreamProtocol {
  static let maximumInputHeaderBytes = OfflineRuntimeWorkerProtocol.maximumRequestBytes
  static let maximumOutputHeaderBytes =
    OfflineRuntimeWorkerProtocol.maximumRuntimeOutputManifestBytes

  static func headerLength(prefix: Data, maximum: Int) -> Int? {
    guard prefix.count == 4, maximum > 0 else { return nil }
    let bytes = [UInt8](prefix)
    let length = (UInt32(bytes[0]) << 24)
      | (UInt32(bytes[1]) << 16)
      | (UInt32(bytes[2]) << 8)
      | UInt32(bytes[3])
    guard length > 0, UInt64(length) <= UInt64(maximum) else { return nil }
    return Int(length)
  }

  static func headerPrefix(length: Int, maximum: Int) -> Data? {
    guard length > 0, length <= maximum, UInt64(length) <= UInt64(UInt32.max) else {
      return nil
    }
    let value = UInt32(length)
    return Data([
      UInt8((value >> 24) & 0xff),
      UInt8((value >> 16) & 0xff),
      UInt8((value >> 8) & 0xff),
      UInt8(value & 0xff),
    ])
  }

  static func expectedWheelPayloadBytes(
    request: OfflineRuntimeWorkerProtocol.Request
  ) -> UInt64? {
    guard request.command == .installWheels, !request.wheels.isEmpty else { return nil }
    var total: UInt64 = 0
    for wheel in request.wheels {
      let (next, overflow) = total.addingReportingOverflow(wheel.sizeBytes)
      guard !overflow,
            next <= OfflineRuntimeWorkerProtocol.maximumWheelhouseSizeBytes else {
        return nil
      }
      total = next
    }
    return total
  }
}
