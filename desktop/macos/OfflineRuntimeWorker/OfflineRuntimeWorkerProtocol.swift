import Foundation

enum OfflineRuntimeWorkerProtocol {
  static let protocolVersion = 1
  static let identity = "managed-offline-runtime-worker"
  static let macOSAppGroupSuffix = "dev.miladshz.myagent.offline-runtime"
  static let workerExecutablePathComponents = ["Contents", "MacOS", "OfflineRuntimeWorker"]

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
  static let maximumRequestBytes = 64 * 1024
  static let maximumResponseBytes = 4 * 1024
  static let maximumWheelCount = 128
  static let maximumWheelSizeBytes: UInt64 = 2 * 1024 * 1024 * 1024
  static let maximumChunkBytes = 256 * 1024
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
    let timeoutSeconds: Int
    let wheels: [WheelDescriptor]

    enum CodingKeys: String, CodingKey {
      case schemaVersion = "schema_version"
      case requestID = "request_id"
      case command
      case stageID = "stage_id"
      case bundleFingerprint = "bundle_fingerprint"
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

  struct ProbeResponse: Decodable {
    let schema_version: Int
    let worker: String
    let protocol_version: Int
    let worker_ready: Bool
    let sandbox_enabled: Bool
    let sandbox_inherited: Bool
    let network_client_enabled: Bool
    let execution_enabled: Bool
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

  // The read-only probe remains the only worker invocation. Package execution
  // stays disabled until fixed CPython command dispatch, output transfer and
  // target-host confinement validation are implemented.
  static func response(
    arguments: [String],
    sandboxEnabled: Bool = false,
    sandboxInherited: Bool = false,
    networkClientEnabled: Bool = false
  ) -> Data? {
    guard arguments.count == 2, arguments[1] == "--protocol-version" else {
      return nil
    }

    let workerReady = sandboxEnabled && sandboxInherited && !networkClientEnabled
    let payload: [String: Any] = [
      "schema_version": protocolVersion,
      "worker": identity,
      "protocol_version": protocolVersion,
      "worker_ready": workerReady,
      "sandbox_enabled": sandboxEnabled,
      "sandbox_inherited": sandboxInherited,
      "network_client_enabled": networkClientEnabled,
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

  static func decodeProbeResponse(_ data: Data) -> Bool {
    guard !data.isEmpty, data.count <= 512,
          let object = try? JSONSerialization.jsonObject(with: data),
          let dictionary = object as? [String: Any],
          Set(dictionary.keys) == Set([
            "schema_version", "worker", "protocol_version", "worker_ready",
            "sandbox_enabled", "sandbox_inherited", "network_client_enabled",
            "execution_enabled",
          ]),
          let response = try? JSONDecoder().decode(ProbeResponse.self, from: data)
    else {
      return false
    }
    return response.schema_version == protocolVersion
      && response.protocol_version == protocolVersion
      && response.worker == identity
      && response.worker_ready
      && response.sandbox_enabled
      && response.sandbox_inherited
      && !response.network_client_enabled
      && !response.execution_enabled
  }

  static func decodeRequest(_ data: Data) -> Request? {
    guard !data.isEmpty, data.count <= maximumRequestBytes else { return nil }
    guard
      let object = try? JSONSerialization.jsonObject(with: data),
      let dictionary = object as? [String: Any],
      Set(dictionary.keys) == Set([
        "schema_version", "request_id", "command", "stage_id",
        "bundle_fingerprint", "timeout_seconds", "wheels",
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

    if request.command == .installWheels {
      guard !request.wheels.isEmpty else { return nil }
    } else if !request.wheels.isEmpty {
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

  private static func isSafeErrorCode(_ value: String) -> Bool {
    !value.isEmpty && value.utf8.count <= 64 && value.utf8.allSatisfy { byte in
      (48...57).contains(byte) || (97...122).contains(byte) || byte == 95
    }
  }
}
