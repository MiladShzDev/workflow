import Darwin
import Foundation

@objc(OfflineRuntimeXPCProtocol)
protocol OfflineRuntimeXPCProtocol {
  func getCapabilities(reply: @escaping (Data?) -> Void)
}

private enum OfflineRuntimeStagingContainer {
  static let appGroupIdentifier = "group.dev.miladshz.myagent.offline-runtime"

  static func isAvailable(fileManager: FileManager = .default) -> Bool {
    guard let container = fileManager.containerURL(
      forSecurityApplicationGroupIdentifier: appGroupIdentifier
    ) else {
      return false
    }

    var metadata = stat()
    let result = container.path.withCString { path in
      Darwin.lstat(path, &metadata)
    }
    guard result == 0 else { return false }
    return (metadata.st_mode & S_IFMT) == S_IFDIR
  }
}

private final class OfflineRuntimeService: NSObject, OfflineRuntimeXPCProtocol {
  func getCapabilities(reply: @escaping (Data?) -> Void) {
    let stagingAvailable = OfflineRuntimeStagingContainer.isAvailable()
    // Capability discovery is deliberately non-executing. The App Group is
    // only a staging boundary; no worker or install operation is exposed yet.
    let payload: [String: Any] = [
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "staging_available": stagingAvailable,
      "worker_ready": false,
      "execution_enabled": false,
      "status": stagingAvailable ? "worker_not_configured" : "app_group_unavailable",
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
