import Foundation

enum OfflineRuntimeWorkerProtocol {
  static let protocolVersion = 1
  static let identity = "managed-offline-runtime-worker"
  static let maximumRequestBytes = 64 * 1024
  static let maximumResponseBytes = 4 * 1024
  static let maximumWheelCount = 256
  static let maximumTimeoutSeconds = 30 * 60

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

  struct Request: Codable, Equatable {
    let schemaVersion: Int
    let requestID: String
    let command: Command
    let stageID: String
    let timeoutSeconds: Int
    let wheelFilenames: [String]

    enum CodingKeys: String, CodingKey {
      case schemaVersion = "schema_version"
      case requestID = "request_id"
      case command
      case stageID = "stage_id"
      case timeoutSeconds = "timeout_seconds"
      case wheelFilenames = "wheel_filenames"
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

  // This read-only probe remains the only worker invocation accepted by the
  // executable until the XPC service can verify the nested code and sandbox.
  static func response(arguments: [String]) -> Data? {
    guard arguments.count == 2, arguments[1] == "--protocol-version" else {
      return nil
    }

    let payload: [String: Any] = [
      "schema_version": protocolVersion,
      "worker": identity,
      "protocol_version": protocolVersion,
      "execution_enabled": false,
    ]
    guard
      let data = try? JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys]),
      !data.isEmpty,
      data.count <= 512
    else {
      return nil
    }
    return data
  }

  static func decodeRequest(_ data: Data) -> Request? {
    guard !data.isEmpty, data.count <= maximumRequestBytes else { return nil }
    guard
      let object = try? JSONSerialization.jsonObject(with: data),
      let dictionary = object as? [String: Any],
      Set(dictionary.keys) == Set([
        "schema_version", "request_id", "command", "stage_id",
        "timeout_seconds", "wheel_filenames",
      ])
    else {
      return nil
    }

    guard let request = try? JSONDecoder().decode(Request.self, from: data) else {
      return nil
    }
    guard request.schemaVersion == protocolVersion,
          isIdentifier(request.requestID),
          isIdentifier(request.stageID),
          (1...maximumTimeoutSeconds).contains(request.timeoutSeconds),
          request.wheelFilenames.count <= maximumWheelCount,
          request.wheelFilenames.allSatisfy(isSafeWheelFilename),
          Set(request.wheelFilenames).count == request.wheelFilenames.count,
          request.wheelFilenames == request.wheelFilenames.sorted()
    else {
      return nil
    }

    if request.command == .installWheels {
      guard !request.wheelFilenames.isEmpty else { return nil }
    } else if !request.wheelFilenames.isEmpty {
      return nil
    }
    return request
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

  private static func isIdentifier(_ value: String) -> Bool {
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

  private static func isSafeErrorCode(_ value: String) -> Bool {
    !value.isEmpty && value.utf8.count <= 64 && value.utf8.allSatisfy { byte in
      (48...57).contains(byte) || (97...122).contains(byte) || byte == 95
    }
  }
}
