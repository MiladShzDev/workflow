import Foundation
import Security

private final class ComfyUIHostService: NSObject, ComfyUIHostXPCProtocol {
  func getCapabilities(reply: @escaping (Data?) -> Void) {
    reply(ComfyUIHostProtocolCodec.encode(ComfyUIHostCapabilities.failClosed))
  }

  func requestLaunch(requestData: Data, reply: @escaping (Data?) -> Void) {
    guard let request = ComfyUIHostProtocolCodec.decodeLaunchRequest(requestData) else {
      reply(nil)
      return
    }
    // Launch remains disabled until signed Release and adversarial isolation
    // acceptance proves every required host capability.
    reply(ComfyUIHostProtocolCodec.unavailableResponse(requestID: request.requestID))
  }

  func cancelLaunch(requestID: String, reply: @escaping (Data?) -> Void) {
    guard ComfyUIHostProtocolCodec.isValidRequestID(requestID) else {
      reply(nil)
      return
    }
    reply(ComfyUIHostProtocolCodec.unavailableResponse(requestID: requestID))
  }

  func stopProcess(requestID: String, reply: @escaping (Data?) -> Void) {
    guard ComfyUIHostProtocolCodec.isValidRequestID(requestID) else {
      reply(nil)
      return
    }
    reply(ComfyUIHostProtocolCodec.unavailableResponse(requestID: requestID))
  }
}

private final class ComfyUIHostServiceListener: NSObject, NSXPCListenerDelegate {
  private let peerCodeSigningRequirement: String

  init(peerCodeSigningRequirement: String) {
    self.peerCodeSigningRequirement = peerCodeSigningRequirement
  }

  func listener(
    _ listener: NSXPCListener,
    shouldAcceptNewConnection connection: NSXPCConnection
  ) -> Bool {
    connection.setCodeSigningRequirement(peerCodeSigningRequirement)
    connection.exportedInterface = NSXPCInterface(with: ComfyUIHostXPCProtocol.self)
    connection.exportedObject = ComfyUIHostService()
    connection.invalidationHandler = {}
    connection.resume()
    return true
  }
}

@main
enum ComfyUIHostServiceMain {
  static func main() {
    guard
      let teamIdentifier = Bundle.main.object(
        forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
      ) as? String,
      teamIdentifier.range(
        of: "^[A-Z0-9]{10}$",
        options: .regularExpression
      ) != nil
    else {
      return
    }

    let requirement = [
      "anchor apple generic and identifier \"dev.miladshz.myagent\" and",
      "certificate leaf[subject.OU] = \"\(teamIdentifier)\"",
    ].joined(separator: " ")

    var parsedRequirement: SecRequirement?
    guard SecRequirementCreateWithString(
      requirement as CFString,
      SecCSFlags(),
      &parsedRequirement
    ) == errSecSuccess, parsedRequirement != nil else {
      return
    }

    let delegate = ComfyUIHostServiceListener(
      peerCodeSigningRequirement: requirement
    )
    let listener = NSXPCListener.service()
    listener.delegate = delegate
    listener.resume()
    RunLoop.current.run()
  }
}
