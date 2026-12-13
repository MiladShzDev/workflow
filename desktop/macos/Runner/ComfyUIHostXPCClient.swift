import Foundation

enum ComfyUIHostXPCClientError: Error {
  case signingIdentityUnavailable
  case connectionInterrupted
  case connectionInvalidated
  case connectionTimedOut
  case remoteObjectFailure
  case invalidResponse
  case unsupportedSchema
}

final class ComfyUIHostXPCClient {
  static let serviceName = "dev.miladshz.myagent.ComfyUIHostService"

#if COMFYUI_ISOLATION_PROBE
  func runIsolationProbeEvidence() async throws -> (
    evidence: ComfyUIIsolationProbeEvidence,
    peerProcessIdentifier: Int32
  ) {
    let response = try await perform(timeoutSeconds: 5) { proxy, reply in
      proxy.runIsolationProbeEvidence(reply: reply)
    }
    let data = response.data
    guard data.count <= ComfyUIHostProtocolCodec.maximumIsolationEvidenceBytes,
          response.peerProcessIdentifier > 0,
          let evidence = try? JSONDecoder().decode(
            ComfyUIIsolationProbeEvidence.self,
            from: data
          ),
          evidence.schemaVersion == 2 else {
      throw ComfyUIHostXPCClientError.invalidResponse
    }
    return (evidence, response.peerProcessIdentifier)
  }
#endif

  func getCapabilities() async throws -> ComfyUIHostCapabilities {
    let response = try await perform(timeoutSeconds: 5) { proxy, reply in
      proxy.getCapabilities(reply: reply)
    }
    let data = response.data
    guard let capabilities = try? JSONDecoder().decode(
      ComfyUIHostCapabilities.self,
      from: data
    ), capabilities.isValid else {
      throw ComfyUIHostXPCClientError.invalidResponse
    }
    guard capabilities.schemaVersion == 1 else {
      throw ComfyUIHostXPCClientError.unsupportedSchema
    }
    return capabilities
  }

  func requestLaunch(_ request: ComfyUIHostLaunchRequest) async throws
    -> ComfyUIHostOperationResponse {
    guard request.isValid,
          let data = try? JSONEncoder().encode(request),
          data.count <= ComfyUIHostProtocolCodec.maximumRequestBytes else {
      throw ComfyUIHostXPCClientError.invalidResponse
    }
    let response = try await perform(timeoutSeconds: 5) { proxy, reply in
      proxy.requestLaunch(requestData: data, reply: reply)
    }
    return try decodeOperationResponse(response.data, expectedRequestID: request.requestID)
  }

  func cancelLaunch(requestID: String) async throws -> ComfyUIHostOperationResponse {
    try await performRequestIDOperation(requestID: requestID) { proxy, reply in
      proxy.cancelLaunch(requestID: requestID, reply: reply)
    }
  }

  func stopProcess(requestID: String) async throws -> ComfyUIHostOperationResponse {
    try await performRequestIDOperation(requestID: requestID) { proxy, reply in
      proxy.stopProcess(requestID: requestID, reply: reply)
    }
  }

  private func performRequestIDOperation(
    requestID: String,
    invoke: @escaping (ComfyUIHostXPCProtocol, @escaping (Data?) -> Void) -> Void
  ) async throws -> ComfyUIHostOperationResponse {
    guard ComfyUIHostProtocolCodec.isValidRequestID(requestID) else {
      throw ComfyUIHostXPCClientError.invalidResponse
    }
    let response = try await perform(timeoutSeconds: 5, invoke: invoke)
    return try decodeOperationResponse(response.data, expectedRequestID: requestID)
  }

  private func decodeOperationResponse(
    _ data: Data,
    expectedRequestID: String
  ) throws -> ComfyUIHostOperationResponse {
    guard data.count <= ComfyUIHostProtocolCodec.maximumResponseBytes,
          let response = try? JSONDecoder().decode(
            ComfyUIHostOperationResponse.self,
            from: data
          ),
          response.schemaVersion == 1,
          response.requestID == expectedRequestID,
          !response.accepted,
          response.errorCode == "COMFYUI_HOST_ISOLATION_NOT_QUALIFIED",
          response.status == "isolation_unqualified" else {
      throw ComfyUIHostXPCClientError.invalidResponse
    }
    return response
  }

  private func perform(
    timeoutSeconds: TimeInterval,
    invoke: @escaping (
      ComfyUIHostXPCProtocol,
      @escaping (Data?) -> Void
    ) -> Void
  ) async throws -> (data: Data, peerProcessIdentifier: Int32) {
    let connection = NSXPCConnection(serviceName: Self.serviceName)
    connection.remoteObjectInterface = NSXPCInterface(
      with: ComfyUIHostXPCProtocol.self
    )
    guard let teamIdentifier = Self.expectedTeamIdentifier(),
          let requirement = Self.codeSigningRequirement(teamIdentifier: teamIdentifier) else {
      throw ComfyUIHostXPCClientError.signingIdentityUnavailable
    }
    connection.setCodeSigningRequirement(requirement)

    return try await withCheckedThrowingContinuation { continuation in
      let lock = NSLock()
      var completed = false
      var timeoutWorkItem: DispatchWorkItem?

      func finish(_ result: Result<(data: Data, peerProcessIdentifier: Int32), Error>) {
        let shouldComplete = lock.withLock {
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
        finish(.failure(ComfyUIHostXPCClientError.connectionTimedOut))
      }
      if let timeoutWorkItem {
        DispatchQueue.global(qos: .utility).asyncAfter(
          deadline: .now() + timeoutSeconds,
          execute: timeoutWorkItem
        )
      }

      connection.interruptionHandler = {
        finish(.failure(ComfyUIHostXPCClientError.connectionInterrupted))
      }
      connection.invalidationHandler = {
        finish(.failure(ComfyUIHostXPCClientError.connectionInvalidated))
      }
      connection.resume()

      guard let proxy = connection.remoteObjectProxyWithErrorHandler({ _ in
        finish(.failure(ComfyUIHostXPCClientError.remoteObjectFailure))
      }) as? ComfyUIHostXPCProtocol else {
        finish(.failure(ComfyUIHostXPCClientError.invalidResponse))
        return
      }
      invoke(proxy) { data in
        guard let data else {
          finish(.failure(ComfyUIHostXPCClientError.invalidResponse))
          return
        }
        finish(.success((data, connection.processIdentifier)))
      }
    }
  }

  private static func expectedTeamIdentifier() -> String? {
    (Bundle.main.object(forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier") as? String)
      ?? ProcessInfo.processInfo.environment["MYAGENT_EXPECTED_TEAM_IDENTIFIER"]
  }

  private static func codeSigningRequirement(teamIdentifier: String) -> String? {
    guard teamIdentifier.range(
      of: "^[A-Z0-9]{10}$",
      options: .regularExpression
    ) != nil else {
      return nil
    }
    return [
      "anchor apple generic and identifier \"dev.miladshz.myagent.ComfyUIHostService\" and",
      "certificate leaf[subject.OU] = \"\(teamIdentifier)\"",
    ].joined(separator: " ")
  }
}
