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
  let runtimeFingerprint: String
  let nodeSetFingerprint: String
  let filesystemScopeFingerprint: String

  var isValid: Bool {
    schemaVersion == 1
      && Self.isValidIdentifier(requestID, maximum: 128)
      && Self.isFingerprint(runtimeFingerprint)
      && Self.isFingerprint(nodeSetFingerprint)
      && Self.isFingerprint(filesystemScopeFingerprint)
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
  static let maximumRequestBytes = 16 * 1024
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
