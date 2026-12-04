import Foundation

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

struct OfflineRuntimeServiceCapabilities: Equatable {
  let schemaVersion: Int
  let stagingAvailable: Bool
  let workerReady: Bool
  let executionEnabled: Bool
  let status: String
  let diagnostics: OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics? = nil
}

enum OfflineRuntimeXPCClientError: Error {
  case connectionInterrupted
  case connectionInvalidated
  case connectionTimedOut
  case invalidResponse
  case unsupportedSchema
  case signingIdentityUnavailable
  case remoteObjectFailure
}

final class OfflineRuntimeXPCClient {
  static let serviceName = "dev.miladshz.myagent.OfflineRuntimeService"

  func getCapabilities() async throws -> OfflineRuntimeServiceCapabilities {
    let connection = NSXPCConnection(serviceName: Self.serviceName)
    connection.remoteObjectInterface = NSXPCInterface(
      with: OfflineRuntimeXPCProtocol.self
    )
    guard
      let teamIdentifier = Self.expectedTeamIdentifier(),
      let requirement = Self.codeSigningRequirement(teamIdentifier: teamIdentifier)
    else {
      throw OfflineRuntimeXPCClientError.signingIdentityUnavailable
    }
    connection.setCodeSigningRequirement(requirement)

    return try await withCheckedThrowingContinuation { continuation in
      let completionLock = NSLock()
      var completed = false
      var timeoutWorkItem: DispatchWorkItem?

      func finish(_ result: Result<OfflineRuntimeServiceCapabilities, Error>) {
        let shouldComplete = completionLock.withLock {
          guard !completed else { return false }
          completed = true
          return true
        }
        guard shouldComplete else { return }
        timeoutWorkItem?.cancel()
        connection.invalidationHandler = nil
        connection.interruptionHandler = nil
        connection.invalidate()
        continuation.resume(with: result)
      }

      timeoutWorkItem = DispatchWorkItem {
        finish(.failure(OfflineRuntimeXPCClientError.connectionTimedOut))
      }
      if let timeoutWorkItem {
        DispatchQueue.global(qos: .utility).asyncAfter(
          deadline: .now() + 5,
          execute: timeoutWorkItem
        )
      }

      connection.interruptionHandler = {
        finish(.failure(OfflineRuntimeXPCClientError.connectionInterrupted))
      }
      connection.invalidationHandler = {
        finish(.failure(OfflineRuntimeXPCClientError.connectionInvalidated))
      }
      connection.resume()

      guard let proxy = connection.remoteObjectProxyWithErrorHandler({ _ in
        finish(.failure(OfflineRuntimeXPCClientError.remoteObjectFailure))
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

  func prepareStage(requestData: Data) async throws -> Data {
    try await performStageRequest(
      requestData: requestData,
      invoke: { proxy, reply in
        proxy.prepareStage(requestData: requestData, reply: reply)
      },
      validate: { data, request in
        OfflineRuntimeWorkerProtocol.decodePreparedStageResponse(
          data,
          expectedStageID: request.stageID
        )
      }
    )
  }

  func discardStage(requestData: Data) async throws -> Data {
    try await performStageRequest(
      requestData: requestData,
      invoke: { proxy, reply in
        proxy.discardStage(requestData: requestData, reply: reply)
      },
      validate: { data, request in
        OfflineRuntimeWorkerProtocol.decodeDiscardedStageResponse(
          data,
          expectedStageID: request.stageID
        )
      },
      timeoutSeconds: 60
    )
  }

  func writeWheelChunk(
    requestData: Data,
    filename: String,
    offset: UInt64,
    chunk: Data,
    isFinalChunk: Bool
  ) async throws -> Data {
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .installWheels,
          let wheel = request.wheels.first(where: { $0.filename == filename }),
          !chunk.isEmpty,
          chunk.count <= OfflineRuntimeWorkerProtocol.maximumChunkBytes else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    let (nextOffset, overflow) = offset.addingReportingOverflow(UInt64(chunk.count))
    guard !overflow,
          nextOffset <= wheel.sizeBytes,
          isFinalChunk == (nextOffset == wheel.sizeBytes) else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    return try await performStageRequest(
      requestData: requestData,
      invoke: { proxy, reply in
        proxy.writeWheelChunk(
          requestData: requestData,
          filename: filename,
          offset: offset,
          chunk: chunk,
          isFinalChunk: isFinalChunk,
          reply: reply
        )
      },
      validate: { data, request in
        OfflineRuntimeWorkerProtocol.decodeWheelChunkResponse(
          data,
          expectedStageID: request.stageID,
          expectedFilename: filename,
          expectedNextOffset: nextOffset,
          expectedComplete: isFinalChunk
        )
      },
      timeoutSeconds: 30
    )
  }

  func verifyStage(requestData: Data) async throws -> Data {
    try await performStageRequest(
      requestData: requestData,
      invoke: { proxy, reply in
        proxy.verifyStage(requestData: requestData, reply: reply)
      },
      validate: { data, request in
        OfflineRuntimeWorkerProtocol.decodeVerifiedStageResponse(
          data,
          expectedStageID: request.stageID
        )
      },
      timeoutSeconds: 120
    )
  }

  func executeCommand(requestData: Data) async throws -> Data {
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command != .probe else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    return try await performStageRequest(
      requestData: requestData,
      invoke: { proxy, reply in
        proxy.executeCommand(requestData: requestData, reply: reply)
      },
      validate: { data, request in
        OfflineRuntimeWorkerProtocol.decodeExecutionResponse(
          data,
          expectedRequest: request
        ) != nil
      },
      timeoutSeconds: TimeInterval(request.timeoutSeconds + 10),
      allowWorkerCommand: true
    )
  }


  func runtimeOutputManifest(requestData: Data) async throws -> Data {
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .validateEnvironment,
          request.wheels.isEmpty else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    return try await performStageRequest(
      requestData: requestData,
      invoke: { proxy, reply in
        proxy.runtimeOutputManifest(requestData: requestData, reply: reply)
      },
      validate: { data, request in
        OfflineRuntimeWorkerProtocol.decodeRuntimeOutputManifest(
          data,
          expectedRequest: request
        )
      },
      timeoutSeconds: 120,
      allowWorkerCommand: true
    )
  }

  func readRuntimeOutputChunk(
    requestData: Data,
    relativePath: String,
    offset: UInt64,
    length: Int
  ) async throws -> Data {
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .validateEnvironment,
          request.wheels.isEmpty,
          OfflineRuntimeWorkerProtocol.isSafeRuntimeOutputPath(relativePath),
          length > 0,
          length <= OfflineRuntimeWorkerProtocol.maximumChunkBytes else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    return try await performStageRequest(
      requestData: requestData,
      invoke: { proxy, reply in
        proxy.readRuntimeOutputChunk(
          requestData: requestData,
          relativePath: relativePath,
          offset: offset,
          length: length,
          reply: reply
        )
      },
      validate: { data, _ in data.count == length },
      timeoutSeconds: 30,
      allowWorkerCommand: true
    )
  }

  private func performStageRequest(
    requestData: Data,
    invoke: @escaping (
      OfflineRuntimeXPCProtocol,
      @escaping (Data?) -> Void
    ) -> Void,
    validate: @escaping (Data, OfflineRuntimeWorkerProtocol.Request) -> Bool,
    timeoutSeconds: TimeInterval = 5,
    allowWorkerCommand: Bool = false
  ) async throws -> Data {
    guard requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          (request.command == .installWheels
            || (allowWorkerCommand && request.command != .probe)) else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }

    let connection = NSXPCConnection(serviceName: Self.serviceName)
    connection.remoteObjectInterface = NSXPCInterface(
      with: OfflineRuntimeXPCProtocol.self
    )
    guard
      let teamIdentifier = Self.expectedTeamIdentifier(),
      let requirement = Self.codeSigningRequirement(teamIdentifier: teamIdentifier)
    else {
      throw OfflineRuntimeXPCClientError.signingIdentityUnavailable
    }
    connection.setCodeSigningRequirement(requirement)

    return try await withCheckedThrowingContinuation { continuation in
      let completionLock = NSLock()
      var completed = false
      var timeoutWorkItem: DispatchWorkItem?

      func finish(_ result: Result<Data, Error>) {
        let shouldComplete = completionLock.withLock {
          guard !completed else { return false }
          completed = true
          return true
        }
        guard shouldComplete else { return }
        timeoutWorkItem?.cancel()
        connection.invalidationHandler = nil
        connection.interruptionHandler = nil
        connection.invalidate()
        continuation.resume(with: result)
      }

      timeoutWorkItem = DispatchWorkItem {
        finish(.failure(OfflineRuntimeXPCClientError.connectionTimedOut))
      }
      if let timeoutWorkItem {
        DispatchQueue.global(qos: .utility).asyncAfter(
          deadline: .now() + timeoutSeconds,
          execute: timeoutWorkItem
        )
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

      invoke(proxy) { data in
        guard let data, validate(data, request) else {
          finish(.failure(OfflineRuntimeXPCClientError.invalidResponse))
          return
        }
        finish(.success(data))
      }
    }
  }

  private static func expectedTeamIdentifier() -> String? {
    (Bundle.main.object(forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier") as? String)
      ?? ProcessInfo.processInfo.environment["MYAGENT_EXPECTED_TEAM_IDENTIFIER"]
  }

  static func diagnosticErrorCode(for error: Error) -> String {
    guard let clientError = error as? OfflineRuntimeXPCClientError else {
      return "unexpected_error"
    }
    switch clientError {
    case .connectionInterrupted: return "connection_interrupted"
    case .connectionInvalidated: return "connection_invalidated"
    case .connectionTimedOut: return "connection_timed_out"
    case .invalidResponse: return "invalid_response"
    case .unsupportedSchema: return "unsupported_schema"
    case .signingIdentityUnavailable: return "signing_identity_unavailable"
    case .remoteObjectFailure: return "remote_object_failure"
    }
  }

  static func codeSigningRequirement(teamIdentifier: String) -> String? {
    guard teamIdentifier.range(of: "^[A-Z0-9]{10}$", options: .regularExpression) != nil else {
      return nil
    }
    return [
      "anchor apple generic and identifier \"dev.miladshz.myagent.OfflineRuntimeService\" and",
      "certificate leaf[subject.OU] = \"\(teamIdentifier)\"",
    ].joined(separator: " ")
  }

  private struct CapabilityPayload: Decodable {
    let schema_version: Int
    let service: String
    let staging_available: Bool
    let worker_ready: Bool
    let execution_enabled: Bool
    let status: String
    let diagnostics: OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics?
  }

  static func diagnosticJSONData(
    for capabilities: OfflineRuntimeServiceCapabilities
  ) throws -> Data {
    var payload: [String: Any] = [
      "schema_version": capabilities.schemaVersion,
      "staging_available": capabilities.stagingAvailable,
      "worker_ready": capabilities.workerReady,
      "execution_enabled": capabilities.executionEnabled,
      "status": capabilities.status,
    ]
    if let diagnostics = capabilities.diagnostics {
      let diagnosticsData = try JSONEncoder().encode(diagnostics)
      payload["diagnostics"] = try JSONSerialization.jsonObject(with: diagnosticsData)
    }
    let data = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    guard data.count <= 4 * 1024 else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    return data
  }

  static func decodeCapabilities(_ data: Data) throws -> OfflineRuntimeServiceCapabilities {
    guard data.count <= 4 * 1024 else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    let payload: CapabilityPayload
    do {
      payload = try JSONDecoder().decode(CapabilityPayload.self, from: data)
    } catch {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    let diagnosticsConsistent = payload.diagnostics.map { diagnostics in
      diagnostics.isValid && (
        diagnostics.failure_code == "none"
          ? (payload.worker_ready && diagnostics.worker_response_valid)
          : !payload.worker_ready
      )
    } ?? true
    guard payload.service == "managed-offline-runtime",
          !payload.status.isEmpty,
          payload.status.utf8.count <= 64,
          diagnosticsConsistent
    else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    guard payload.schema_version == 1 else {
      throw OfflineRuntimeXPCClientError.unsupportedSchema
    }
    // A worker cannot be ready or execute without the dedicated staging root.
    guard payload.staging_available || (!payload.worker_ready && !payload.execution_enabled),
          payload.worker_ready || !payload.execution_enabled
    else {
      throw OfflineRuntimeXPCClientError.invalidResponse
    }
    return OfflineRuntimeServiceCapabilities(
      schemaVersion: payload.schema_version,
      stagingAvailable: payload.staging_available,
      workerReady: payload.worker_ready,
      executionEnabled: payload.execution_enabled,
      status: payload.status,
      diagnostics: payload.diagnostics
    )
}
}
