import Foundation

@objc(OfflineRuntimeXPCProtocol)
protocol OfflineRuntimeXPCProtocol {
  func getCapabilities(reply: @escaping (Data?) -> Void)
}

private final class OfflineRuntimeService: NSObject, OfflineRuntimeXPCProtocol {
  func getCapabilities(reply: @escaping (Data?) -> Void) {
    // The service is intentionally non-executing until the separately signed
    // inherited worker and App Group stage-transfer contract are installed.
    let payload: [String: Any] = [
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "worker_ready": false,
      "execution_enabled": false,
      "status": "worker_not_configured",
    ]
    reply(try? JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys]))
  }
}


private final class OfflineRuntimeServiceListener: NSObject, NSXPCListenerDelegate {
  func listener(
    _ listener: NSXPCListener,
    shouldAcceptNewConnection connection: NSXPCConnection
  ) -> Bool {
    connection.exportedInterface = NSXPCInterface(with: OfflineRuntimeXPCProtocol.self)
    connection.exportedObject = OfflineRuntimeService()
    connection.invalidationHandler = {}
    connection.resume()
    return true
  }
}

@main
enum OfflineRuntimeServiceMain {
  static func main() {
    let delegate = OfflineRuntimeServiceListener()
    guard
      let teamIdentifier = Bundle.main.object(
        forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
      ) as? String,
      teamIdentifier.range(of: "^[A-Z0-9]{10}$", options: .regularExpression) != nil
    else {
      // Ad-hoc and unsigned builds do not get an XPC execution boundary.
      return
    }

    let requirement = [
      "anchor apple generic and identifier \"dev.miladshz.myagent\" and",
      "certificate leaf[subject.OU] = \"\(teamIdentifier)\"",
    ].joined(separator: " ")
    let listener = NSXPCListener.service()
    listener.setConnectionCodeSigningRequirement(requirement)
    listener.delegate = delegate
    listener.resume()
    RunLoop.current.run()
  }
}
