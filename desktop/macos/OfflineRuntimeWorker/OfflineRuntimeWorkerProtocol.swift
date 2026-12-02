import Foundation

enum OfflineRuntimeWorkerProtocol {
  static let protocolVersion = 1
  static let identity = "managed-offline-runtime-worker"
  static let maximumResponseBytes = 512

  static func response(arguments: [String]) -> Data? {
    guard arguments.count == 2, arguments[1] == "--protocol-version" else {
      return nil
    }

    let payload: [String: Any] = [
      "schema_version": 1,
      "worker": identity,
      "protocol_version": protocolVersion,
      "execution_enabled": false,
    ]
    guard
      let data = try? JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys]),
      !data.isEmpty,
      data.count <= maximumResponseBytes
    else {
      return nil
    }
    return data
  }
}
