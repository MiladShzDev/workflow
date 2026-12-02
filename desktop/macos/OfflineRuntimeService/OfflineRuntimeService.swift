import Darwin
import Foundation
import Security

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

private enum OfflineRuntimeWorkerCodeVerifier {
  static let executableName = "OfflineRuntimeWorker"
  static let bundleIdentifier = "dev.miladshz.myagent.OfflineRuntimeWorker"

  static func isValid(
    serviceBundleURL: URL,
    expectedTeamIdentifier: String
  ) -> Bool {
    guard expectedTeamIdentifier.range(
      of: "^[A-Z0-9]{10}$",
      options: .regularExpression
    ) != nil else {
      return false
    }

    // The worker path is fixed by the signed XPC bundle layout. No path or
    // executable name is accepted from an XPC caller or a request payload.
    let workerURL = serviceBundleURL
      .appendingPathComponent("Contents", isDirectory: true)
      .appendingPathComponent("Executables", isDirectory: true)
      .appendingPathComponent(executableName, isDirectory: false)

    var metadata = stat()
    let pathResult = workerURL.path.withCString { path in
      Darwin.lstat(path, &metadata)
    }
    guard pathResult == 0,
          (metadata.st_mode & S_IFMT) == S_IFREG,
          (metadata.st_mode & 0o111) != 0
    else {
      return false
    }

    let requirementText = [
      "anchor apple generic and identifier \"\(bundleIdentifier)\" and",
      "certificate leaf[subject.OU] = \"\(expectedTeamIdentifier)\"",
    ].joined(separator: " ")

    var requirement: SecRequirement?
    guard SecRequirementCreateWithString(
      requirementText as CFString,
      SecCSFlags(),
      &requirement
    ) == errSecSuccess,
    let requirement else {
      return false
    }

    var staticCode: SecStaticCode?
    guard SecStaticCodeCreateWithPath(
      workerURL as CFURL,
      SecCSFlags(),
      &staticCode
    ) == errSecSuccess,
    let staticCode else {
      return false
    }

    guard SecStaticCodeCheckValidity(
      staticCode,
      SecCSFlags(rawValue: kSecCSStrictValidate),
      requirement
    ) == errSecSuccess else {
      return false
    }

    var signingInformation: CFDictionary?
    guard SecStaticCodeCopySigningInformation(
      staticCode,
      SecCSFlags(rawValue: kSecCSSigningInformation),
      &signingInformation
    ) == errSecSuccess,
    let information = signingInformation as? [String: Any] else {
      return false
    }

    let entitlements = information["entitlements-dict"] as? [String: Any] ?? [:]
    return OfflineRuntimeWorkerProtocol.validatesSigningMetadata(
      identifier: information["identifier"] as? String,
      teamIdentifier: information["teamid"] as? String,
      entitlements: entitlements,
      expectedTeamIdentifier: expectedTeamIdentifier
    )
  }
}

private final class OfflineRuntimeService: NSObject, OfflineRuntimeXPCProtocol {
  func getCapabilities(reply: @escaping (Data?) -> Void) {
    let stagingAvailable = OfflineRuntimeStagingContainer.isAvailable()
    let teamIdentifier = Bundle.main.object(
      forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
    ) as? String
    let workerSignatureValid: Bool
    if let teamIdentifier {
      workerSignatureValid = OfflineRuntimeWorkerCodeVerifier.isValid(
        serviceBundleURL: Bundle.main.bundleURL,
        expectedTeamIdentifier: teamIdentifier
      )
    } else {
      workerSignatureValid = false
    }

    // A valid nested signature and static entitlement allowlist are necessary
    // but not sufficient for readiness. Runtime inherited-sandbox verification,
    // bounded worker dispatch and stage ownership are still deliberately absent.
    let status: String
    if !stagingAvailable {
      status = "app_group_unavailable"
    } else if !workerSignatureValid {
      status = "worker_signature_invalid"
    } else {
      status = "worker_runtime_probe_required"
    }

    let payload: [String: Any] = [
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "staging_available": stagingAvailable,
      "worker_ready": false,
      "execution_enabled": false,
      "status": status,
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
