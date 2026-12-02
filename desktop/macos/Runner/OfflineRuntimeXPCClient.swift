import Foundation

@objc(OfflineRuntimeXPCProtocol)
protocol OfflineRuntimeXPCProtocol {
  func getCapabilities(reply: @escaping (Data?) -> Void)
}

struct OfflineRuntimeServiceCapabilities: Equatable {
  let schemaVersion: Int
  let workerReady: Bool
  let executionEnabled: Bool
  let status: String
}

enum OfflineRuntimeXPCClientError: Error {
  case connectionInterrupted
  case connectionInvalidated
  case invalidResponse
  case unsupportedSchema
}

final class OfflineRuntimeXPCClient {
  static let serviceName = "dev.miladshz.myagent.OfflineRuntimeService"

  func getCapabilities() async throws -> OfflineRuntimeServiceCapabilities {
    let connection = NSXPCConnection(serviceName: Self.serviceName)
    connection.remoteObjectInterface = NSXPCInterface(
      with: OfflineRuntimeXPCProtocol.self
    )

    return try await withCheckedThrowingContinuation { continuation in
      let completionLock = NSLock()
      var completed = false

      func finish(_ result: Result<OfflineRuntimeServiceCapabilities, Error>) {
        completionLock.lock()
        defer { completionLock.unlock() }
        guard !completed else { return }
        completed = true
        connection.invalidationHandler = nil
        connection.interruptionHandler = nil
        connection.invalidate()
        continuation.resume(with: result)
      }

      connection.interruptionHandler = {
        finish(.failure(OfflineRuntimeXPCClientError.connectionInterrupted))
      }
      connection.invalidationHandler = {
        finish(.failure(OfflineRuntimeXPCClientError.connectionInvalidated))
      }
      connection.resume()

      guard let proxy = connection.remoteObjectProxyWithErrorHandler({ _ in
        finish(.failure(OfflineRuntimeXPCClientError.connectionInvalidated))
      }) as? OfflineRuntimeXPCProtocol else {
        finish(.failure(OfflineRuntimeXPCClientError.invalidResponse))
        return
      }

      proxy.getCapabilities { data in
        guard let data else {
          finish(.failure(OfflineRuntimeXPCClientError.invalidResponse))
          return
        }
        do {
          finish(.success(try Self.decodeCapabilities(data)))
        } catch {
          finish(.failure(error))
        }
      }
    }
  }

  static func decodeCapabilities(_ data: Data) throws -> OfflineRuntimeServiceCapabilities {
    guard data.count <= 4 * 1024 else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    guard let object = try JSONSerialization.jsonObject(with: data) as? [String: Any],
          object["service"] as? String == "managed-offline-runtime",
          let schemaVersion = object["schema_version"] as? Int,
          let workerReady = object["worker_ready"] as? Bool,
          let executionEnabled = object["execution_enabled"] as? Bool,
          let status = object["status"] as? String,
          !status.isEmpty,
          status.utf8.count <= 64
    else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    guard schemaVersion == 1 else {
      throw OfflineRuntimeXPCClientError.unsupportedSchema
    }
    // Execution cannot be advertised without a separately provisioned worker.
    guard workerReady || !executionEnabled else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    return OfflineRuntimeServiceCapabilities(
      schemaVersion: schemaVersion,
      workerReady: workerReady,
      executionEnabled: executionEnabled,
      status: status
    )
  }
}
