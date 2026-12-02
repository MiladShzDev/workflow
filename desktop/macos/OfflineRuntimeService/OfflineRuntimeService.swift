import Foundation
import Security
import ServiceManagement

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

private enum OfflineRuntimeClientIdentity {
  static let bundleIdentifier = "dev.miladshz.myagent"

  static func isTrusted(_ connection: NSXPCConnection) -> Bool {
    var auditToken = connection.auditToken
    let auditData = withUnsafeBytes(of: &auditToken) { Data($0) }
    let attributes = [kSecGuestAttributeAudit as String: auditData] as CFDictionary

    var guestCode: SecCode?
    guard SecCodeCopyGuestWithAttributes(nil, attributes, [], &guestCode) == errSecSuccess,
          let guestCode,
          SecCodeCheckValidity(guestCode, [], nil) == errSecSuccess
    else {
      return false
    }

    var ownCode: SecCode?
    guard SecCodeCopySelf([], &ownCode) == errSecSuccess,
          let ownCode,
          let ownInfo = signingInformation(for: ownCode),
          let guestInfo = signingInformation(for: guestCode),
          let ownTeam = ownInfo[kSecCodeInfoTeamIdentifier as String] as? String,
          !ownTeam.isEmpty,
          guestInfo[kSecCodeInfoTeamIdentifier as String] as? String == ownTeam,
          guestInfo[kSecCodeInfoIdentifier as String] as? String == bundleIdentifier
    else {
      // Ad-hoc signatures have no Team ID and are deliberately rejected.
      return false
    }
    return true
  }

  private static func signingInformation(for code: SecCode) -> [String: Any]? {
    var information: CFDictionary?
    guard SecCodeCopySigningInformation(
      code,
      SecCSFlags(rawValue: kSecCSSigningInformation),
      &information
    ) == errSecSuccess,
    let information
    else {
      return nil
    }
    return information as? [String: Any]
  }
}

private final class OfflineRuntimeServiceListener: NSObject, NSXPCListenerDelegate {
  func listener(
    _ listener: NSXPCListener,
    shouldAcceptNewConnection connection: NSXPCConnection
  ) -> Bool {
    guard OfflineRuntimeClientIdentity.isTrusted(connection) else {
      connection.invalidate()
      return false
    }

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
    let listener = NSXPCListener.service()
    listener.delegate = delegate
    listener.resume()
    RunLoop.current.run()
  }
}
