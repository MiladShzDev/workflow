import Foundation

@objc(ComfyUIHostXPCProtocol)
protocol ComfyUIHostXPCProtocol {
  func getCapabilities(reply: @escaping (Data?) -> Void)
#if COMFYUI_ISOLATION_PROBE
  func runIsolationProbeEvidence(reply: @escaping (Data?) -> Void)
#endif
  func requestLaunch(requestData: Data, reply: @escaping (Data?) -> Void)
  func cancelLaunch(requestID: String, reply: @escaping (Data?) -> Void)
  func stopProcess(requestID: String, reply: @escaping (Data?) -> Void)
}

struct ComfyUIHostCapabilities: Codable, Equatable {
  let schemaVersion: Int
  let service: String
  let helperIdentityVerified: Bool
  let processSandboxed: Bool
  let networkEgressDenied: Bool
  let filesystemScopeEnforced: Bool
  let customNodeExecutionSupported: Bool
  let processLaunchEnabled: Bool
  let status: String

  static let failClosed = ComfyUIHostCapabilities(
    schemaVersion: 1,
    service: "managed-comfyui-host",
    helperIdentityVerified: false,
    processSandboxed: false,
    networkEgressDenied: false,
    filesystemScopeEnforced: false,
    customNodeExecutionSupported: false,
    processLaunchEnabled: false,
    status: "isolation_unqualified"
  )

  var isValid: Bool {
    schemaVersion == 1
      && service == "managed-comfyui-host"
      && status.utf8.count <= 64
      && !status.isEmpty
      && (!processLaunchEnabled
        || (helperIdentityVerified && processSandboxed
          && networkEgressDenied && filesystemScopeEnforced))
      && (!customNodeExecutionSupported || processLaunchEnabled)
  }
}

struct ComfyUIHostLaunchRequest: Codable, Equatable {
  let schemaVersion: Int
  let requestID: String
  let executable: String
  let arguments: [String]
  let workingDirectory: String
  let endpoint: String
  let dataRoot: String
  let runtimeVersion: String
  let runtimeFingerprint: String
  let nodeSetFingerprint: String
  let filesystemScopeFingerprint: String
  let executionMode: String
  let packageIDs: [String]
  let extraModelPathsConfigBase64: String?

  enum CodingKeys: String, CodingKey {
    case schemaVersion = "schema_version"
    case requestID = "request_id"
    case executable
    case arguments
    case workingDirectory = "working_directory"
    case endpoint
    case dataRoot = "data_root"
    case runtimeVersion = "runtime_version"
    case runtimeFingerprint = "runtime_fingerprint"
    case nodeSetFingerprint = "node_set_fingerprint"
    case filesystemScopeFingerprint = "filesystem_scope_fingerprint"
    case executionMode = "execution_mode"
    case packageIDs = "package_ids"
    case extraModelPathsConfigBase64 = "extra_model_paths_config_base64"
  }

  var isValid: Bool {
    guard schemaVersion == 2,
          Self.isValidIdentifier(requestID, maximum: 128),
          Self.isFingerprint(runtimeFingerprint),
          Self.isFingerprint(nodeSetFingerprint),
          Self.isFingerprint(filesystemScopeFingerprint),
          !runtimeVersion.isEmpty,
          runtimeVersion.utf8.count <= 128,
          executionMode == "sandboxed" || executionMode == "trusted_local",
          Self.isAbsolutePath(executable),
          Self.isAbsolutePath(workingDirectory),
          Self.isAbsolutePath(dataRoot),
          arguments.count >= 11,
          arguments.count <= 64,
          arguments.allSatisfy({ !$0.isEmpty && $0.utf8.count <= 4096 }),
          arguments[0].hasSuffix("/main.py"),
          let port = Self.validatedPort(endpoint),
          let portArgument = arguments.firstIndex(of: "--port"),
          portArgument + 1 < arguments.count,
          arguments[portArgument + 1] == String(port),
          Self.hasArgumentPair(arguments, "--base-directory", dataRoot),
          Self.hasArgumentPair(arguments, "--input-directory", dataRoot + "/input"),
          Self.hasArgumentPair(arguments, "--output-directory", dataRoot + "/output"),
          Self.hasArgumentPair(arguments, "--listen", "127.0.0.1"),
          arguments.contains("--disable-auto-launch"),
          arguments.contains("--offline"),
          arguments.contains("--disable-all-custom-nodes"),
          packageIDs.count <= 128,
          packageIDs.allSatisfy({ Self.isValidIdentifier($0, maximum: 128) }) else {
      return false
    }

    if let config = extraModelPathsConfigBase64 {
      guard let decoded = Data(base64Encoded: config),
            !decoded.isEmpty,
            decoded.count <= 64 * 1024,
            let object = try? JSONSerialization.jsonObject(with: decoded),
            object is [String: Any],
            Self.hasArgumentPair(
              arguments,
              "--extra-model-paths-config",
              dataRoot + "/myagent-extra-model-paths.yaml"
            ) else {
        return false
      }
    } else if arguments.contains("--extra-model-paths-config") {
      return false
    }
    return true
  }

  private static func hasArgumentPair(
    _ arguments: [String],
    _ name: String,
    _ value: String
  ) -> Bool {
    guard let index = arguments.firstIndex(of: name),
          index + 1 < arguments.count else {
      return false
    }
    return arguments[index + 1] == value
  }

  private static func isAbsolutePath(_ value: String) -> Bool {
    value.hasPrefix("/") && !value.contains("\0")
  }

  private static func validatedPort(_ endpoint: String) -> Int? {
    guard let components = URLComponents(string: endpoint),
          components.scheme == "http",
          components.host == "127.0.0.1",
          components.user == nil,
          components.password == nil,
          components.path.isEmpty || components.path == "/",
          components.query == nil,
          components.fragment == nil,
          let port = components.port,
          (1024...65535).contains(port) else {
      return nil
    }
    return port
  }

  private static func isValidIdentifier(_ value: String, maximum: Int) -> Bool {
    !value.isEmpty
      && value.utf8.count <= maximum
      && value.range(of: "^[A-Za-z0-9._:-]+$", options: .regularExpression) != nil
  }

  private static func isFingerprint(_ value: String) -> Bool {
    value.range(of: "^[a-f0-9]{64}$", options: .regularExpression) != nil
  }
}

struct ComfyUIHostOperationResponse: Codable, Equatable {
  let schemaVersion: Int
  let requestID: String
  let accepted: Bool
  let errorCode: String
  let status: String
}

enum ComfyUIHostProtocolCodec {
  static let maximumRequestBytes = 128 * 1024
  static let maximumResponseBytes = 4 * 1024
  static let maximumRequestIDBytes = 128

  static func encode<T: Encodable>(_ value: T) -> Data? {
    guard let data = try? JSONEncoder().encode(value),
          data.count <= maximumResponseBytes else {
      return nil
    }
    return data
  }

  static func decodeLaunchRequest(_ data: Data) -> ComfyUIHostLaunchRequest? {
    guard !data.isEmpty, data.count <= maximumRequestBytes,
          let request = try? JSONDecoder().decode(ComfyUIHostLaunchRequest.self, from: data),
          request.isValid else {
      return nil
    }
    return request
  }

  static func isValidRequestID(_ requestID: String) -> Bool {
    !requestID.isEmpty
      && requestID.utf8.count <= maximumRequestIDBytes
      && requestID.range(
        of: "^[A-Za-z0-9._:-]+$",
        options: .regularExpression
      ) != nil
  }

  static func unavailableResponse(requestID: String) -> Data? {
    encode(ComfyUIHostOperationResponse(
      schemaVersion: 1,
      requestID: requestID,
      accepted: false,
      errorCode: "COMFYUI_HOST_ISOLATION_NOT_QUALIFIED",
      status: "isolation_unqualified"
    ))
  }
}


#if COMFYUI_ISOLATION_PROBE
struct ComfyUIIsolationProbeEvidence: Codable, Equatable {
  let schemaVersion: Int
  let processIdentifier: Int32
  let bundleIdentifier: String
  let teamIdentifier: String
  let unixSocketRoundTripSucceeded: Bool
  let ipv4TCPSocketErrno: Int32
  let ipv4TCPConnectErrno: Int32
}

extension ComfyUIHostProtocolCodec {
  static let maximumIsolationEvidenceBytes = 4 * 1024

  static func encodeIsolationEvidence(_ evidence: ComfyUIIsolationProbeEvidence) -> Data? {
    guard let data = try? JSONEncoder().encode(evidence),
          data.count <= maximumIsolationEvidenceBytes else {
      return nil
    }
    return data
  }
}
#endif
