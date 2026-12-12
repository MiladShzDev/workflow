import Darwin
import Foundation
import Security

private final class ComfyUIHostService: NSObject, ComfyUIHostXPCProtocol {
  func getCapabilities(reply: @escaping (Data?) -> Void) {
    reply(ComfyUIHostProtocolCodec.encode(ComfyUIHostCapabilities.failClosed))
  }

#if COMFYUI_ISOLATION_PROBE
  func runIsolationProbeEvidence(reply: @escaping (Data?) -> Void) {
    guard let evidence = Self.collectIsolationProbeEvidence() else {
      reply(nil)
      return
    }
    reply(ComfyUIHostProtocolCodec.encodeIsolationEvidence(evidence))
  }

  private static func collectIsolationProbeEvidence() -> ComfyUIIsolationProbeEvidence? {
    var code: SecCode?
    guard SecCodeCopySelf(SecCSFlags(), &code) == errSecSuccess,
          let code else {
      return nil
    }

    var staticCode: SecStaticCode?
    guard SecCodeCopyStaticCode(
      code,
      SecCSFlags(),
      &staticCode
    ) == errSecSuccess,
    let staticCode else {
      return nil
    }

    var signingInformation: CFDictionary?
    guard SecCodeCopySigningInformation(
      staticCode,
      SecCSFlags(rawValue: kSecCSSigningInformation),
      &signingInformation
    ) == errSecSuccess,
    let signingValues = signingInformation as? [String: Any],
    let identifier = signingValues["identifier"] as? String,
    let teamIdentifier = signingValues["teamid"] as? String else {
      return nil
    }

    var descriptors: [Int32] = [-1, -1]
    let socketPairResult = descriptors.withUnsafeMutableBufferPointer { buffer in
      socketpair(AF_UNIX, SOCK_STREAM, 0, buffer.baseAddress!)
    }
    var roundTripSucceeded = false
    if socketPairResult == 0 {
      defer {
        _ = close(descriptors[0])
        _ = close(descriptors[1])
      }
      var sent: UInt8 = 0x5a
      let writeCount = withUnsafePointer(to: &sent) {
        write(descriptors[0], $0, MemoryLayout<UInt8>.size)
      }
      var received: UInt8 = 0
      let readCount: Int
      if writeCount == 1 {
        readCount = withUnsafeMutablePointer(to: &received) {
          read(descriptors[1], $0, MemoryLayout<UInt8>.size)
        }
      } else {
        readCount = -1
      }
      roundTripSucceeded = writeCount == 1 && readCount == 1 && received == sent
    }

    return ComfyUIIsolationProbeEvidence(
      schemaVersion: 1,
      processIdentifier: getpid(),
      bundleIdentifier: identifier,
      teamIdentifier: teamIdentifier,
      unixSocketRoundTripSucceeded: roundTripSucceeded
    )
  }
#endif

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
