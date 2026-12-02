import Darwin
import Foundation
import Security

@objc(OfflineRuntimeXPCProtocol)
protocol OfflineRuntimeXPCProtocol {
  func getCapabilities(reply: @escaping (Data?) -> Void)
  func prepareStage(requestData: Data, reply: @escaping (Data?) -> Void)
  func discardStage(requestData: Data, reply: @escaping (Data?) -> Void)
  func writeWheelChunk(requestData: Data, filename: String, offset: UInt64, chunk: Data, isFinalChunk: Bool, reply: @escaping (Data?) -> Void)
  func verifyStage(requestData: Data, reply: @escaping (Data?) -> Void)
}

private enum OfflineRuntimeStagingContainer {
  static func containerURL(fileManager: FileManager = .default) -> URL? {
    guard let teamIdentifier = Bundle.main.object(
      forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
    ) as? String,
          let expectedAppGroupIdentifier =
            OfflineRuntimeWorkerProtocol.macOSAppGroupIdentifier(forTeamIdentifier: teamIdentifier),
          let configuredAppGroupIdentifier = Bundle.main.object(
            forInfoDictionaryKey: "MyAgentOfflineRuntimeAppGroupIdentifier"
          ) as? String,
          configuredAppGroupIdentifier == expectedAppGroupIdentifier,
          let container = fileManager.containerURL(
            forSecurityApplicationGroupIdentifier: expectedAppGroupIdentifier
          ) else {
      return nil
    }
    var metadata = stat()
    let result = container.path.withCString { path in
      Darwin.lstat(path, &metadata)
    }
    guard result == 0,
          (metadata.st_mode & S_IFMT) == S_IFDIR,
          OfflineRuntimeStageStore.isSafeContainer(container) else {
      return nil
    }
    return container
  }

  static func isAvailable(fileManager: FileManager = .default) -> Bool {
    containerURL(fileManager: fileManager) != nil
  }
}

private enum OfflineRuntimeWorkerCodeVerifier {
  static let executableName = "OfflineRuntimeWorker"
  static let bundleIdentifier = "dev.miladshz.myagent.OfflineRuntimeWorker"

  static func executableURL(serviceBundleURL: URL) -> URL {
    serviceBundleURL
      .appendingPathComponent("Contents", isDirectory: true)
      .appendingPathComponent("Executables", isDirectory: true)
      .appendingPathComponent(executableName, isDirectory: false)
  }

  private static func isRealDirectory(_ url: URL) -> Bool {
    var metadata = stat()
    let result = url.path.withCString { path in
      Darwin.lstat(path, &metadata)
    }
    return result == 0 && (metadata.st_mode & S_IFMT) == S_IFDIR
  }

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
    let contentsURL = serviceBundleURL.appendingPathComponent(
      "Contents",
      isDirectory: true
    )
    let executablesURL = contentsURL.appendingPathComponent(
      "Executables",
      isDirectory: true
    )
    guard isRealDirectory(contentsURL), isRealDirectory(executablesURL) else {
      return false
    }

    let workerURL = executableURL(serviceBundleURL: serviceBundleURL)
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

private enum OfflineRuntimeWorkerRuntimeProbe {
  static func run(serviceBundleURL: URL) -> Bool {
    let process = Process()
    process.executableURL = OfflineRuntimeWorkerCodeVerifier.executableURL(
      serviceBundleURL: serviceBundleURL
    )
    process.arguments = ["--protocol-version"]
    process.environment = ["PATH": "/usr/bin:/bin", "LANG": "C"]
    process.currentDirectoryURL = serviceBundleURL

    let output = Pipe()
    process.standardOutput = output
    process.standardError = FileHandle.nullDevice
    process.standardInput = FileHandle.nullDevice

    let termination = DispatchSemaphore(value: 0)
    process.terminationHandler = { _ in termination.signal() }
    do {
      try process.run()
    } catch {
      return false
    }

    guard termination.wait(timeout: .now() + 2) == .success else {
      process.terminate()
      if termination.wait(timeout: .now() + 1) == .timedOut {
        _ = Darwin.kill(process.processIdentifier, SIGKILL)
        _ = termination.wait(timeout: .now() + 1)
      }
      return false
    }
    guard process.terminationReason == .exit, process.terminationStatus == 0 else {
      return false
    }

    do {
      guard let response = try output.fileHandleForReading.read(upToCount: 513),
            !response.isEmpty,
            response.count <= 512 else {
        return false
      }
      return OfflineRuntimeWorkerProtocol.decodeProbeResponse(response)
    } catch {
      return false
    }
  }
}

private final class OfflineRuntimeService: NSObject, OfflineRuntimeXPCProtocol {
  private func workerIsReady(stagingContainer: URL?) -> Bool {
    guard stagingContainer != nil,
          let teamIdentifier = Bundle.main.object(
            forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
          ) as? String,
          OfflineRuntimeWorkerCodeVerifier.isValid(
            serviceBundleURL: Bundle.main.bundleURL,
            expectedTeamIdentifier: teamIdentifier
          ) else {
      return false
    }
    return OfflineRuntimeWorkerRuntimeProbe.run(serviceBundleURL: Bundle.main.bundleURL)
  }

  func getCapabilities(reply: @escaping (Data?) -> Void) {
    let stagingContainer = OfflineRuntimeStagingContainer.containerURL()
    let stagingAvailable = stagingContainer != nil
    let teamIdentifier = Bundle.main.object(
      forInfoDictionaryKey: "MyAgentExpectedTeamIdentifier"
    ) as? String
    let workerSignatureValid = teamIdentifier.map {
      OfflineRuntimeWorkerCodeVerifier.isValid(
        serviceBundleURL: Bundle.main.bundleURL,
        expectedTeamIdentifier: $0
      )
    } ?? false
    let workerRuntimeProbePassed = stagingAvailable && workerSignatureValid
      && OfflineRuntimeWorkerRuntimeProbe.run(serviceBundleURL: Bundle.main.bundleURL)

    let status: String
    if !stagingAvailable {
      status = "app_group_unavailable"
    } else if !workerSignatureValid {
      status = "worker_signature_invalid"
    } else if !workerRuntimeProbePassed {
      status = "worker_runtime_probe_failed"
    } else {
      status = "worker_verified_execution_disabled"
    }

    let payload: [String: Any] = [
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "staging_available": stagingAvailable,
      "worker_ready": workerRuntimeProbePassed,
      "execution_enabled": false,
      "status": status,
    ]
    reply(try? JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys]))
  }

  func prepareStage(requestData: Data, reply: @escaping (Data?) -> Void) {
    guard requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .installWheels,
          let stagingContainer = OfflineRuntimeStagingContainer.containerURL(),
          workerIsReady(stagingContainer: stagingContainer) else {
      reply(nil)
      return
    }
    do {
      let response = try OfflineRuntimeStageStore(
        containerURL: stagingContainer
      ).prepare(requestData: requestData)
      reply(response)
    } catch {
      reply(nil)
    }
  }


  func discardStage(requestData: Data, reply: @escaping (Data?) -> Void) {
    guard requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          let stagingContainer = OfflineRuntimeStagingContainer.containerURL() else {
      reply(nil)
      return
    }
    do {
      let response = try OfflineRuntimeStageStore(
        containerURL: stagingContainer
      ).discard(requestData: requestData)
      reply(response)
    } catch {
      reply(nil)
    }
  }


  func writeWheelChunk(
    requestData: Data,
    filename: String,
    offset: UInt64,
    chunk: Data,
    isFinalChunk: Bool,
    reply: @escaping (Data?) -> Void
  ) {
    guard requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          chunk.count <= OfflineRuntimeWorkerProtocol.maximumChunkBytes,
          let stagingContainer = OfflineRuntimeStagingContainer.containerURL() else {
      reply(nil)
      return
    }
    do {
      let response = try OfflineRuntimeStageStore(
        containerURL: stagingContainer
      ).writeWheelChunk(
        requestData: requestData,
        filename: filename,
        offset: offset,
        chunk: chunk,
        isFinalChunk: isFinalChunk
      )
      reply(response)
    } catch {
      reply(nil)
    }
  }

  func verifyStage(requestData: Data, reply: @escaping (Data?) -> Void) {
    guard requestData.count <= OfflineRuntimeWorkerProtocol.maximumRequestBytes,
          let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .installWheels,
          let stagingContainer = OfflineRuntimeStagingContainer.containerURL() else {
      reply(nil)
      return
    }
    let store = OfflineRuntimeStageStore(containerURL: stagingContainer)
    guard let response = store.verifyComplete(requestData: requestData),
          workerIsReady(stagingContainer: stagingContainer) else {
      reply(nil)
      return
    }
    reply(response)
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

    let runnerRequirement = [
      "anchor apple generic and identifier \"dev.miladshz.myagent\" and",
      "certificate leaf[subject.OU] = \"\(teamIdentifier)\"",
    ].joined(separator: " ")
    let helperRequirement = [
      "anchor apple generic and identifier \"dev.miladshz.myagent.OfflineRuntimeClient\" and",
      "certificate leaf[subject.OU] = \"\(teamIdentifier)\"",
    ].joined(separator: " ")
    let requirement = "(\(runnerRequirement)) or (\(helperRequirement))"
    let listener = NSXPCListener.service()
    listener.setConnectionCodeSigningRequirement(requirement)
    listener.delegate = delegate
    listener.resume()
    RunLoop.current.run()
  }
}
