import Cocoa
import FlutterMacOS
import Security
import XCTest
@testable import desktop

class RunnerTests: XCTestCase {
  private func temporaryDirectory() throws -> URL {
    let directory = FileManager.default.temporaryDirectory
      .appendingPathComponent("RuntimeAcquisitionConfigResourceTests-\(UUID().uuidString)", isDirectory: true)
    try FileManager.default.createDirectory(at: directory, withIntermediateDirectories: true)
    return directory
  }

  @MainActor
  func testCancelledVisualCaptureRemainsReservedUntilTaskFinishes() async {
    let registry = OperationVisualCaptureTaskRegistry()
    let operationID = String(repeating: "a", count: 32)
    let originalTask = Task<Void, Never> {
      defer { registry.finish(operationID) }
      try? await Task.sleep(nanoseconds: 60_000_000_000)
    }

    registry.register(originalTask, for: operationID)
    XCTAssertTrue(registry.contains(operationID))
    XCTAssertTrue(registry.cancel(operationID))
    XCTAssertTrue(registry.contains(operationID))

    await originalTask.value
    XCTAssertFalse(registry.contains(operationID))

    let replacementTask = Task<Void, Never> {
      defer { registry.finish(operationID) }
    }
    registry.register(replacementTask, for: operationID)
    XCTAssertTrue(registry.contains(operationID))
    await replacementTask.value
    XCTAssertFalse(registry.contains(operationID))
  }

  func testMissingResourceFailsClosed() {
    XCTAssertNil(RuntimeAcquisitionConfigResource.read(from: nil))
  }

  func testValidBoundedUtf8JsonIsRead() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let file = directory.appendingPathComponent("runtime-acquisition-config.json")
    let expected = "{\"schema_version\":1}"
    try Data(expected.utf8).write(to: file)

    XCTAssertEqual(RuntimeAcquisitionConfigResource.read(from: file), expected)
  }

  func testSymlinkFailsClosed() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let target = directory.appendingPathComponent("target.json")
    let link = directory.appendingPathComponent("runtime-acquisition-config.json")
    try Data("{\"schema_version\":1}".utf8).write(to: target)
    try FileManager.default.createSymbolicLink(at: link, withDestinationURL: target)

    XCTAssertNil(RuntimeAcquisitionConfigResource.read(from: link))
  }

  func testDirectoryFailsClosed() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let child = directory.appendingPathComponent("runtime-acquisition-config.json", isDirectory: true)
    try FileManager.default.createDirectory(at: child, withIntermediateDirectories: false)

    XCTAssertNil(RuntimeAcquisitionConfigResource.read(from: child))
  }

  func testOversizedResourceFailsClosed() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let file = directory.appendingPathComponent("runtime-acquisition-config.json")
    try Data(repeating: 0x20, count: RuntimeAcquisitionConfigResource.maximumSizeBytes + 1).write(to: file)

    XCTAssertNil(RuntimeAcquisitionConfigResource.read(from: file))
  }

  func testInvalidUtf8FailsClosed() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let file = directory.appendingPathComponent("runtime-acquisition-config.json")
    try Data([0xFF, 0xFE]).write(to: file)

    XCTAssertNil(RuntimeAcquisitionConfigResource.read(from: file))
  }

  func testMalformedOrEmptyJsonFailsClosed() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let file = directory.appendingPathComponent("runtime-acquisition-config.json")
    try Data("not-json".utf8).write(to: file)
    XCTAssertNil(RuntimeAcquisitionConfigResource.read(from: file))

    try Data("{}".utf8).write(to: file)
    XCTAssertNil(RuntimeAcquisitionConfigResource.read(from: file))
  }

  func testNonObjectJsonRootsFailClosed() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let file = directory.appendingPathComponent("runtime-acquisition-config.json")

    for payload in ["[]", "null", "true", "42", "\"config\""] {
      try Data(payload.utf8).write(to: file)
      XCTAssertNil(
        RuntimeAcquisitionConfigResource.read(from: file),
        "Expected non-object JSON root to fail closed for payload: \(payload)"
      )
    }
  }

  func testResourceAtMaximumAllowedSizeIsRead() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let file = directory.appendingPathComponent("runtime-acquisition-config.json")
    let prefix = "{\"schema_version\":1}"
    let paddingCount = RuntimeAcquisitionConfigResource.maximumSizeBytes - prefix.utf8.count
    XCTAssertGreaterThanOrEqual(paddingCount, 0)
    let expected = prefix + String(repeating: " ", count: paddingCount)
    try Data(expected.utf8).write(to: file)

    XCTAssertEqual(expected.utf8.count, RuntimeAcquisitionConfigResource.maximumSizeBytes)
    XCTAssertEqual(RuntimeAcquisitionConfigResource.read(from: file), expected)
  }

  func testDebugConfigReadsExternalDevelopmentTrustDomain() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let bundle = directory.appendingPathComponent("MyAgent.app", isDirectory: true)
    try FileManager.default.createDirectory(at: bundle, withIntermediateDirectories: true)
    let config = directory.appendingPathComponent("debug-runtime-acquisition-config.json")
    let payload = """
    {
      "schema_version": 1,
      "manifest_endpoint": "https://runtime.example.test/manifest",
      "allowed_hosts": ["runtime.example.test"],
      "trust_store": {
        "schema_version": 1,
        "trust_domain": "myagent-debug-local",
        "keys": [{
          "key_id": "debug",
          "algorithm": "Ed25519",
          "public_key": "AAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAAA"
        }],
        "revoked_key_ids": []
      }
    }
    """
    try Data(payload.utf8).write(to: config)

    XCTAssertEqual(
      RuntimeAcquisitionConfigResource.readDebug(from: config, outsideBundle: bundle),
      payload
    )
  }

  func testDebugConfigRejectsProductionTrustDomain() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let bundle = directory.appendingPathComponent("MyAgent.app", isDirectory: true)
    try FileManager.default.createDirectory(at: bundle, withIntermediateDirectories: true)
    let config = directory.appendingPathComponent("debug-runtime-acquisition-config.json")
    let payload = """
    {
      "trust_store": {
        "trust_domain": "myagent-production"
      }
    }
    """
    try Data(payload.utf8).write(to: config)

    XCTAssertNil(RuntimeAcquisitionConfigResource.readDebug(from: config, outsideBundle: bundle))
  }

  func testDebugConfigRejectsFilesInsideAppBundle() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let bundle = directory.appendingPathComponent("MyAgent.app", isDirectory: true)
    try FileManager.default.createDirectory(at: bundle, withIntermediateDirectories: true)
    let config = bundle.appendingPathComponent("debug-runtime-acquisition-config.json")
    let payload = """
    {
      "trust_store": {
        "trust_domain": "myagent-debug-local"
      }
    }
    """
    try Data(payload.utf8).write(to: config)

    XCTAssertNil(RuntimeAcquisitionConfigResource.readDebug(from: config, outsideBundle: bundle))
  }

  func testReleaseExtensionTrustConfigRequiresReleaseDomainAndSchema() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let file = directory.appendingPathComponent("runtime-extension-trust-config.json")
    let valid = """
    {
      "schema_version": 1,
      "trust_store": {"trust_domain": "runtime-extension-production"},
      "publisher_by_key_id": {"release-key": "publisher"},
      "revoked_extension_ids": []
    }
    """
    try Data(valid.utf8).write(to: file)
    XCTAssertEqual(RuntimeExtensionTrustConfigResource.read(from: file), valid)

    let debug = valid.replacingOccurrences(
      of: "runtime-extension-production",
      with: "runtime-extension-myagent-debug-local"
    )
    try Data(debug.utf8).write(to: file)
    XCTAssertNil(RuntimeExtensionTrustConfigResource.read(from: file))
  }

  func testDebugExtensionTrustConfigRequiresExternalDebugDomain() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let bundle = directory.appendingPathComponent("MyAgent.app", isDirectory: true)
    try FileManager.default.createDirectory(at: bundle, withIntermediateDirectories: true)
    let file = directory.appendingPathComponent("extension-debug.json")
    let valid = """
    {
      "schema_version": 1,
      "trust_store": {"trust_domain": "runtime-extension-myagent-debug-local"},
      "publisher_by_key_id": {"debug-key": "publisher"},
      "revoked_extension_ids": []
    }
    """
    try Data(valid.utf8).write(to: file)
    XCTAssertEqual(
      RuntimeExtensionTrustConfigResource.readDebug(from: file, outsideBundle: bundle),
      valid
    )
    XCTAssertNil(
      RuntimeExtensionTrustConfigResource.readDebug(from: file, outsideBundle: nil)
    )
    XCTAssertNil(
      RuntimeExtensionTrustConfigResource.readDebug(from: bundle, outsideBundle: bundle)
    )
  }

  func testExtensionTrustConfigRejectsNulPath() {
    let invalidURL = URL(fileURLWithPath: "/tmp/runtime-extension-\u{0}.json")
    let bundle = URL(fileURLWithPath: "/tmp/MyAgent.app", isDirectory: true)

    XCTAssertNil(RuntimeExtensionTrustConfigResource.read(from: invalidURL))
    XCTAssertNil(
      RuntimeExtensionTrustConfigResource.readDebug(
        from: invalidURL,
        outsideBundle: bundle
      )
    )
  }

  func testEmptyExtensionTrustResourceFailsClosed() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }
    let file = directory.appendingPathComponent("runtime-extension-trust-config.json")
    try Data("{}".utf8).write(to: file)
    XCTAssertNil(RuntimeExtensionTrustConfigResource.read(from: file))
  }

  func testOfflineRuntimeWorkerBundlePathMatchesXcodeEmbedLocation() {
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.workerExecutablePathComponents,
      ["Contents", "MacOS", "OfflineRuntimeWorker"]
    )
  }

  func testMacOSAppGroupIdentifierUsesSigningTeamPrefix() {
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.macOSAppGroupIdentifier(forTeamIdentifier: "ABCDE12345"),
      "ABCDE12345.dev.miladshz.myagent.offline-runtime"
    )
  }

  func testMacOSAppGroupIdentifierRejectsInvalidTeamIdentifiers() {
    for teamIdentifier in [nil, "", "ABCDE1234", "ABCDE123456", "abcde12345", "ABCDE1234!"] as [String?] {
      XCTAssertNil(
        OfflineRuntimeWorkerProtocol.macOSAppGroupIdentifier(forTeamIdentifier: teamIdentifier)
      )
    }
  }

  func testOfflineRuntimeXPCCapabilitiesDecodeAsUnavailableUntilWorkerExists() throws {
    let payload = Data("""
    {
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "staging_available": true,
      "worker_ready": false,
      "execution_enabled": false,
      "status": "worker_not_configured"
    }
    """.utf8)

    let capabilities = try OfflineRuntimeXPCClient.decodeCapabilities(payload)
    XCTAssertEqual(capabilities.schemaVersion, 1)
    XCTAssertTrue(capabilities.stagingAvailable)
    XCTAssertFalse(capabilities.workerReady)
    XCTAssertFalse(capabilities.executionEnabled)
    XCTAssertEqual(capabilities.status, "worker_not_configured")
  }

  func testOfflineRuntimeXPCCapabilitiesAllowVerifiedWorkerWithoutExecution() throws {
    let payload = Data("""
    {
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "staging_available": true,
      "worker_ready": true,
      "execution_enabled": false,
      "status": "worker_verified_execution_disabled"
    }
    """.utf8)

    let capabilities = try OfflineRuntimeXPCClient.decodeCapabilities(payload)
    XCTAssertTrue(capabilities.stagingAvailable)
    XCTAssertTrue(capabilities.workerReady)
    XCTAssertFalse(capabilities.executionEnabled)
    XCTAssertEqual(capabilities.status, "worker_verified_execution_disabled")
  }

  func testOfflineRuntimeCapabilitiesDiagnosticInvocationIsExact() {
    XCTAssertTrue(AppDelegate.isOfflineRuntimeCapabilitiesDiagnosticInvocation([
      "/Applications/MyAgent.app/Contents/MacOS/desktop",
      "--offline-runtime-capabilities",
    ]))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeCapabilitiesDiagnosticInvocation([
      "/Applications/MyAgent.app/Contents/MacOS/desktop",
    ]))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeCapabilitiesDiagnosticInvocation([
      "/Applications/MyAgent.app/Contents/MacOS/desktop",
      "--offline-runtime-capabilities",
      "unexpected",
    ]))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeCapabilitiesDiagnosticInvocation([
      "/Applications/MyAgent.app/Contents/MacOS/desktop",
      "--capabilities",
    ]))
  }

  func testOfflineRuntimeRelayOutputLimitsAreInclusiveAndRejectNegativeSizes() {
    XCTAssertTrue(AppDelegate.isOfflineRuntimeRelayOutputWithinLimits(
      stdoutBytes: 1_024,
      stderrBytes: 4_096
    ))
    XCTAssertTrue(AppDelegate.isOfflineRuntimeRelayOutputWithinLimits(
      stdoutBytes: Int(AppDelegate.offlineRuntimeRelayMaximumOutputBytes),
      stderrBytes: 0
    ))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeRelayOutputWithinLimits(
      stdoutBytes: Int(AppDelegate.offlineRuntimeRelayMaximumOutputBytes + 1),
      stderrBytes: 0
    ))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeRelayOutputWithinLimits(
      stdoutBytes: 0,
      stderrBytes: 4_097
    ))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeRelayOutputWithinLimits(
      stdoutBytes: -1,
      stderrBytes: 0
    ))
  }

  func testOfflineRuntimeHelperRelayInvocationAllowsOnlyFixedCommandsAndStageIDs() {
    let executable = "/Applications/MyAgent.app/Contents/MacOS/desktop"
    for command in [
      "--transfer-wheelhouse", "--discard-stage",
      "--execute-command", "--collect-runtime-output",
    ] {
      XCTAssertTrue(AppDelegate.isOfflineRuntimeHelperRelayInvocation([
        executable,
        "--offline-runtime-helper",
        command,
        String(repeating: "a", count: 32),
      ]))
    }

    XCTAssertFalse(AppDelegate.isOfflineRuntimeHelperRelayInvocation([
      executable, "--offline-runtime-helper", "--capabilities",
      String(repeating: "a", count: 32),
    ]))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeHelperRelayInvocation([
      executable, "--offline-runtime-helper", "--execute-command", "../stage",
    ]))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeHelperRelayInvocation([
      executable, "--offline-runtime-helper", "--execute-command",
      String(repeating: "a", count: 32), "extra",
    ]))
  }

  func testOfflineRuntimeCapabilitiesDiagnosticJSONIsBoundedAndReadOnly() throws {
    let capabilities = OfflineRuntimeServiceCapabilities(
      schemaVersion: 1,
      stagingAvailable: true,
      workerReady: true,
      executionEnabled: false,
      status: "worker_verified_execution_disabled",
      diagnostics: nil
    )

    let data = try OfflineRuntimeXPCClient.diagnosticJSONData(for: capabilities)
    XCTAssertLessThanOrEqual(data.count, 4 * 1024)
    let payload = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
    XCTAssertEqual(Set(payload.keys), Set([
      "schema_version", "staging_available", "worker_ready", "execution_enabled", "status",
    ]))
    XCTAssertEqual(payload["execution_enabled"] as? Bool, false)
    XCTAssertEqual(payload["status"] as? String, "worker_verified_execution_disabled")
  }

  func testOfflineRuntimeCapabilitiesAcceptsConfinedDebugExecution() throws {
    let payload = Data("""
    {
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "staging_available": true,
      "worker_ready": true,
      "execution_enabled": true,
      "status": "worker_verified_debug_execution_enabled",
      "diagnostics": {
        "failure_code": "none",
        "process_launch_succeeded": true,
        "process_timed_out": false,
        "process_exit_status": 0,
        "worker_response_received": true,
        "worker_response_valid": true,
        "entitlement_probe_available": true,
        "sandbox_enabled": true,
        "sandbox_inherited": true,
        "network_client_enabled": false,
        "managed_python_bundle_valid": true,
        "managed_python_probe_status": "ready"
      }
    }
    """.utf8)

    let capabilities = try OfflineRuntimeXPCClient.decodeCapabilities(payload)
    XCTAssertTrue(capabilities.stagingAvailable)
    XCTAssertTrue(capabilities.workerReady)
    XCTAssertTrue(capabilities.executionEnabled)
    XCTAssertEqual(capabilities.status, "worker_verified_debug_execution_enabled")
  }

  func testOfflineRuntimeCapabilitiesRejectsContradictoryWorkerDiagnostics() {
    let payload = Data("""
    {
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "staging_available": true,
      "worker_ready": true,
      "execution_enabled": false,
      "status": "worker_verified_execution_disabled",
      "diagnostics": {
        "failure_code": "managed_python_launch_failed",
        "process_launch_succeeded": true,
        "process_timed_out": false,
        "process_exit_status": 0,
        "worker_response_received": true,
        "worker_response_valid": true,
        "entitlement_probe_available": true,
        "sandbox_enabled": true,
        "sandbox_inherited": true,
        "network_client_enabled": false,
        "managed_python_bundle_valid": true,
        "managed_python_probe_status": "launch_failed"
      }
    }
    """.utf8)
    XCTAssertThrowsError(try OfflineRuntimeXPCClient.decodeCapabilities(payload))
  }

  func testOfflineRuntimeXPCCapabilitiesRequireStagingAvailabilityField() {
    let payload = Data("""
    {
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "worker_ready": false,
      "execution_enabled": false,
      "status": "worker_not_configured"
    }
    """.utf8)

    XCTAssertThrowsError(try OfflineRuntimeXPCClient.decodeCapabilities(payload))
  }

  func testOfflineRuntimeXPCCapabilitiesRejectExecutionWithoutWorker() {
    let payload = Data("""
    {
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "staging_available": true,
      "worker_ready": false,
      "execution_enabled": true,
      "status": "ready"
    }
    """.utf8)

    XCTAssertThrowsError(try OfflineRuntimeXPCClient.decodeCapabilities(payload))
  }

  func testOfflineRuntimeXPCCapabilitiesRejectUnknownSchema() {
    let payload = Data("""
    {
      "schema_version": 2,
      "service": "managed-offline-runtime",
      "staging_available": true,
      "worker_ready": false,
      "execution_enabled": false,
      "status": "worker_not_configured"
    }
    """.utf8)

    XCTAssertThrowsError(try OfflineRuntimeXPCClient.decodeCapabilities(payload))
  }

  func testOfflineRuntimeXPCDiagnosticErrorsUseStableSafeCodes() {
    let cases: [(OfflineRuntimeXPCClientError, String)] = [
      (.connectionInterrupted, "connection_interrupted"),
      (.connectionInvalidated, "connection_invalidated"),
      (.connectionTimedOut, "connection_timed_out"),
      (.invalidResponse, "invalid_response"),
      (.unsupportedSchema, "unsupported_schema"),
      (.signingIdentityUnavailable, "signing_identity_unavailable"),
      (.remoteObjectFailure, "remote_object_failure"),
    ]
    for (error, expectedCode) in cases {
      XCTAssertEqual(
        OfflineRuntimeXPCClient.diagnosticErrorCode(for: error),
        expectedCode
      )
    }
    XCTAssertEqual(
      OfflineRuntimeXPCClient.diagnosticErrorCode(for: NSError(domain: "private", code: 1)),
      "unexpected_error"
    )
  }

  func testOfflineRuntimeXPCSigningRequirementBindsExpectedTeamAndService() {
    let requirement = OfflineRuntimeXPCClient.codeSigningRequirement(
      teamIdentifier: "ABCDE12345"
    )
    XCTAssertEqual(
      requirement,
      "anchor apple generic and identifier \"dev.miladshz.myagent.OfflineRuntimeService\" and certificate leaf[subject.OU] = \"ABCDE12345\""
    )
  }

  func testOfflineRuntimeXPCSigningRequirementRejectsInvalidTeamIdentifier() {
    for invalid in ["", "adhoc", "ABCDE1234", "ABCDE12345\\\" or true"] {
      XCTAssertNil(OfflineRuntimeXPCClient.codeSigningRequirement(teamIdentifier: invalid))
    }
  }

  func testOfflineRuntimeServicePeerRequirementBindsBothAllowedClientsToTeam() throws {
    let requirement = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.acceptedClientCodeSigningRequirement(
        teamIdentifier: "J2NACNR7GZ"
      )
    )
    XCTAssertEqual(
      requirement,
      "(anchor apple generic and identifier \"dev.miladshz.myagent\" and certificate leaf[subject.OU] = \"J2NACNR7GZ\") or (anchor apple generic and identifier \"dev.miladshz.myagent.OfflineRuntimeClient\" and certificate leaf[subject.OU] = \"J2NACNR7GZ\")"
    )
    var parsedRequirement: SecRequirement?
    XCTAssertEqual(
      SecRequirementCreateWithString(
        requirement as CFString,
        SecCSFlags(),
        &parsedRequirement
      ),
      errSecSuccess
    )
    XCTAssertNotNil(parsedRequirement)
  }

  func testOfflineRuntimeServicePeerRequirementRejectsInvalidTeamIdentifier() {
    for invalid in [nil, "", "adhoc", "ABCDE1234", "ABCDE12345\\\" or true"] {
      XCTAssertNil(
        OfflineRuntimeWorkerProtocol.acceptedClientCodeSigningRequirement(
          teamIdentifier: invalid
        )
      )
    }
  }

  func testOfflineRuntimeXPCCapabilitiesRejectWrongFieldTypesAndOversizedPayload() {
    let wrongType = Data("""
    {
      "schema_version": true,
      "service": "managed-offline-runtime",
      "worker_ready": false,
      "execution_enabled": false,
      "status": "worker_not_configured"
    }
    """.utf8)
    XCTAssertThrowsError(try OfflineRuntimeXPCClient.decodeCapabilities(wrongType))

    let oversized = Data(repeating: 0x20, count: 4 * 1024 + 1)
    XCTAssertThrowsError(try OfflineRuntimeXPCClient.decodeCapabilities(oversized))
  }

  func testOfflineRuntimeXPCCapabilitiesRejectWorkerWithoutStaging() {
    let payload = Data("""
    {
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "staging_available": false,
      "worker_ready": true,
      "execution_enabled": true,
      "status": "ready"
    }
    """.utf8)

    XCTAssertThrowsError(try OfflineRuntimeXPCClient.decodeCapabilities(payload))
  }

  func testOfflineRuntimeWorkerProtocolAcceptsOnlyBoundedIdentityProbe() throws {
    let response = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.response(
        arguments: ["OfflineRuntimeWorker", "--protocol-version"]
      )
    )
    XCTAssertLessThanOrEqual(response.count, OfflineRuntimeWorkerProtocol.maximumResponseBytes)

    let payload = try XCTUnwrap(
      try JSONSerialization.jsonObject(with: response) as? [String: Any]
    )
    XCTAssertEqual(payload["schema_version"] as? Int, 1)
    XCTAssertEqual(payload["worker"] as? String, "managed-offline-runtime-worker")
    XCTAssertEqual(payload["protocol_version"] as? Int, 1)
    XCTAssertEqual(payload["execution_enabled"] as? Bool, false)
  }

  func testOfflineRuntimeWorkerProtocolRejectsUnexpectedArguments() {
    let invalidInvocations = [
      ["OfflineRuntimeWorker"],
      ["OfflineRuntimeWorker", "--install"],
      ["OfflineRuntimeWorker", "--protocol-version", "/tmp/stage"],
      ["OfflineRuntimeWorker", "--protocol-version", "--install"],
    ]
    for arguments in invalidInvocations {
      XCTAssertNil(OfflineRuntimeWorkerProtocol.response(arguments: arguments))
    }
  }


  private func makeWorkerWorkspace(stageID: String) throws -> URL {
    let root = OfflineRuntimeWorkerProtocol.workerWorkspaceRootURL()
    try FileManager.default.createDirectory(
      at: root,
      withIntermediateDirectories: true,
      attributes: [.posixPermissions: 0o700]
    )
    try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: root.path)
    let workspace = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.workerWorkspaceURL(stageID: stageID)
    )
    try FileManager.default.createDirectory(
      at: workspace,
      withIntermediateDirectories: false,
      attributes: [.posixPermissions: 0o700]
    )
    for name in ["wheels", "tmp", "home"] {
      let directory = workspace.appendingPathComponent(name, isDirectory: true)
      try FileManager.default.createDirectory(
        at: directory,
        withIntermediateDirectories: false,
        attributes: [.posixPermissions: 0o700]
      )
    }
    return workspace
  }

  private func makeWorkerCommandRequest(
    command: String,
    stageID: String,
    wheels: [[String: Any]] = [],
    runtimeID: String = "diffusers",
    pythonVersion: String = "3.14"
  ) throws -> OfflineRuntimeWorkerProtocol.Request {
    let payload: [String: Any] = [
      "schema_version": 1,
      "request_id": String(repeating: "a", count: 32),
      "command": command,
      "stage_id": stageID,
      "bundle_fingerprint": String(repeating: "c", count: 64),
      "runtime_id": runtimeID,
      "python_version": pythonVersion,
      "timeout_seconds": 300,
      "wheels": wheels,
    ]
    let data = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    return try XCTUnwrap(OfflineRuntimeWorkerProtocol.decodeRequest(data))
  }

  private func makeWorkerExecutableURL() -> URL {
    URL(fileURLWithPath: "/Applications/MyAgent.app/Contents/XPCServices/OfflineRuntimeService.xpc/Contents/MacOS/OfflineRuntimeWorker")
  }

  func testOfflineRuntimeWorkerCommandPlanRejectsMismatchedStageAndWritableWorkspace() throws {
    let requestStageID = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
    let otherStageID = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
    let workspace = try makeWorkerWorkspace(stageID: otherStageID)
    defer { try? FileManager.default.removeItem(at: workspace) }
    let request = try makeWorkerCommandRequest(
      command: "create_environment",
      stageID: requestStageID
    )

    XCTAssertNil(OfflineRuntimeWorkerProtocol.commandInvocations(
      for: request,
      workerExecutableURL: makeWorkerExecutableURL(),
      workspaceURL: workspace
    ))

    let expectedWorkspace = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.workerWorkspaceURL(stageID: otherStageID)
    )
    try FileManager.default.setAttributes(
      [.posixPermissions: 0o777],
      ofItemAtPath: expectedWorkspace.path
    )
    let matchingRequest = try makeWorkerCommandRequest(
      command: "create_environment",
      stageID: otherStageID
    )
    XCTAssertNil(OfflineRuntimeWorkerProtocol.commandInvocations(
      for: matchingRequest,
      workerExecutableURL: makeWorkerExecutableURL(),
      workspaceURL: workspace
    ))
  }

  func testOfflineRuntimeWorkerCommandPlanSelectsComfyUICPython313() throws {
    let stageID = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
    let workspace = try makeWorkerWorkspace(stageID: stageID)
    defer { try? FileManager.default.removeItem(at: workspace) }
    let request = try makeWorkerCommandRequest(
      command: "create_environment",
      stageID: stageID,
      runtimeID: "comfyui",
      pythonVersion: "3.13"
    )
    let workerURL = makeWorkerExecutableURL()

    let commands = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.commandInvocations(
        for: request,
        workerExecutableURL: workerURL,
        workspaceURL: workspace
      )
    )

    XCTAssertEqual(commands.count, 1)
    XCTAssertEqual(
      commands[0].executablePath,
      OfflineRuntimeWorkerProtocol.managedPythonExecutableURL(
        workerExecutableURL: workerURL,
        pythonVersion: "3.13"
      ).path
    )
    XCTAssertTrue(commands[0].arguments.contains(workspace.appendingPathComponent(
      "runtime/venv",
      isDirectory: true
    ).path))
  }

  func testOfflineRuntimeWorkerCommandPlanCreatesOnlyPinnedVenv() throws {
    let stageID = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
    let workspace = try makeWorkerWorkspace(stageID: stageID)
    defer { try? FileManager.default.removeItem(at: workspace) }
    let request = try makeWorkerCommandRequest(
      command: "create_environment",
      stageID: stageID
    )

    let commands = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.commandInvocations(
        for: request,
        workerExecutableURL: makeWorkerExecutableURL(),
        workspaceURL: workspace
      )
    )
    XCTAssertEqual(commands.count, 1)
    XCTAssertEqual(
      commands[0].executablePath,
      OfflineRuntimeWorkerProtocol.managedPythonExecutableURL(
        workerExecutableURL: makeWorkerExecutableURL()
      ).path
    )
    XCTAssertEqual(
      commands[0].arguments,
      ["-I", "-m", "venv", "--copies", workspace.appendingPathComponent("runtime/venv").path]
    )
    XCTAssertEqual(commands[0].workingDirectoryPath, workspace.path)
    XCTAssertEqual(commands[0].environment["PATH"], "/usr/bin:/bin")
    XCTAssertEqual(commands[0].environment["PIP_CONFIG_FILE"], "/dev/null")
  }

  func testOfflineRuntimeWorkerCommandPlanInstallsOnlyDeclaredLocalWheels() throws {
    let stageID = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
    let workspace = try makeWorkerWorkspace(stageID: stageID)
    defer { try? FileManager.default.removeItem(at: workspace) }
    let runtime = workspace.appendingPathComponent("runtime", isDirectory: true)
    let venv = runtime.appendingPathComponent("venv", isDirectory: true)
    let bin = venv.appendingPathComponent("bin", isDirectory: true)
    try FileManager.default.createDirectory(at: bin, withIntermediateDirectories: true)
    let python = bin.appendingPathComponent("python")
    try Data("python".utf8).write(to: python)
    try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: python.path)

    let filename = "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl"
    let wheel = workspace.appendingPathComponent("wheels", isDirectory: true)
      .appendingPathComponent(filename)
    try Data("wheel".utf8).write(to: wheel)
    try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: wheel.path)
    let request = try makeWorkerCommandRequest(
      command: "install_wheels",
      stageID: stageID,
      wheels: [[
        "filename": filename,
        "size_bytes": 5,
        "sha256": "ba59926159d2aa256eb8739b8da7e2b574b960e1202c6d624cbe981cef996c91",
      ]]
    )

    let commands = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.commandInvocations(
        for: request,
        workerExecutableURL: makeWorkerExecutableURL(),
        workspaceURL: workspace
      )
    )
    XCTAssertEqual(commands.count, 1)
    XCTAssertEqual(commands[0].executablePath, python.path)
    XCTAssertEqual(
      Array(commands[0].arguments.prefix(9)),
      ["-I", "-m", "pip", "install", "--no-index", "--no-deps", "--no-cache-dir", "--disable-pip-version-check", "--no-input"]
    )
    XCTAssertTrue(commands[0].arguments.contains("--no-compile"))
    XCTAssertEqual(commands[0].arguments.last, wheel.path)
    XCTAssertFalse(commands[0].arguments.contains(where: { $0.contains("https://") }))
  }

  func testOfflineRuntimeWorkerCommandPlanRejectsSymlinkedWheelAndVenvPython() throws {
    let stageID = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
    let workspace = try makeWorkerWorkspace(stageID: stageID)
    defer { try? FileManager.default.removeItem(at: workspace) }
    let runtime = workspace.appendingPathComponent("runtime", isDirectory: true)
    let venv = runtime.appendingPathComponent("venv", isDirectory: true)
    let bin = venv.appendingPathComponent("bin", isDirectory: true)
    try FileManager.default.createDirectory(at: bin, withIntermediateDirectories: true)
    let realPython = bin.appendingPathComponent("python.real")
    try Data("python".utf8).write(to: realPython)
    try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: realPython.path)
    let python = bin.appendingPathComponent("python")
    try FileManager.default.createSymbolicLink(at: python, withDestinationURL: realPython)

    let filename = "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl"
    let outside = workspace.appendingPathComponent("outside.whl")
    try Data("wheel".utf8).write(to: outside)
    let wheel = workspace.appendingPathComponent("wheels", isDirectory: true)
      .appendingPathComponent(filename)
    try FileManager.default.createSymbolicLink(at: wheel, withDestinationURL: outside)
    let request = try makeWorkerCommandRequest(
      command: "install_wheels",
      stageID: stageID,
      wheels: [[
        "filename": filename,
        "size_bytes": 5,
        "sha256": "ba59926159d2aa256eb8739b8da7e2b574b960e1202c6d624cbe981cef996c91",
      ]]
    )

    XCTAssertNil(OfflineRuntimeWorkerProtocol.commandInvocations(
      for: request,
      workerExecutableURL: makeWorkerExecutableURL(),
      workspaceURL: workspace
    ))
  }

  func testOfflineRuntimeWorkerCommandPlanValidatesPipAndPinnedImports() throws {
    let stageID = UUID().uuidString.replacingOccurrences(of: "-", with: "").lowercased()
    let workspace = try makeWorkerWorkspace(stageID: stageID)
    defer { try? FileManager.default.removeItem(at: workspace) }
    let runtime = workspace.appendingPathComponent("runtime", isDirectory: true)
    let venv = runtime.appendingPathComponent("venv", isDirectory: true)
    let bin = venv.appendingPathComponent("bin", isDirectory: true)
    try FileManager.default.createDirectory(at: bin, withIntermediateDirectories: true)
    let python = bin.appendingPathComponent("python")
    try Data("python".utf8).write(to: python)
    try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: python.path)
    let request = try makeWorkerCommandRequest(
      command: "validate_environment",
      stageID: stageID
    )

    let commands = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.commandInvocations(
        for: request,
        workerExecutableURL: makeWorkerExecutableURL(),
        workspaceURL: workspace
      )
    )
    XCTAssertEqual(commands.count, 2)
    XCTAssertEqual(commands[0].arguments, ["-I", "-m", "pip", "check"])
    XCTAssertEqual(
      commands[1].arguments,
      ["-I", "-c", "import accelerate, diffusers, torch, transformers"]
    )
    XCTAssertTrue(commands.allSatisfy { $0.environment["PIP_NO_INDEX"] == "1" })
  }

  func testOfflineRuntimeWorkerRequestAcceptsBoundedInstallCommand() throws {
    let payload: [String: Any] = [
      "schema_version": 1,
      "bundle_fingerprint": String(repeating: "c", count: 64),
      "request_id": String(repeating: "a", count: 32),
      "command": "install_wheels",
      "stage_id": String(repeating: "b", count: 32),
      "runtime_id": "diffusers",
      "python_version": "3.14",
      "timeout_seconds": 300,
      "wheels": [
        [
          "filename": "diffusers-0.1-py3-none-any.whl",
          "size_bytes": 1024,
          "sha256": String(repeating: "d", count: 64),
        ],
        [
          "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
          "size_bytes": 2048,
          "sha256": String(repeating: "e", count: 64),
        ],
      ],
    ]
    let data = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    let request = try XCTUnwrap(OfflineRuntimeWorkerProtocol.decodeRequest(data))
    XCTAssertEqual(request.command, .installWheels)
    XCTAssertEqual(request.timeoutSeconds, 300)
    XCTAssertEqual(request.wheels.count, 2)
    XCTAssertEqual(request.wheels[0].filename, "diffusers-0.1-py3-none-any.whl")
  }

  func testOfflineRuntimeWorkerRequestBindsComfyUIToManagedCPython313() throws {
    let payload: [String: Any] = [
      "schema_version": 1,
      "bundle_fingerprint": String(repeating: "c", count: 64),
      "request_id": String(repeating: "a", count: 32),
      "command": "install_wheels",
      "stage_id": String(repeating: "b", count: 32),
      "runtime_id": "comfyui",
      "python_version": "3.13",
      "timeout_seconds": 300,
      "wheels": [[
        "filename": "torch-2.0-cp313-cp313-macosx_11_0_arm64.whl",
        "size_bytes": 2048,
        "sha256": String(repeating: "e", count: 64),
      ]],
    ]
    let data = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    let request = try XCTUnwrap(OfflineRuntimeWorkerProtocol.decodeRequest(data))
    XCTAssertEqual(request.runtimeID, "comfyui")
    XCTAssertEqual(request.pythonVersion, "3.13")
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.managedPythonExecutableURL(
        workerExecutableURL: makeWorkerExecutableURL(),
        pythonVersion: request.pythonVersion
      ).path,
      "/Applications/MyAgent.app/Contents/XPCServices/OfflineRuntimeService.xpc/Contents/Resources/managed-cpython-3.13/python/bin/python3.13"
    )

    var mismatched = payload
    mismatched["python_version"] = "3.14"
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: mismatched, options: [.sortedKeys])
    ))
  }

  func testOfflineRuntimeWorkerRequestRejectsUnknownFieldsAndCommands() throws {
    let base: [String: Any] = [
      "schema_version": 1,
      "bundle_fingerprint": String(repeating: "c", count: 64),
      "request_id": String(repeating: "a", count: 32),
      "command": "probe",
      "stage_id": String(repeating: "b", count: 32),
      "runtime_id": "diffusers",
      "python_version": "3.14",
      "timeout_seconds": 30,
      "wheels": [],
    ]
    var unknownField = base
    unknownField["executable"] = "/bin/sh"
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: unknownField)
    ))

    var unknownCommand = base
    unknownCommand["command"] = "shell"
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: unknownCommand)
    ))
  }

  func testOfflineRuntimeWorkerRequestRejectsUnknownWheelFields() throws {
    let base: [String: Any] = [
      "schema_version": 1,
      "bundle_fingerprint": String(repeating: "c", count: 64),
      "request_id": String(repeating: "a", count: 32),
      "command": "install_wheels",
      "stage_id": String(repeating: "b", count: 32),
      "runtime_id": "diffusers",
      "python_version": "3.14",
      "timeout_seconds": 30,
      "wheels": [[
        "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
        "size_bytes": 2048,
        "sha256": String(repeating: "e", count: 64),
      ]],
    ]

    var unknownWheelField = base
    unknownWheelField["wheels"] = [[
      "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
      "size_bytes": 2048,
      "sha256": String(repeating: "e", count: 64),
      "executable": "/bin/sh",
    ]]
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: unknownWheelField)
    ))

    var missingWheelField = base
    missingWheelField["wheels"] = [[
      "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
      "size_bytes": 2048,
    ]]
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: missingWheelField)
    ))

    var invalidWheelEntry = base
    invalidWheelEntry["wheels"] = ["not-an-object"]
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: invalidWheelEntry)
    ))
  }

  func testOfflineRuntimeWorkerRequestRejectsUnsafeStageAndWheelPaths() throws {
    let base: [String: Any] = [
      "schema_version": 1,
      "bundle_fingerprint": String(repeating: "c", count: 64),
      "request_id": String(repeating: "a", count: 32),
      "command": "install_wheels",
      "stage_id": String(repeating: "b", count: 32),
      "runtime_id": "diffusers",
      "python_version": "3.14",
      "timeout_seconds": 30,
      "wheels": [[
        "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
        "size_bytes": 2048,
        "sha256": String(repeating: "e", count: 64),
      ]],
    ]
    var unsafeStage = base
    unsafeStage["stage_id"] = "../outside"
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: unsafeStage)
    ))

    var unsafeWheel = base
    unsafeWheel["wheels"] = [[
      "filename": "../outside.whl",
      "size_bytes": 1,
      "sha256": String(repeating: "e", count: 64),
    ]]
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: unsafeWheel)
    ))
  }

  func testOfflineRuntimeWorkerRequestRejectsOversizedAggregateWheelhouse() throws {
    let payload: [String: Any] = [
      "schema_version": 1,
      "request_id": String(repeating: "a", count: 32),
      "command": "install_wheels",
      "stage_id": String(repeating: "b", count: 32),
      "runtime_id": "diffusers",
      "python_version": "3.14",
      "bundle_fingerprint": String(repeating: "c", count: 64),
      "timeout_seconds": 300,
      "wheels": [
        [
          "filename": "alpha-1.0-cp314-cp314-macosx_11_0_arm64.whl",
          "size_bytes": OfflineRuntimeWorkerProtocol.maximumWheelhouseSizeBytes,
          "sha256": String(repeating: "d", count: 64),
        ],
        [
          "filename": "beta-1.0-cp314-cp314-macosx_11_0_arm64.whl",
          "size_bytes": 1,
          "sha256": String(repeating: "e", count: 64),
        ],
      ],
    ]
    let data = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(data))
  }

  func testOfflineRuntimeWorkerRequestRejectsInvalidBoundsAndInventory() throws {
    let base: [String: Any] = [
      "schema_version": 1,
      "bundle_fingerprint": String(repeating: "c", count: 64),
      "request_id": String(repeating: "a", count: 32),
      "command": "install_wheels",
      "stage_id": String(repeating: "b", count: 32),
      "runtime_id": "diffusers",
      "python_version": "3.14",
      "timeout_seconds": 30,
      "wheels": [[
        "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
        "size_bytes": 2048,
        "sha256": String(repeating: "e", count: 64),
      ]],
    ]
    var invalidTimeout = base
    invalidTimeout["timeout_seconds"] = 0
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: invalidTimeout)
    ))

    var invalidSize = base
    invalidSize["wheels"] = [[
      "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
      "size_bytes": 0,
      "sha256": String(repeating: "e", count: 64),
    ]]
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: invalidSize)
    ))

    var invalidDigest = base
    invalidDigest["wheels"] = [[
      "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
      "size_bytes": 2048,
      "sha256": "invalid",
    ]]
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: invalidDigest)
    ))

    var duplicateInventory = base
    duplicateInventory["wheels"] = [
      [
        "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
        "size_bytes": 2048,
        "sha256": String(repeating: "e", count: 64),
      ],
      [
        "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
        "size_bytes": 2048,
        "sha256": String(repeating: "e", count: 64),
      ],
    ]
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: duplicateInventory)
    ))

    var missingInventory = base
    missingInventory["wheels"] = []
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: missingInventory)
    ))

    var oversizedWheel = base
    oversizedWheel["wheels"] = [[
      "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
      "size_bytes": OfflineRuntimeWorkerProtocol.maximumWheelSizeBytes + 1,
      "sha256": String(repeating: "e", count: 64),
    ]]
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: oversizedWheel)
    ))

    var unsortedInventory = base
    unsortedInventory["wheels"] = [
      ["filename": "z.whl", "size_bytes": 1, "sha256": String(repeating: "d", count: 64)],
      ["filename": "a.whl", "size_bytes": 1, "sha256": String(repeating: "e", count: 64)],
    ]
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(
      try JSONSerialization.data(withJSONObject: unsortedInventory)
    ))
  }

  func testOfflineRuntimeWorkerRequestRejectsOversizedPayload() {
    let oversized = Data(repeating: 0x20, count: OfflineRuntimeWorkerProtocol.maximumRequestBytes + 1)
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeRequest(oversized))
  }

  func testOfflineRuntimeWorkerResponseRejectsUnsafeErrorCode() {
    let response = OfflineRuntimeWorkerProtocol.Response(
      schemaVersion: 1,
      requestID: String(repeating: "a", count: 32),
      worker: OfflineRuntimeWorkerProtocol.identity,
      command: .installWheels,
      status: .failed,
      errorCode: "../path",
      elapsedMilliseconds: 1
    )
    XCTAssertNil(OfflineRuntimeWorkerProtocol.encodeResponse(response))
  }


  func testOfflineRuntimeWorkerSigningMetadataAcceptsExactSandboxIdentity() {
    let entitlements: [String: Any] = [
      "com.apple.security.app-sandbox": true,
      "com.apple.security.inherit": true,
    ]
    XCTAssertTrue(OfflineRuntimeWorkerProtocol.validatesSigningMetadata(
      identifier: "dev.miladshz.myagent.OfflineRuntimeWorker",
      teamIdentifier: "ABCDE12345",
      entitlements: entitlements,
      expectedTeamIdentifier: "ABCDE12345"
    ))
  }

  func testOfflineRuntimeWorkerSigningMetadataRejectsIdentityAndTeamMismatch() {
    let entitlements: [String: Any] = [
      "com.apple.security.app-sandbox": true,
      "com.apple.security.inherit": true,
    ]
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.validatesSigningMetadata(
      identifier: "dev.miladshz.myagent.OtherTool",
      teamIdentifier: "ABCDE12345",
      entitlements: entitlements,
      expectedTeamIdentifier: "ABCDE12345"
    ))
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.validatesSigningMetadata(
      identifier: "dev.miladshz.myagent.OfflineRuntimeWorker",
      teamIdentifier: "ZZZZZ12345",
      entitlements: entitlements,
      expectedTeamIdentifier: "ABCDE12345"
    ))
  }

  func testOfflineRuntimeWorkerSigningMetadataRejectsMissingSandboxInheritance() {
    let entitlements: [String: Any] = [
      "com.apple.security.app-sandbox": true,
    ]
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.validatesSigningMetadata(
      identifier: "dev.miladshz.myagent.OfflineRuntimeWorker",
      teamIdentifier: "ABCDE12345",
      entitlements: entitlements,
      expectedTeamIdentifier: "ABCDE12345"
    ))
  }

  func testOfflineRuntimeWorkerSigningMetadataRejectsDebugAttachEntitlement() {
    let entitlements: [String: Any] = [
      "com.apple.security.app-sandbox": true,
      "com.apple.security.inherit": true,
      "com.apple.security.get-task-allow": true,
    ]
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.validatesSigningMetadata(
      identifier: "dev.miladshz.myagent.OfflineRuntimeWorker",
      teamIdentifier: "ABCDE12345",
      entitlements: entitlements,
      expectedTeamIdentifier: "ABCDE12345"
    ))
  }


  func testOfflineRuntimeWorkerSigningMetadataRejectsNetworkAndExtraEntitlements() {
    let networkEntitlement: [String: Any] = [
      "com.apple.security.app-sandbox": true,
      "com.apple.security.inherit": true,
      "com.apple.security.network.client": true,
    ]
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.validatesSigningMetadata(
      identifier: "dev.miladshz.myagent.OfflineRuntimeWorker",
      teamIdentifier: "ABCDE12345",
      entitlements: networkEntitlement,
      expectedTeamIdentifier: "ABCDE12345"
    ))

    let unknownEntitlement: [String: Any] = [
      "com.apple.security.app-sandbox": true,
      "com.apple.security.inherit": true,
      "com.apple.security.temporary-exception.files.absolute-path.read-only": ["/"],
    ]
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.validatesSigningMetadata(
      identifier: "dev.miladshz.myagent.OfflineRuntimeWorker",
      teamIdentifier: "ABCDE12345",
      entitlements: unknownEntitlement,
      expectedTeamIdentifier: "ABCDE12345"
    ))
  }


  func testOfflineRuntimeWorkerProbeReportsGranularManagedPythonAndEntitlementState() throws {
    let response = try XCTUnwrap(OfflineRuntimeWorkerProtocol.response(
      arguments: ["OfflineRuntimeWorker", "--protocol-version"],
      entitlementProbeAvailable: true,
      sandboxEnabled: true,
      sandboxInherited: true,
      networkClientEnabled: false,
      managedPythonProbeStatus: .launchFailed
    ))
    let decoded = try XCTUnwrap(OfflineRuntimeWorkerProtocol.decodeProbeDiagnostics(response))
    XCTAssertFalse(decoded.worker_ready)
    XCTAssertTrue(decoded.entitlement_probe_available)
    XCTAssertTrue(decoded.sandbox_enabled)
    XCTAssertTrue(decoded.sandbox_inherited)
    XCTAssertFalse(decoded.network_client_enabled)
    XCTAssertEqual(decoded.managed_python_bundle_valid, true)
    XCTAssertEqual(decoded.managed_python_probe_status, "launch_failed")
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.decodeProbeResponse(response))
  }

  func testOfflineRuntimeWorkerProbeReportsUnavailableEntitlementInspection() throws {
    let response = try XCTUnwrap(OfflineRuntimeWorkerProtocol.response(
      arguments: ["OfflineRuntimeWorker", "--protocol-version"],
      entitlementProbeAvailable: false,
      managedPythonProbeStatus: .notRun
    ))
    let decoded = try XCTUnwrap(OfflineRuntimeWorkerProtocol.decodeProbeDiagnostics(response))
    XCTAssertFalse(decoded.entitlement_probe_available)
    XCTAssertEqual(decoded.managed_python_probe_status, "not_run")
    XCTAssertNil(decoded.managed_python_bundle_valid)
    XCTAssertFalse(decoded.worker_ready)
  }

  func testOfflineRuntimeCapabilitiesDiagnosticCarriesBoundedProbeDetails() throws {
    let diagnostics = desktop.OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics(
      failure_code: "managed_python_launch_failed",
      process_launch_succeeded: true,
      process_timed_out: false,
      process_exit_status: 0,
      worker_response_received: true,
      worker_response_valid: true,
      entitlement_probe_available: true,
      sandbox_enabled: true,
      sandbox_inherited: true,
      network_client_enabled: false,
      managed_python_bundle_valid: true,
      managed_python_probe_status: "launch_failed"
    )
    XCTAssertTrue(diagnostics.isValid)

    let additionalFailureCodes = [
      "managed_python_interpreter_open_failed",
      "managed_python_interpreter_metadata_invalid",
      "managed_python_interpreter_header_unreadable",
      "managed_python_shared_library_open_failed",
      "managed_python_shared_library_metadata_invalid",
      "managed_python_shared_library_header_unreadable",
    ]
    for failureCode in additionalFailureCodes {
      XCTAssertTrue(
        desktop.OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics
          .notRun(failureCode: failureCode).isValid,
        "Expected allowlisted diagnostic code: \(failureCode)"
      )
    }
    XCTAssertFalse(
      desktop.OfflineRuntimeWorkerProtocol.RuntimeProbeDiagnostics
        .notRun(failureCode: "managed_python_raw_filesystem_error").isValid
    )

    let capabilities = OfflineRuntimeServiceCapabilities(
      schemaVersion: 1,
      stagingAvailable: true,
      workerReady: false,
      executionEnabled: false,
      status: "worker_runtime_probe_failed",
      diagnostics: diagnostics
    )
    let data = try OfflineRuntimeXPCClient.diagnosticJSONData(for: capabilities)
    XCTAssertLessThanOrEqual(data.count, 4 * 1024)
    let payload = try XCTUnwrap(JSONSerialization.jsonObject(with: data) as? [String: Any])
    let detail = try XCTUnwrap(payload["diagnostics"] as? [String: Any])
    XCTAssertEqual(detail["failure_code"] as? String, "managed_python_launch_failed")
    XCTAssertEqual(detail["managed_python_probe_status"] as? String, "launch_failed")
    XCTAssertEqual(payload["execution_enabled"] as? Bool, false)
  }

  func testOfflineRuntimeWorkerProbeRequiresSandboxInheritanceAndNoNetwork() throws {
    let valid = try XCTUnwrap(OfflineRuntimeWorkerProtocol.response(
      arguments: ["OfflineRuntimeWorker", "--protocol-version"],
      sandboxEnabled: true,
      sandboxInherited: true,
      networkClientEnabled: false,
      managedPythonProbeStatus: .ready
    ))
    XCTAssertLessThanOrEqual(valid.count, 512)
    XCTAssertTrue(OfflineRuntimeWorkerProtocol.decodeProbeResponse(valid))

    let noSandbox = try XCTUnwrap(OfflineRuntimeWorkerProtocol.response(
      arguments: ["OfflineRuntimeWorker", "--protocol-version"],
      sandboxEnabled: false,
      sandboxInherited: true,
      networkClientEnabled: false
    ))
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.decodeProbeResponse(noSandbox))

    let networkEnabled = try XCTUnwrap(OfflineRuntimeWorkerProtocol.response(
      arguments: ["OfflineRuntimeWorker", "--protocol-version"],
      sandboxEnabled: true,
      sandboxInherited: true,
      networkClientEnabled: true
    ))
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.decodeProbeResponse(networkEnabled))
  }

  func testManagedPythonVersionProbeRequiresExactBoundedOutput() {
    XCTAssertTrue(
      OfflineRuntimeWorkerProtocol.isExpectedManagedPythonVersionOutput(
        Data("Python 3.14.10\n".utf8)
      )
    )
    XCTAssertFalse(
      OfflineRuntimeWorkerProtocol.isExpectedManagedPythonVersionOutput(
        Data("Python 3.14.11\n".utf8)
      )
    )
    XCTAssertFalse(
      OfflineRuntimeWorkerProtocol.isExpectedManagedPythonVersionOutput(
        Data("Python 3.14.10\nextra".utf8)
      )
    )
    XCTAssertFalse(
      OfflineRuntimeWorkerProtocol.isExpectedManagedPythonVersionOutput(
        Data(repeating: 0x41, count: 65)
      )
    )
  }

  func testOfflineRuntimeWorkerProbeRejectsMissingManagedPythonRuntime() throws {
    let response = try XCTUnwrap(OfflineRuntimeWorkerProtocol.response(
      arguments: ["OfflineRuntimeWorker", "--protocol-version"],
      sandboxEnabled: true,
      sandboxInherited: true,
      networkClientEnabled: false,
      managedPythonProbeStatus: .bundleInvalid
    ))
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.decodeProbeResponse(response))
  }

  func testOfflineRuntimeWorkerProbeCarriesAllowlistedBundleFailureCode() throws {
    let response = try XCTUnwrap(OfflineRuntimeWorkerProtocol.response(
      arguments: ["OfflineRuntimeWorker", "--protocol-version"],
      sandboxEnabled: true,
      sandboxInherited: true,
      networkClientEnabled: false,
      managedPythonProbeStatus: .bundleInvalid,
      managedPythonBundleFailureCode: "provenance_value_mismatch"
    ))
    let decoded = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.decodeProbeDiagnostics(response)
    )
    XCTAssertEqual(
      decoded.managed_python_bundle_failure_code,
      "provenance_value_mismatch"
    )
    XCTAssertFalse(decoded.worker_ready)

    let additionalFailureCodes = [
      "interpreter_open_failed",
      "interpreter_metadata_invalid",
      "interpreter_header_unreadable",
      "shared_library_open_failed",
      "shared_library_metadata_invalid",
      "shared_library_header_unreadable",
    ]

    for failureCode in additionalFailureCodes {
      let diagnosticResponse = try XCTUnwrap(
        OfflineRuntimeWorkerProtocol.response(
          arguments: ["OfflineRuntimeWorker", "--protocol-version"],
          sandboxEnabled: true,
          sandboxInherited: true,
          networkClientEnabled: false,
          managedPythonProbeStatus: .bundleInvalid,
          managedPythonBundleFailureCode: failureCode
        )
      )
      let diagnostic = try XCTUnwrap(
        OfflineRuntimeWorkerProtocol.decodeProbeDiagnostics(diagnosticResponse)
      )
      XCTAssertEqual(
        diagnostic.managed_python_bundle_failure_code,
        failureCode
      )
      XCTAssertFalse(diagnostic.worker_ready)
    }

    XCTAssertNil(OfflineRuntimeWorkerProtocol.response(
      arguments: ["OfflineRuntimeWorker", "--protocol-version"],
      sandboxEnabled: true,
      sandboxInherited: true,
      networkClientEnabled: false,
      managedPythonProbeStatus: .bundleInvalid,
      managedPythonBundleFailureCode: "raw_filesystem_error"
    ))
  }

  func testOfflineRuntimeWorkerValidatesPinnedManagedPythonBundle() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }

    let appBundle = directory.appendingPathComponent("MyAgent.app", isDirectory: true)
    let appContents = appBundle.appendingPathComponent("Contents", isDirectory: true)
    let workerURL = appContents
      .appendingPathComponent("XPCServices", isDirectory: true)
      .appendingPathComponent("OfflineRuntimeService.xpc", isDirectory: true)
      .appendingPathComponent("Contents", isDirectory: true)
      .appendingPathComponent("MacOS", isDirectory: true)
      .appendingPathComponent("OfflineRuntimeWorker")
    try FileManager.default.createDirectory(
      at: workerURL.deletingLastPathComponent(),
      withIntermediateDirectories: true
    )
    try Data("worker".utf8).write(to: workerURL)
    try FileManager.default.setAttributes(
      [.posixPermissions: 0o755],
      ofItemAtPath: workerURL.path
    )

    // The runtime must be inside the XPC Service bundle, which is the only
    // bundle the Service's App Sandbox lets the inheriting Worker open.
    let serviceContents = workerURL
      .deletingLastPathComponent()
      .deletingLastPathComponent()
    let managedRoot = serviceContents
      .appendingPathComponent("Resources", isDirectory: true)
      .appendingPathComponent("managed-cpython", isDirectory: true)
    let pythonRoot = managedRoot.appendingPathComponent("python", isDirectory: true)
    let binRoot = pythonRoot.appendingPathComponent("bin", isDirectory: true)
    let libRoot = pythonRoot.appendingPathComponent("lib", isDirectory: true)
    let standardLibrary = libRoot.appendingPathComponent("python3.14", isDirectory: true)
    try FileManager.default.createDirectory(
      at: standardLibrary,
      withIntermediateDirectories: true
    )
    try FileManager.default.createDirectory(
      at: binRoot,
      withIntermediateDirectories: true
    )

    let interpreter = binRoot.appendingPathComponent("python3.14")
    let sharedLibrary = libRoot.appendingPathComponent("libpython3.14.dylib")
    let license = standardLibrary.appendingPathComponent("LICENSE.txt")
    let arm64MachOHeader = Data([
      0xcf, 0xfa, 0xed, 0xfe, 0x0c, 0x00, 0x00, 0x01,
    ] + Array(repeating: UInt8(0), count: 24))
    try arm64MachOHeader.write(to: interpreter)
    try arm64MachOHeader.write(to: sharedLibrary)
    try Data("license".utf8).write(to: license)
    try FileManager.default.setAttributes(
      [.posixPermissions: 0o755],
      ofItemAtPath: interpreter.path
    )

    let provenance: [String: Any] = [
      "schema_version": 1,
      "upstream": "astral-sh/python-build-standalone",
      "release": "20261124",
      "asset": OfflineRuntimeWorkerProtocol.managedPythonAsset,
      "asset_id": OfflineRuntimeWorkerProtocol.managedPythonAssetID,
      "asset_size_bytes": OfflineRuntimeWorkerProtocol.managedPythonAssetSizeBytes,
      "asset_sha256": OfflineRuntimeWorkerProtocol.managedPythonAssetSHA256,
      "python_version": OfflineRuntimeWorkerProtocol.managedPythonVersion,
      "target": "macos-arm64",
      "gil_enabled": true,
      "verification": "sha256_verified_before_extraction",
    ]
    let provenanceURL = managedRoot.appendingPathComponent("PROVENANCE.json")
    let provenanceData = try JSONSerialization.data(withJSONObject: provenance)
    try provenanceData.write(to: provenanceURL)

    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.managedPythonExecutableURL(
        workerExecutableURL: workerURL
      ).standardizedFileURL.path,
      interpreter.standardizedFileURL.path,
      "The interpreter must resolve inside the XPC Service bundle, not the host app Resources"
    )
    XCTAssertTrue(
      OfflineRuntimeWorkerProtocol.managedPythonRuntimeIsValid(
        workerExecutableURL: workerURL
      )
    )

    let wrongArchitecture = Data([
      0xcf, 0xfa, 0xed, 0xfe, 0x07, 0x00, 0x00, 0x01,
    ] + Array(repeating: UInt8(0), count: 24))
    try wrongArchitecture.write(to: interpreter)
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.managedPythonBundleValidationFailure(
        workerExecutableURL: workerURL
      ),
      .interpreterArchitectureInvalid
    )
    XCTAssertFalse(
      OfflineRuntimeWorkerProtocol.managedPythonRuntimeIsValid(
        workerExecutableURL: workerURL
      ),
      "A non-arm64 CPython executable must fail readiness"
    )
    try arm64MachOHeader.write(to: interpreter)

    try wrongArchitecture.write(to: sharedLibrary)
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.managedPythonBundleValidationFailure(
        workerExecutableURL: workerURL
      ),
      .sharedLibraryArchitectureInvalid
    )
    XCTAssertFalse(
      OfflineRuntimeWorkerProtocol.managedPythonRuntimeIsValid(
        workerExecutableURL: workerURL
      ),
      "A non-arm64 CPython shared library must fail readiness"
    )
    try arm64MachOHeader.write(to: sharedLibrary)

    var tamperedProvenance = provenance
    tamperedProvenance["asset_sha256"] = String(repeating: "0", count: 64)
    try JSONSerialization.data(withJSONObject: tamperedProvenance).write(to: provenanceURL)
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.managedPythonBundleValidationFailure(
        workerExecutableURL: workerURL
      ),
      .provenanceValueMismatch
    )
    XCTAssertFalse(
      OfflineRuntimeWorkerProtocol.managedPythonRuntimeIsValid(
        workerExecutableURL: workerURL
      )
    )

    try JSONSerialization.data(withJSONObject: provenance).write(to: provenanceURL)
    let realInterpreter = interpreter.appendingPathExtension("real")
    try FileManager.default.moveItem(at: interpreter, to: realInterpreter)
    try FileManager.default.createSymbolicLink(
      at: interpreter,
      withDestinationURL: realInterpreter
    )
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.managedPythonBundleValidationFailure(
        workerExecutableURL: workerURL
      ),
      .interpreterInvalid
    )
    XCTAssertFalse(
      OfflineRuntimeWorkerProtocol.managedPythonRuntimeIsValid(
        workerExecutableURL: workerURL
      )
    )
  }

  func testOfflineRuntimeWorkerValidatesPinnedComfyUIManagedPython313Bundle() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }

    let appBundle = directory.appendingPathComponent("MyAgent.app", isDirectory: true)
    let appContents = appBundle.appendingPathComponent("Contents", isDirectory: true)
    let workerURL = appContents
      .appendingPathComponent("XPCServices", isDirectory: true)
      .appendingPathComponent("OfflineRuntimeService.xpc", isDirectory: true)
      .appendingPathComponent("Contents", isDirectory: true)
      .appendingPathComponent("MacOS", isDirectory: true)
      .appendingPathComponent("OfflineRuntimeWorker")
    try FileManager.default.createDirectory(
      at: workerURL.deletingLastPathComponent(),
      withIntermediateDirectories: true
    )
    try Data("worker".utf8).write(to: workerURL)
    try FileManager.default.setAttributes(
      [.posixPermissions: 0o755],
      ofItemAtPath: workerURL.path
    )

    let serviceContents = workerURL
      .deletingLastPathComponent()
      .deletingLastPathComponent()
    let managedRoot = serviceContents
      .appendingPathComponent("Resources", isDirectory: true)
      .appendingPathComponent("managed-cpython-3.13", isDirectory: true)
    let pythonRoot = managedRoot.appendingPathComponent("python", isDirectory: true)
    let binRoot = pythonRoot.appendingPathComponent("bin", isDirectory: true)
    let libRoot = pythonRoot.appendingPathComponent("lib", isDirectory: true)
    let standardLibrary = libRoot.appendingPathComponent("python3.13", isDirectory: true)
    try FileManager.default.createDirectory(
      at: standardLibrary,
      withIntermediateDirectories: true
    )
    try FileManager.default.createDirectory(
      at: binRoot,
      withIntermediateDirectories: true
    )

    let interpreter = binRoot.appendingPathComponent("python3.13")
    let sharedLibrary = libRoot.appendingPathComponent("libpython3.13.dylib")
    let license = standardLibrary.appendingPathComponent("LICENSE.txt")
    let arm64MachOHeader = Data([
      0xcf, 0xfa, 0xed, 0xfe, 0x0c, 0x00, 0x00, 0x01,
    ] + Array(repeating: UInt8(0), count: 24))
    try arm64MachOHeader.write(to: interpreter)
    try arm64MachOHeader.write(to: sharedLibrary)
    try Data("license".utf8).write(to: license)
    try FileManager.default.setAttributes(
      [.posixPermissions: 0o755],
      ofItemAtPath: interpreter.path
    )

    let provenance: [String: Any] = [
      "schema_version": 1,
      "upstream": "astral-sh/python-build-standalone",
      "release": "20261124",
      "asset": OfflineRuntimeWorkerProtocol.comfyUIManagedPythonAsset,
      "asset_id": OfflineRuntimeWorkerProtocol.comfyUIManagedPythonAssetID,
      "asset_size_bytes": OfflineRuntimeWorkerProtocol.comfyUIManagedPythonAssetSizeBytes,
      "asset_sha256": OfflineRuntimeWorkerProtocol.comfyUIManagedPythonAssetSHA256,
      "python_version": OfflineRuntimeWorkerProtocol.comfyUIManagedPythonVersion,
      "target": "macos-arm64",
      "gil_enabled": true,
      "verification": "sha256_verified_before_extraction",
    ]
    let provenanceURL = managedRoot.appendingPathComponent("PROVENANCE.json")
    try JSONSerialization.data(withJSONObject: provenance).write(to: provenanceURL)

    XCTAssertTrue(
      OfflineRuntimeWorkerProtocol.managedPythonRuntimeIsValid(
        workerExecutableURL: workerURL,
        pythonVersion: "3.13"
      )
    )
    XCTAssertTrue(
      OfflineRuntimeWorkerProtocol.isExpectedManagedPythonVersionOutput(
        Data("Python 3.13.18\n".utf8),
        pythonVersion: "3.13"
      )
    )

    var tamperedProvenance = provenance
    tamperedProvenance["asset_sha256"] = String(repeating: "0", count: 64)
    try JSONSerialization.data(withJSONObject: tamperedProvenance).write(to: provenanceURL)
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.managedPythonBundleValidationFailure(
        workerExecutableURL: workerURL,
        pythonVersion: "3.13"
      ),
      .provenanceValueMismatch
    )
  }

  func testOfflineRuntimeWorkerProbeRejectsExecutionAndUnexpectedFields() throws {
    let executablePayload = Data("""
    {
      "schema_version": 1,
      "worker": "managed-offline-runtime-worker",
      "protocol_version": 1,
      "worker_ready": true,
      "sandbox_enabled": true,
      "sandbox_inherited": true,
      "network_client_enabled": false,
      "execution_enabled": true
    }
    """.utf8)
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.decodeProbeResponse(executablePayload))

    let extraFieldPayload = Data("""
    {
      "schema_version": 1,
      "worker": "managed-offline-runtime-worker",
      "protocol_version": 1,
      "worker_ready": true,
      "sandbox_enabled": true,
      "sandbox_inherited": true,
      "network_client_enabled": false,
      "execution_enabled": false,
      "executable": "/bin/sh"
    }
    """.utf8)
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.decodeProbeResponse(extraFieldPayload))
  }


  private func makeOfflineRuntimeStageRequest(
    stageID: String = String(repeating: "a", count: 32),
    bundleFingerprint: String = String(repeating: "c", count: 64)
  ) throws -> Data {
    let payload: [String: Any] = [
      "schema_version": 1,
      "request_id": String(repeating: "b", count: 32),
      "command": "install_wheels",
      "stage_id": stageID,
      "bundle_fingerprint": bundleFingerprint,
      "runtime_id": "diffusers",
      "python_version": "3.14",
      "timeout_seconds": 300,
      "wheels": [[
        "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
        "size_bytes": 2048,
        "sha256": String(repeating: "e", count: 64),
      ]],
    ]
    return try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
  }

  private func makePrivateOfflineRuntimeStageRoot() throws -> URL {
    let root = FileManager.default.temporaryDirectory
      .appendingPathComponent("offline-runtime-stage-test-\(UUID().uuidString)", isDirectory: true)
    try FileManager.default.createDirectory(at: root, withIntermediateDirectories: true)
    try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: root.path)
    return root
  }

  func testOfflineRuntimeStageStoreCreatesAndVerifiesOwnedStage() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    let request = try makeOfflineRuntimeStageRequest()
    let store = OfflineRuntimeStageStore(containerURL: root)

    let response = try store.prepare(requestData: request)
    XCTAssertTrue(OfflineRuntimeWorkerProtocol.decodePreparedStageResponse(
      response,
      expectedStageID: String(repeating: "a", count: 32)
    ))
    XCTAssertTrue(store.verifiesOwnership(requestData: request))

    let stageURL = root
      .appendingPathComponent(OfflineRuntimeStageStore.stagingDirectoryName, isDirectory: true)
      .appendingPathComponent(String(repeating: "a", count: 32), isDirectory: true)
    let attributes = try FileManager.default.attributesOfItem(atPath: stageURL.path)
    XCTAssertEqual((attributes[.posixPermissions] as? NSNumber)?.intValue, 0o700)
  }

  func testOfflineRuntimeStageStoreRejectsDuplicateAndMismatchedOwner() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    let request = try makeOfflineRuntimeStageRequest()
    let store = OfflineRuntimeStageStore(containerURL: root)
    _ = try store.prepare(requestData: request)

    do {
      _ = try store.prepare(requestData: request)
      XCTFail("duplicate stage identifier must be rejected")
    } catch OfflineRuntimeStageStore.StoreError.stageAlreadyExists {
    }

    let changedRequest = try makeOfflineRuntimeStageRequest(
      bundleFingerprint: String(repeating: "d", count: 64)
    )
    XCTAssertFalse(store.verifiesOwnership(requestData: changedRequest))
    XCTAssertThrowsError(try store.discard(requestData: changedRequest))
    XCTAssertTrue(store.verifiesOwnership(requestData: request))
  }

  func testOfflineRuntimeStageStoreRejectsSymlinkedContainerAndStagingRoot() throws {
    let realRoot = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: realRoot) }
    let linkRoot = realRoot.deletingLastPathComponent()
      .appendingPathComponent("offline-runtime-stage-link-\(UUID().uuidString)")
    defer { try? FileManager.default.removeItem(at: linkRoot) }
    try FileManager.default.createSymbolicLink(
      at: linkRoot,
      withDestinationURL: realRoot
    )
    let request = try makeOfflineRuntimeStageRequest()
    XCTAssertThrowsError(try OfflineRuntimeStageStore(containerURL: linkRoot).prepare(
      requestData: request
    ))

    let anotherRoot = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: anotherRoot) }
    let outsideRoot = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: outsideRoot) }
    let stagingLink = anotherRoot.appendingPathComponent(
      OfflineRuntimeStageStore.stagingDirectoryName,
      isDirectory: true
    )
    try FileManager.default.createSymbolicLink(
      at: stagingLink,
      withDestinationURL: outsideRoot
    )
    XCTAssertThrowsError(try OfflineRuntimeStageStore(containerURL: anotherRoot).prepare(
      requestData: request
    ))
  }

  func testOfflineRuntimeStageStoreRejectsTamperedOwnerMarker() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    let request = try makeOfflineRuntimeStageRequest()
    let store = OfflineRuntimeStageStore(containerURL: root)
    _ = try store.prepare(requestData: request)

    let marker = root
      .appendingPathComponent(OfflineRuntimeStageStore.stagingDirectoryName, isDirectory: true)
      .appendingPathComponent(String(repeating: "a", count: 32), isDirectory: true)
      .appendingPathComponent(OfflineRuntimeStageStore.ownerMarkerName, isDirectory: false)
    try Data("tampered".utf8).write(to: marker, options: .atomic)
    XCTAssertFalse(store.verifiesOwnership(requestData: request))
  }

  func testOfflineRuntimeStageStoreRejectsInvalidRequestBeforeCreatingStageRoot() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    let invalid = Data("{\"schema_version\":1}".utf8)
    XCTAssertThrowsError(try OfflineRuntimeStageStore(containerURL: root).prepare(
      requestData: invalid
    ))
    XCTAssertFalse(FileManager.default.fileExists(
      atPath: root.appendingPathComponent(
        OfflineRuntimeStageStore.stagingDirectoryName
      ).path
    ))
  }


  func testOfflineRuntimeStageStoreDiscardsRecursivelyWithoutFollowingSymlinks() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    let outside = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: outside) }
    let request = try makeOfflineRuntimeStageRequest()
    let store = OfflineRuntimeStageStore(containerURL: root)
    _ = try store.prepare(requestData: request)

    let stage = root
      .appendingPathComponent(OfflineRuntimeStageStore.stagingDirectoryName, isDirectory: true)
      .appendingPathComponent(String(repeating: "a", count: 32), isDirectory: true)
    let nested = stage.appendingPathComponent("nested", isDirectory: true)
    try FileManager.default.createDirectory(at: nested, withIntermediateDirectories: true)
    try Data("inside".utf8).write(to: nested.appendingPathComponent("file.bin"))
    let outsideFile = outside.appendingPathComponent("preserve.bin")
    try Data("outside".utf8).write(to: outsideFile)
    try FileManager.default.createSymbolicLink(
      at: stage.appendingPathComponent("escape"),
      withDestinationURL: outside
    )

    let response = try store.discard(requestData: request)
    XCTAssertTrue(OfflineRuntimeWorkerProtocol.decodeDiscardedStageResponse(
      response,
      expectedStageID: String(repeating: "a", count: 32)
    ))
    XCTAssertFalse(FileManager.default.fileExists(atPath: stage.path))
    XCTAssertTrue(FileManager.default.fileExists(atPath: outsideFile.path))
  }

  func testOfflineRuntimeStageStoreEnforcesMaximumActiveStages() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    let store = OfflineRuntimeStageStore(containerURL: root)

    for index in 0..<OfflineRuntimeStageStore.maximumActiveStages {
      let stageID = String(format: "%032x", index + 1)
      _ = try store.prepare(requestData: makeOfflineRuntimeStageRequest(stageID: stageID))
    }

    let excessRequest = try makeOfflineRuntimeStageRequest(
      stageID: String(repeating: "f", count: 32)
    )
    XCTAssertThrowsError(try store.prepare(requestData: excessRequest))
  }


  func testOfflineRuntimeStageStoreFailedBoundedCleanupRetainsOwnerMarker() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    let request = try makeOfflineRuntimeStageRequest()
    let store = OfflineRuntimeStageStore(containerURL: root)
    _ = try store.prepare(requestData: request)

    var current = root
      .appendingPathComponent(OfflineRuntimeStageStore.stagingDirectoryName, isDirectory: true)
      .appendingPathComponent(String(repeating: "a", count: 32), isDirectory: true)
    for index in 0..<(OfflineRuntimeStageStore.maximumRemovalDepth + 2) {
      current.appendPathComponent("depth-\(index)", isDirectory: true)
      try FileManager.default.createDirectory(at: current, withIntermediateDirectories: true)
    }

    XCTAssertThrowsError(try store.discard(requestData: request))
    XCTAssertTrue(store.verifiesOwnership(requestData: request))
  }


  func testOfflineRuntimeStageStoreContainerValidationRejectsSymlinkAndWritableRoot() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    XCTAssertTrue(OfflineRuntimeStageStore.isSafeContainer(root))

    let link = root.deletingLastPathComponent()
      .appendingPathComponent("offline-runtime-root-link-\(UUID().uuidString)")
    defer { try? FileManager.default.removeItem(at: link) }
    try FileManager.default.createSymbolicLink(at: link, withDestinationURL: root)
    XCTAssertFalse(OfflineRuntimeStageStore.isSafeContainer(link))

    try FileManager.default.setAttributes(
      [.posixPermissions: 0o777],
      ofItemAtPath: root.path
    )
    XCTAssertFalse(OfflineRuntimeStageStore.isSafeContainer(root))
    try FileManager.default.setAttributes(
      [.posixPermissions: 0o500],
      ofItemAtPath: root.path
    )
    XCTAssertFalse(OfflineRuntimeStageStore.isSafeContainer(root))
  }


  private func makeOfflineRuntimeWheelTransferRequest(
    stageID: String = String(repeating: "a", count: 32),
    bytes: Data = Data("abc".utf8),
    sha256: String = "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
  ) throws -> Data {
    let payload: [String: Any] = [
      "schema_version": 1,
      "request_id": String(repeating: "b", count: 32),
      "command": "install_wheels",
      "stage_id": stageID,
      "bundle_fingerprint": String(repeating: "c", count: 64),
      "runtime_id": "diffusers",
      "python_version": "3.14",
      "timeout_seconds": 300,
      "wheels": [[
        "filename": "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
        "size_bytes": bytes.count,
        "sha256": sha256,
      ]],
    ]
    return try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
  }

  func testOfflineRuntimeStageStoreWritesSequentialWheelChunksAndVerifiesDigest() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    let request = try makeOfflineRuntimeWheelTransferRequest()
    let store = OfflineRuntimeStageStore(containerURL: root)
    _ = try store.prepare(requestData: request)
    let filename = "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl"

    let first = try store.writeWheelChunk(
      requestData: request,
      filename: filename,
      offset: 0,
      chunk: Data("a".utf8),
      isFinalChunk: false
    )
    XCTAssertTrue(OfflineRuntimeWorkerProtocol.decodeWheelChunkResponse(
      first,
      expectedStageID: String(repeating: "a", count: 32),
      expectedFilename: filename,
      expectedNextOffset: 1,
      expectedComplete: false
    ))

    let final = try store.writeWheelChunk(
      requestData: request,
      filename: filename,
      offset: 1,
      chunk: Data("bc".utf8),
      isFinalChunk: true
    )
    XCTAssertTrue(OfflineRuntimeWorkerProtocol.decodeWheelChunkResponse(
      final,
      expectedStageID: String(repeating: "a", count: 32),
      expectedFilename: filename,
      expectedNextOffset: 3,
      expectedComplete: true
    ))
    let wheelURL = root
      .appendingPathComponent(OfflineRuntimeStageStore.stagingDirectoryName, isDirectory: true)
      .appendingPathComponent(String(repeating: "a", count: 32), isDirectory: true)
      .appendingPathComponent(filename)
    let wheelAttributes = try FileManager.default.attributesOfItem(atPath: wheelURL.path)
    XCTAssertEqual((wheelAttributes[.posixPermissions] as? NSNumber)?.intValue, 0o600)
    let verified = try XCTUnwrap(store.verifyComplete(requestData: request))
    XCTAssertTrue(OfflineRuntimeWorkerProtocol.decodeVerifiedStageResponse(
      verified,
      expectedStageID: String(repeating: "a", count: 32)
    ))
  }


  func testOfflineRuntimeStageStoreEnforcesDurableWorkerCommandSequence() throws {
    let container = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: container) }
    let temporaryDirectory = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: temporaryDirectory) }
    let ownerRequestData = try makeOfflineRuntimeWheelTransferRequest()
    let ownerRequest = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.decodeRequest(ownerRequestData)
    )
    let store = OfflineRuntimeStageStore(containerURL: container)
    _ = try store.prepare(requestData: ownerRequestData)
    let filename = ownerRequest.wheels[0].filename
    _ = try store.writeWheelChunk(
      requestData: ownerRequestData,
      filename: filename,
      offset: 0,
      chunk: Data("abc".utf8),
      isFinalChunk: true
    )
    _ = try store.prepareWorkerWorkspace(
      requestData: ownerRequestData,
      temporaryDirectory: temporaryDirectory
    )

    func commandRequest(_ command: String) throws -> Data {
      let payload: [String: Any] = [
        "schema_version": ownerRequest.schemaVersion,
        "request_id": ownerRequest.requestID,
        "command": command,
        "stage_id": ownerRequest.stageID,
        "bundle_fingerprint": ownerRequest.bundleFingerprint,
        "timeout_seconds": ownerRequest.timeoutSeconds,
        "wheels": command == "install_wheels"
          ? ownerRequest.wheels.map { [
            "filename": $0.filename,
            "size_bytes": $0.sizeBytes,
            "sha256": $0.sha256,
          ] }
          : [],
      ]
      return try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    }

    let createRequest = try commandRequest("create_environment")
    let installRequest = ownerRequestData
    let validateRequest = try commandRequest("validate_environment")

    XCTAssertThrowsError(try store.beginWorkerCommand(
      requestData: installRequest,
      temporaryDirectory: temporaryDirectory
    ))
    _ = try store.beginWorkerCommand(
      requestData: createRequest,
      temporaryDirectory: temporaryDirectory
    )
    XCTAssertThrowsError(try store.discardWorkerWorkspace(
      requestData: ownerRequestData,
      temporaryDirectory: temporaryDirectory
    ))
    XCTAssertThrowsError(try store.beginWorkerCommand(
      requestData: createRequest,
      temporaryDirectory: temporaryDirectory
    ))
    try store.finishWorkerCommand(
      requestData: createRequest,
      succeeded: true,
      temporaryDirectory: temporaryDirectory
    )

    _ = try store.beginWorkerCommand(
      requestData: installRequest,
      temporaryDirectory: temporaryDirectory
    )
    try store.finishWorkerCommand(
      requestData: installRequest,
      succeeded: true,
      temporaryDirectory: temporaryDirectory
    )

    _ = try store.beginWorkerCommand(
      requestData: validateRequest,
      temporaryDirectory: temporaryDirectory
    )
    try store.finishWorkerCommand(
      requestData: validateRequest,
      succeeded: true,
      temporaryDirectory: temporaryDirectory
    )
    XCTAssertThrowsError(try store.beginWorkerCommand(
      requestData: validateRequest,
      temporaryDirectory: temporaryDirectory
    ))

    let stateURL = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.workerWorkspaceURL(
        stageID: ownerRequest.stageID,
        temporaryDirectory: temporaryDirectory
      )
    ).appendingPathComponent(OfflineRuntimeStageStore.workerExecutionStateName)
    XCTAssertEqual(try String(contentsOf: stateURL, encoding: .utf8), "V")
    try store.discardWorkerWorkspace(
      requestData: ownerRequestData,
      temporaryDirectory: temporaryDirectory
    )
  }

  func testOfflineRuntimeStageStoreMakesFailedWorkerCommandTerminal() throws {
    let container = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: container) }
    let temporaryDirectory = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: temporaryDirectory) }
    let ownerRequestData = try makeOfflineRuntimeWheelTransferRequest()
    let ownerRequest = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.decodeRequest(ownerRequestData)
    )
    let store = OfflineRuntimeStageStore(containerURL: container)
    _ = try store.prepare(requestData: ownerRequestData)
    _ = try store.writeWheelChunk(
      requestData: ownerRequestData,
      filename: ownerRequest.wheels[0].filename,
      offset: 0,
      chunk: Data("abc".utf8),
      isFinalChunk: true
    )
    _ = try store.prepareWorkerWorkspace(
      requestData: ownerRequestData,
      temporaryDirectory: temporaryDirectory
    )
    let createPayload: [String: Any] = [
      "schema_version": ownerRequest.schemaVersion,
      "request_id": ownerRequest.requestID,
      "command": "create_environment",
      "stage_id": ownerRequest.stageID,
      "bundle_fingerprint": ownerRequest.bundleFingerprint,
      "timeout_seconds": ownerRequest.timeoutSeconds,
      "wheels": [],
    ]
    let createRequest = try JSONSerialization.data(
      withJSONObject: createPayload,
      options: [.sortedKeys]
    )
    _ = try store.beginWorkerCommand(
      requestData: createRequest,
      temporaryDirectory: temporaryDirectory
    )
    try store.finishWorkerCommand(
      requestData: createRequest,
      succeeded: false,
      temporaryDirectory: temporaryDirectory
    )
    XCTAssertThrowsError(try store.beginWorkerCommand(
      requestData: ownerRequestData,
      temporaryDirectory: temporaryDirectory
    ))
  }

  func testOfflineRuntimeWorkerExecutionResponseIsBoundToRequest() throws {
    let stageID = String(repeating: "a", count: 32)
    let request = try makeWorkerCommandRequest(
      command: "create_environment",
      stageID: stageID
    )
    let response = OfflineRuntimeWorkerProtocol.Response(
      schemaVersion: 1,
      requestID: request.requestID,
      worker: OfflineRuntimeWorkerProtocol.identity,
      command: request.command,
      status: .succeeded,
      errorCode: nil,
      elapsedMilliseconds: 12
    )
    let data = try XCTUnwrap(OfflineRuntimeWorkerProtocol.encodeResponse(response))
    XCTAssertNotNil(OfflineRuntimeWorkerProtocol.decodeExecutionResponse(
      data,
      expectedRequest: request
    ))

    let workerFailure = OfflineRuntimeWorkerProtocol.Response(
      schemaVersion: 1,
      requestID: request.requestID,
      worker: OfflineRuntimeWorkerProtocol.identity,
      command: request.command,
      status: .failed,
      errorCode: "worker_process_timed_out",
      elapsedMilliseconds: 0
    )
    let workerFailureData = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.encodeResponse(workerFailure)
    )
    let decodedFailure = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.decodeExecutionResponse(
        workerFailureData,
        expectedRequest: request
      )
    )
    XCTAssertEqual(decodedFailure.status, .failed)
    XCTAssertEqual(decodedFailure.errorCode, "worker_process_timed_out")

    let mismatched = OfflineRuntimeWorkerProtocol.Response(
      schemaVersion: 1,
      requestID: String(repeating: "b", count: 32),
      worker: OfflineRuntimeWorkerProtocol.identity,
      command: request.command,
      status: .succeeded,
      errorCode: nil,
      elapsedMilliseconds: 12
    )
    let mismatchedData = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.encodeResponse(mismatched)
    )
    XCTAssertNil(OfflineRuntimeWorkerProtocol.decodeExecutionResponse(
      mismatchedData,
      expectedRequest: request
    ))
  }

  func testOfflineRuntimeWorkerInputReaderAcceptsEOFAfterCompletePayload() {
    let first = Data("{\"schema_version\":1,".utf8)
    let second = Data("\"command\":\"create_environment\"}".utf8)
    var chunks: [Data?] = [first, second, nil]
    let result = OfflineRuntimeWorkerProtocol.collectBoundedRequestInput {
      chunks.removeFirst()
    }
    XCTAssertEqual(result, first + second)
  }

  func testOfflineRuntimeWorkerInputReaderRejectsEmptyAndOversizedInput() {
    var emptyChunks: [Data?] = [nil]
    XCTAssertNil(
      OfflineRuntimeWorkerProtocol.collectBoundedRequestInput {
        emptyChunks.removeFirst()
      }
    )

    var oversizedChunks: [Data?] = [
      Data(repeating: 0x41, count: OfflineRuntimeWorkerProtocol.maximumRequestBytes + 1),
      nil,
    ]
    XCTAssertNil(
      OfflineRuntimeWorkerProtocol.collectBoundedRequestInput {
        oversizedChunks.removeFirst()
      }
    )
  }

  func testOfflineRuntimeWorkerProcessExitCodesMapToSafeFailureCategories() {
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.workerProcessExitFailureCode(64),
      "worker_execution_request_invalid"
    )
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.workerProcessExitFailureCode(78),
      "worker_entitlement_probe_unavailable"
    )
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.workerProcessExitFailureCode(1),
      "worker_process_nonzero_exit"
    )
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.workerProcessExitFailureCode(255),
      "worker_process_nonzero_exit"
    )
  }

  func testOfflineRuntimeWorkerExecutionPreflightFailuresAreSpecificAndFailClosed() {
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.executionPreflightFailureCode(
        sandboxEnabled: false,
        sandboxInherited: true,
        networkClientEnabled: false,
        trustedServiceParent: true
      ),
      "worker_sandbox_disabled"
    )
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.executionPreflightFailureCode(
        sandboxEnabled: true,
        sandboxInherited: false,
        networkClientEnabled: false,
        trustedServiceParent: true
      ),
      "worker_sandbox_inheritance_disabled"
    )
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.executionPreflightFailureCode(
        sandboxEnabled: true,
        sandboxInherited: true,
        networkClientEnabled: true,
        trustedServiceParent: true
      ),
      "worker_network_client_enabled"
    )
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.executionPreflightFailureCode(
        sandboxEnabled: true,
        sandboxInherited: true,
        networkClientEnabled: false,
        trustedServiceParent: false
      ),
      "worker_service_parent_invalid"
    )
    XCTAssertNil(
      OfflineRuntimeWorkerProtocol.executionPreflightFailureCode(
        sandboxEnabled: true,
        sandboxInherited: true,
        networkClientEnabled: false,
        trustedServiceParent: true
      )
    )
  }

  func testOfflineRuntimeStageStoreCopiesVerifiedWheelsToPrivateWorkerWorkspace() throws {
    let container = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: container) }
    let temporaryDirectory = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: temporaryDirectory) }
    let request = try makeOfflineRuntimeWheelTransferRequest()
    let store = OfflineRuntimeStageStore(containerURL: container)
    _ = try store.prepare(requestData: request)
    let filename = "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl"
    _ = try store.writeWheelChunk(
      requestData: request,
      filename: filename,
      offset: 0,
      chunk: Data("abc".utf8),
      isFinalChunk: true
    )
    XCTAssertNotNil(store.verifyComplete(requestData: request))

    let workspace = try store.prepareWorkerWorkspace(
      requestData: request,
      temporaryDirectory: temporaryDirectory
    )
    let expectedWorkspace = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.workerWorkspaceURL(
        stageID: String(repeating: "a", count: 32),
        temporaryDirectory: temporaryDirectory
      )
    )
    XCTAssertEqual(workspace, expectedWorkspace)

    for directory in [
      workspace,
      workspace.appendingPathComponent("wheels", isDirectory: true),
      workspace.appendingPathComponent("tmp", isDirectory: true),
      workspace.appendingPathComponent("home", isDirectory: true),
    ] {
      let attributes = try FileManager.default.attributesOfItem(atPath: directory.path)
      XCTAssertEqual((attributes[.posixPermissions] as? NSNumber)?.intValue, 0o700)
    }

    let copiedWheel = workspace.appendingPathComponent("wheels", isDirectory: true)
      .appendingPathComponent(filename)
    XCTAssertEqual(try Data(contentsOf: copiedWheel), Data("abc".utf8))
    let wheelAttributes = try FileManager.default.attributesOfItem(atPath: copiedWheel.path)
    XCTAssertEqual((wheelAttributes[.posixPermissions] as? NSNumber)?.intValue, 0o600)
    let marker = workspace.appendingPathComponent(
      OfflineRuntimeStageStore.workerWorkspaceOwnerMarkerName
    )
    XCTAssertEqual(try Data(contentsOf: marker), request)
    let markerAttributes = try FileManager.default.attributesOfItem(atPath: marker.path)
    XCTAssertEqual((markerAttributes[.posixPermissions] as? NSNumber)?.intValue, 0o600)
    XCTAssertTrue(store.verifiesOwnership(requestData: request))

    try store.discardWorkerWorkspace(
      requestData: request,
      temporaryDirectory: temporaryDirectory
    )
    XCTAssertFalse(FileManager.default.fileExists(atPath: workspace.path))
    XCTAssertTrue(store.verifiesOwnership(requestData: request))
  }

  func testOfflineRuntimeStageStoreRetainsWorkerWorkspaceOnOwnerMarkerMismatch() throws {
    let container = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: container) }
    let temporaryDirectory = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: temporaryDirectory) }
    let request = try makeOfflineRuntimeWheelTransferRequest()
    let store = OfflineRuntimeStageStore(containerURL: container)
    _ = try store.prepare(requestData: request)
    let filename = "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl"
    _ = try store.writeWheelChunk(
      requestData: request,
      filename: filename,
      offset: 0,
      chunk: Data("abc".utf8),
      isFinalChunk: true
    )
    let workspace = try store.prepareWorkerWorkspace(
      requestData: request,
      temporaryDirectory: temporaryDirectory
    )
    let marker = workspace.appendingPathComponent(
      OfflineRuntimeStageStore.workerWorkspaceOwnerMarkerName
    )
    try Data("tampered".utf8).write(to: marker, options: .atomic)

    XCTAssertThrowsError(try store.discardWorkerWorkspace(
      requestData: request,
      temporaryDirectory: temporaryDirectory
    ))
    XCTAssertTrue(FileManager.default.fileExists(atPath: workspace.path))
  }

  func testOfflineRuntimeStageStoreRejectsSymlinkedWorkerWorkspaceRoot() throws {
    let container = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: container) }
    let temporaryDirectory = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: temporaryDirectory) }
    let outside = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: outside) }
    let request = try makeOfflineRuntimeWheelTransferRequest()
    let store = OfflineRuntimeStageStore(containerURL: container)
    _ = try store.prepare(requestData: request)
    let filename = "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl"
    _ = try store.writeWheelChunk(
      requestData: request,
      filename: filename,
      offset: 0,
      chunk: Data("abc".utf8),
      isFinalChunk: true
    )

    let workspaceRoot = temporaryDirectory.appendingPathComponent(
      OfflineRuntimeStageStore.workerWorkspaceDirectoryName,
      isDirectory: true
    )
    try FileManager.default.createSymbolicLink(
      at: workspaceRoot,
      withDestinationURL: outside
    )
    XCTAssertThrowsError(try store.prepareWorkerWorkspace(
      requestData: request,
      temporaryDirectory: temporaryDirectory
    ))
    XCTAssertNotNil(store.verifyComplete(requestData: request))
    XCTAssertEqual(try FileManager.default.contentsOfDirectory(atPath: outside.path), [])
  }

  func testOfflineRuntimeStageStoreRejectsOutOfOrderAndWrongDigestWheelChunks() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    let request = try makeOfflineRuntimeWheelTransferRequest()
    let store = OfflineRuntimeStageStore(containerURL: root)
    _ = try store.prepare(requestData: request)
    let filename = "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl"

    XCTAssertThrowsError(try store.writeWheelChunk(
      requestData: request,
      filename: filename,
      offset: 1,
      chunk: Data("bc".utf8),
      isFinalChunk: true
    ))
    XCTAssertThrowsError(try store.writeWheelChunk(
      requestData: request,
      filename: filename,
      offset: 0,
      chunk: Data("abd".utf8),
      isFinalChunk: true
    ))
    XCTAssertNil(store.verifyComplete(requestData: request))
  }

  func testOfflineRuntimeStageStoreRejectsUnexpectedFilesAndWheelSymlinks() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    let request = try makeOfflineRuntimeWheelTransferRequest()
    let store = OfflineRuntimeStageStore(containerURL: root)
    _ = try store.prepare(requestData: request)
    let stage = root
      .appendingPathComponent(OfflineRuntimeStageStore.stagingDirectoryName, isDirectory: true)
      .appendingPathComponent(String(repeating: "a", count: 32), isDirectory: true)
    let filename = "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl"
    let outside = root.appendingPathComponent("outside.whl")
    try Data("abc".utf8).write(to: outside)
    try FileManager.default.createSymbolicLink(
      at: stage.appendingPathComponent(filename),
      withDestinationURL: outside
    )
    XCTAssertThrowsError(try store.writeWheelChunk(
      requestData: request,
      filename: filename,
      offset: 0,
      chunk: Data("abc".utf8),
      isFinalChunk: true
    ))
    XCTAssertNil(store.verifyComplete(requestData: request))

    let cleanRequest = try makeOfflineRuntimeWheelTransferRequest(
      stageID: String(repeating: "d", count: 32)
    )
    _ = try store.prepare(requestData: cleanRequest)
    _ = try store.writeWheelChunk(
      requestData: cleanRequest,
      filename: filename,
      offset: 0,
      chunk: Data("abc".utf8),
      isFinalChunk: true
    )
    let cleanStage = root
      .appendingPathComponent(OfflineRuntimeStageStore.stagingDirectoryName, isDirectory: true)
      .appendingPathComponent(String(repeating: "d", count: 32), isDirectory: true)
    try Data("extra".utf8).write(to: cleanStage.appendingPathComponent("extra.bin"))
    XCTAssertNil(store.verifyComplete(requestData: cleanRequest))
  }

  func testOfflineRuntimeStageStoreRejectsOversizedWheelChunk() throws {
    let root = try makePrivateOfflineRuntimeStageRoot()
    defer { try? FileManager.default.removeItem(at: root) }
    let request = try makeOfflineRuntimeWheelTransferRequest()
    let store = OfflineRuntimeStageStore(containerURL: root)
    _ = try store.prepare(requestData: request)
    XCTAssertThrowsError(try store.writeWheelChunk(
      requestData: request,
      filename: "torch-2.0-cp314-cp314-macosx_11_0_arm64.whl",
      offset: 0,
      chunk: Data(repeating: 0, count: OfflineRuntimeWorkerProtocol.maximumChunkBytes + 1),
      isFinalChunk: true
    ))
  }


  private func makeOfflineRuntimeValidateRequest(from installRequestData: Data) throws -> Data {
    guard var payload = try JSONSerialization.jsonObject(
      with: installRequestData
    ) as? [String: Any] else {
      throw NSError(domain: "OfflineRuntimeTests", code: 1)
    }
    payload["command"] = "validate_environment"
    payload["wheels"] = []
    return try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
  }

  private func makeOfflineRuntimeWorkerOutputWorkspace(
    installRequestData: Data,
    temporaryDirectory: URL
  ) throws -> URL {
    let workspaceRoot = temporaryDirectory.appendingPathComponent(
      OfflineRuntimeStageStore.workerWorkspaceDirectoryName,
      isDirectory: true
    )
    try FileManager.default.createDirectory(at: workspaceRoot, withIntermediateDirectories: true)
    try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: workspaceRoot.path)
    let request = try XCTUnwrap(OfflineRuntimeWorkerProtocol.decodeRequest(installRequestData))
    let workspace = workspaceRoot.appendingPathComponent(request.stageID, isDirectory: true)
    try FileManager.default.createDirectory(at: workspace, withIntermediateDirectories: true)
    try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: workspace.path)
    let owner = workspace.appendingPathComponent(
      OfflineRuntimeStageStore.workerWorkspaceOwnerMarkerName
    )
    try installRequestData.write(to: owner)
    try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: owner.path)
    let state = workspace.appendingPathComponent(
      OfflineRuntimeStageStore.workerExecutionStateName
    )
    try Data([0x56]).write(to: state)
    try FileManager.default.setAttributes([.posixPermissions: 0o600], ofItemAtPath: state.path)
    let runtime = workspace.appendingPathComponent("runtime", isDirectory: true)
    let venv = runtime.appendingPathComponent("venv", isDirectory: true)
    try FileManager.default.createDirectory(at: venv, withIntermediateDirectories: true)
    for directory in [runtime, venv] {
      try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: directory.path)
    }
    return venv
  }

  func testOfflineRuntimeWorkerOutputManifestAndBoundedChunkRead() throws {
    let container = try makePrivateOfflineRuntimeStageRoot()
    let temporaryDirectory = try makePrivateOfflineRuntimeStageRoot()
    defer {
      try? FileManager.default.removeItem(at: container)
      try? FileManager.default.removeItem(at: temporaryDirectory)
    }
    let installRequest = try makeOfflineRuntimeStageRequest()
    let venv = try makeOfflineRuntimeWorkerOutputWorkspace(
      installRequestData: installRequest,
      temporaryDirectory: temporaryDirectory
    )
    let sample = venv.appendingPathComponent("bin/python")
    try FileManager.default.createDirectory(
      at: sample.deletingLastPathComponent(),
      withIntermediateDirectories: true
    )
    try FileManager.default.setAttributes(
      [.posixPermissions: 0o700],
      ofItemAtPath: sample.deletingLastPathComponent().path
    )
    try Data("python-runtime".utf8).write(to: sample)
    try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: sample.path)

    let validateRequest = try makeOfflineRuntimeValidateRequest(from: installRequest)
    let request = try XCTUnwrap(OfflineRuntimeWorkerProtocol.decodeRequest(validateRequest))
    let store = OfflineRuntimeStageStore(containerURL: container)
    let manifest = try store.runtimeOutputManifest(
      requestData: validateRequest,
      temporaryDirectory: temporaryDirectory
    )
    XCTAssertTrue(OfflineRuntimeWorkerProtocol.decodeRuntimeOutputManifest(
      manifest,
      expectedRequest: request
    ))
    let payload = try XCTUnwrap(
      JSONSerialization.jsonObject(with: manifest) as? [String: Any]
    )
    let entries = try XCTUnwrap(payload["entries"] as? [[String: Any]])
    let fileEntry = try XCTUnwrap(entries.first { $0["path"] as? String == "bin/python" })
    XCTAssertEqual(fileEntry["type"] as? String, "file")
    XCTAssertEqual((fileEntry["mode"] as? NSNumber)?.intValue, 0o700)
    XCTAssertEqual(
      fileEntry["sha256"] as? String,
      "1c8d40a759cd016bafb39c3324afed79b90f23e50485b729aea11d8cca2712e7"
    )
    let chunk = try store.readRuntimeOutputChunk(
      requestData: validateRequest,
      relativePath: "bin/python",
      offset: 0,
      length: 6,
      temporaryDirectory: temporaryDirectory
    )
    XCTAssertEqual(String(data: chunk, encoding: .utf8), "python")
  }

  func testOfflineRuntimeWorkerOutputInventoryRejectsSymlinksAndHardlinks() throws {
    let container = try makePrivateOfflineRuntimeStageRoot()
    let temporaryDirectory = try makePrivateOfflineRuntimeStageRoot()
    defer {
      try? FileManager.default.removeItem(at: container)
      try? FileManager.default.removeItem(at: temporaryDirectory)
    }
    let installRequest = try makeOfflineRuntimeStageRequest()
    let venv = try makeOfflineRuntimeWorkerOutputWorkspace(
      installRequestData: installRequest,
      temporaryDirectory: temporaryDirectory
    )
    let outside = temporaryDirectory.appendingPathComponent("outside.bin")
    try Data("unsafe".utf8).write(to: outside)
    try FileManager.default.createSymbolicLink(
      at: venv.appendingPathComponent("linked"),
      withDestinationURL: outside
    )
    let validateRequest = try makeOfflineRuntimeValidateRequest(from: installRequest)
    let store = OfflineRuntimeStageStore(containerURL: container)
    XCTAssertThrowsError(try store.runtimeOutputManifest(
      requestData: validateRequest,
      temporaryDirectory: temporaryDirectory
    ))

    try FileManager.default.removeItem(at: venv.appendingPathComponent("linked"))
    let first = venv.appendingPathComponent("first.bin")
    let second = venv.appendingPathComponent("second.bin")
    try Data("hardlink".utf8).write(to: first)
    try FileManager.default.linkItem(at: first, to: second)
    XCTAssertThrowsError(try store.runtimeOutputManifest(
      requestData: validateRequest,
      temporaryDirectory: temporaryDirectory
    ))
  }


  func testOfflineRuntimeWorkerOutputManifestDecoderRejectsTraversalAndUnexpectedFields() throws {
    let installRequest = try makeOfflineRuntimeStageRequest()
    let validateData = try makeOfflineRuntimeValidateRequest(from: installRequest)
    let request = try XCTUnwrap(OfflineRuntimeWorkerProtocol.decodeRequest(validateData))
    let entry: [String: Any] = [
      "path": "lib/sample.py",
      "type": "file",
      "mode": 0o755,
      "size_bytes": 3,
      "sha256": "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad",
    ]
    let directory: [String: Any] = [
      "path": "lib",
      "type": "directory",
      "mode": 0o700,
      "size_bytes": 0,
      "sha256": "",
    ]
    var payload: [String: Any] = [
      "schema_version": OfflineRuntimeWorkerProtocol.runtimeOutputManifestVersion,
      "request_id": request.requestID,
      "stage_id": request.stageID,
      "bundle_fingerprint": request.bundleFingerprint,
      "entries": [directory, entry],
      "total_bytes": 3,
    ]
    let valid = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    XCTAssertTrue(OfflineRuntimeWorkerProtocol.decodeRuntimeOutputManifest(
      valid,
      expectedRequest: request
    ))

    var traversal = entry
    traversal["path"] = "../outside.py"
    payload["entries"] = [directory, traversal]
    let traversalData = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.decodeRuntimeOutputManifest(
      traversalData,
      expectedRequest: request
    ))

    payload["entries"] = [entry]
    let missingParent = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.decodeRuntimeOutputManifest(
      missingParent,
      expectedRequest: request
    ))

    payload["entries"] = [directory, entry]
    payload["unexpected"] = true
    let extraField = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.decodeRuntimeOutputManifest(
      extraField,
      expectedRequest: request
    ))

    payload.removeValue(forKey: "unexpected")
    var missingMode = entry
    missingMode.removeValue(forKey: "mode")
    payload["entries"] = [directory, missingMode]
    let missingModeData = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.decodeRuntimeOutputManifest(
      missingModeData,
      expectedRequest: request
    ))

    var writableMode = entry
    writableMode["mode"] = 0o777
    payload["entries"] = [directory, writableMode]
    let writableModeData = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    XCTAssertFalse(OfflineRuntimeWorkerProtocol.decodeRuntimeOutputManifest(
      writableModeData,
      expectedRequest: request
    ))
  }

  func testOfflineRuntimeSHA256KnownVectorsAndStreamingUpdates() {
    var empty = OfflineRuntimeSHA256()
    XCTAssertEqual(
      empty.finalize(),
      "e3b0c44298fc1c149afbf4c8996fb92427ae41e4649b934ca495991b7852b855"
    )
    var oneShot = OfflineRuntimeSHA256()
    oneShot.update(Data("abc".utf8))
    XCTAssertEqual(
      oneShot.finalize(),
      "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
    var streamed = OfflineRuntimeSHA256()
    streamed.update(Data("a".utf8))
    streamed.update(Data("bc".utf8))
    XCTAssertEqual(
      streamed.finalize(),
      "ba7816bf8f01cfea414140de5dae2223b00361a396177a9cb410ff61f20015ad"
    )
  }


  func testOfflineRuntimeRelayHeaderLengthUsesBoundedBigEndianPrefix() {
    XCTAssertEqual(AppDelegate.offlineRuntimeRelayHeaderLength(prefix: Data([0, 0, 0, 1])), 1)
    XCTAssertEqual(
      AppDelegate.offlineRuntimeRelayHeaderLength(prefix: Data([0, 1, 0, 0])),
      65_536
    )
    XCTAssertNil(AppDelegate.offlineRuntimeRelayHeaderLength(prefix: Data([0, 0, 0])))
    XCTAssertNil(AppDelegate.offlineRuntimeRelayHeaderLength(prefix: Data([0, 0, 0, 0])))
    XCTAssertNil(AppDelegate.offlineRuntimeRelayHeaderLength(prefix: Data([0, 1, 0, 1])))
  }

  func testOfflineRuntimeRelayInputBoundsAreCommandSpecificAndExactAtEOF() {
    XCTAssertTrue(AppDelegate.isOfflineRuntimeRelayInputWithinLimits(
      payloadBytes: 2 * 1024 * 1024 * 1024,
      expectedPayloadBytes: 2 * 1024 * 1024 * 1024,
      command: "--transfer-wheelhouse"
    ))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeRelayInputWithinLimits(
      payloadBytes: 1,
      expectedPayloadBytes: 0,
      command: "--collect-runtime-output"
    ))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeRelayInputWithinLimits(
      payloadBytes: 2,
      expectedPayloadBytes: 1,
      command: "--transfer-wheelhouse"
    ))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeRelayInputWithinLimits(
      payloadBytes: 1,
      expectedPayloadBytes: AppDelegate.offlineRuntimeRelayMaximumInputBytes + 1,
      command: "--transfer-wheelhouse"
    ))
  }



  func testOfflineRuntimeHelperStreamFramingUsesBoundedBigEndianLengths() {
    XCTAssertEqual(
      OfflineRuntimeStreamProtocol.headerLength(
        prefix: Data([0, 0, 1, 0]),
        maximum: OfflineRuntimeStreamProtocol.maximumInputHeaderBytes
      ),
      256
    )
    XCTAssertNil(OfflineRuntimeStreamProtocol.headerLength(
      prefix: Data([0, 0, 0]),
      maximum: OfflineRuntimeStreamProtocol.maximumInputHeaderBytes
    ))
    XCTAssertNil(OfflineRuntimeStreamProtocol.headerLength(
      prefix: Data([0, 1, 0, 1]),
      maximum: OfflineRuntimeStreamProtocol.maximumInputHeaderBytes
    ))
    XCTAssertEqual(
      OfflineRuntimeStreamProtocol.headerPrefix(
        length: 256,
        maximum: OfflineRuntimeStreamProtocol.maximumOutputHeaderBytes
      ),
      Data([0, 0, 1, 0])
    )
    XCTAssertNil(OfflineRuntimeStreamProtocol.headerPrefix(
      length: OfflineRuntimeStreamProtocol.maximumOutputHeaderBytes + 1,
      maximum: OfflineRuntimeStreamProtocol.maximumOutputHeaderBytes
    ))
  }

  func testOfflineRuntimeHelperStreamWheelPayloadUsesExactDeclaredInventory() throws {
    let payload: [String: Any] = [
      "schema_version": 1,
      "request_id": String(repeating: "a", count: 32),
      "command": "install_wheels",
      "stage_id": String(repeating: "b", count: 32),
      "bundle_fingerprint": String(repeating: "c", count: 64),
      "runtime_id": "diffusers",
      "python_version": "3.14",
      "timeout_seconds": 300,
      "wheels": [
        [
          "filename": "alpha-1.0-py3-none-any.whl",
          "size_bytes": 17,
          "sha256": String(repeating: "d", count: 64),
        ],
        [
          "filename": "beta-1.0-py3-none-any.whl",
          "size_bytes": 29,
          "sha256": String(repeating: "e", count: 64),
        ],
      ],
    ]
    let data = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    let request = try XCTUnwrap(OfflineRuntimeWorkerProtocol.decodeRequest(data))
    XCTAssertEqual(
      OfflineRuntimeStreamProtocol.expectedWheelPayloadBytes(request: request),
      46
    )
    let noWheelPayload: [String: Any] = [
      "schema_version": 1,
      "request_id": String(repeating: "a", count: 32),
      "command": "validate_environment",
      "stage_id": String(repeating: "b", count: 32),
      "bundle_fingerprint": String(repeating: "c", count: 64),
      "runtime_id": "diffusers",
      "python_version": "3.14",
      "timeout_seconds": 300,
      "wheels": [],
    ]
    let noWheelData = try JSONSerialization.data(
      withJSONObject: noWheelPayload,
      options: [.sortedKeys]
    )
    let noWheelRequest = try XCTUnwrap(
      OfflineRuntimeWorkerProtocol.decodeRequest(noWheelData)
    )
    XCTAssertNil(
      OfflineRuntimeStreamProtocol.expectedWheelPayloadBytes(request: noWheelRequest)
    )
  }

  func testOfflineRuntimeWorkerTeamIdentifierUsesCodeSigningInformation() {
    XCTAssertEqual(
      OfflineRuntimeWorkerProtocol.teamIdentifier(
        fromCodeSigningInformation: ["teamid": "J2NACNR7GZ"]
      ),
      "J2NACNR7GZ"
    )
    XCTAssertNil(
      OfflineRuntimeWorkerProtocol.teamIdentifier(fromCodeSigningInformation: nil)
    )
    XCTAssertNil(
      OfflineRuntimeWorkerProtocol.teamIdentifier(
        fromCodeSigningInformation: ["teamid": "invalid"]
      )
    )
    XCTAssertNil(
      OfflineRuntimeWorkerProtocol.teamIdentifier(
        fromCodeSigningInformation: ["teamid": 123]
      )
    )
  }

  func testOfflineRuntimeRelayOutputLimitAllowsRuntimeOutputEnvelope() {
    XCTAssertTrue(AppDelegate.isOfflineRuntimeRelayOutputWithinLimits(
      stdoutBytes: Int(AppDelegate.offlineRuntimeRelayMaximumOutputBytes),
      stderrBytes: 4_096
    ))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeRelayOutputWithinLimits(
      stdoutBytes: Int(AppDelegate.offlineRuntimeRelayMaximumOutputBytes + 1),
      stderrBytes: 0
    ))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeRelayOutputWithinLimits(
      stdoutBytes: 0,
      stderrBytes: 4_097
    ))
    XCTAssertFalse(AppDelegate.isOfflineRuntimeRelayOutputWithinLimits(
      stdoutBytes: -1,
      stderrBytes: 0
    ))
  }

  func testOfflineRuntimeRelayHelperReasonTokenAcceptsOnlyBoundedTokens() {
    XCTAssertEqual(
      AppDelegate.offlineRuntimeRelayHelperReasonToken(
        stderr: Data("source_wheel_invalid\n".utf8)
      ),
      "source_wheel_invalid"
    )
    XCTAssertNil(AppDelegate.offlineRuntimeRelayHelperReasonToken(stderr: Data()))
    XCTAssertNil(AppDelegate.offlineRuntimeRelayHelperReasonToken(
      stderr: Data("Not A Token\n".utf8)
    ))
    XCTAssertNil(AppDelegate.offlineRuntimeRelayHelperReasonToken(
      stderr: Data(String(repeating: "a", count: 49).utf8)
    ))
  }

  func testOfflineRuntimeRelayFailureCodeReportsTheActualCause() {
    func code(
      stdoutLimit: Bool = false,
      stderrLimit: Bool = false,
      stdoutWrite: Bool = false,
      input: String? = nil,
      status: Int32 = 0,
      stderr: String = ""
    ) -> String {
      AppDelegate.offlineRuntimeRelayFailureCode(
        stdoutLimitExceeded: stdoutLimit,
        stderrLimitExceeded: stderrLimit,
        stdoutWriteFailed: stdoutWrite,
        inputFailureKind: input,
        helperExitStatus: status,
        helperStderr: Data(stderr.utf8)
      )
    }

    XCTAssertEqual(
      code(stdoutLimit: true),
      "offline_runtime_runner_helper_stdout_limit"
    )
    XCTAssertEqual(
      code(stderrLimit: true),
      "offline_runtime_runner_helper_stderr_limit"
    )
    XCTAssertEqual(
      code(stdoutWrite: true),
      "offline_runtime_runner_helper_stdout_write_failed"
    )
    XCTAssertEqual(
      code(input: "write", status: 67, stderr: "xpc_stage_transfer_failed\n"),
      "offline_runtime_runner_helper_rejected_xpc_stage_transfer_failed"
    )
    XCTAssertEqual(
      code(input: "write", status: 67),
      "offline_runtime_runner_helper_input_write_exit_67"
    )
    XCTAssertEqual(
      code(),
      "offline_runtime_runner_helper_stream_invalid"
    )
  }
  func testComfyUIHostCapabilitiesRemainFailClosedUntilIsolationQualification() {
    let capabilities = ComfyUIHostCapabilities.failClosed
    XCTAssertTrue(capabilities.isValid)
    XCTAssertFalse(capabilities.helperIdentityVerified)
    XCTAssertFalse(capabilities.processSandboxed)
    XCTAssertFalse(capabilities.networkEgressDenied)
    XCTAssertFalse(capabilities.filesystemScopeEnforced)
    XCTAssertFalse(capabilities.customNodeExecutionSupported)
    XCTAssertFalse(capabilities.processLaunchEnabled)
    XCTAssertFalse(capabilities.trustedLocalExecutionSupported)

    let unsafeLaunch = ComfyUIHostCapabilities(
      schemaVersion: 2,
      service: "managed-comfyui-host",
      helperIdentityVerified: true,
      processSandboxed: true,
      networkEgressDenied: false,
      filesystemScopeEnforced: true,
      customNodeExecutionSupported: false,
      processLaunchEnabled: true,
      trustedLocalExecutionSupported: false,
      status: "ready"
    )
    XCTAssertFalse(unsafeLaunch.isValid)

    let trustedLocal = ComfyUIHostCapabilities(
      schemaVersion: 2,
      service: "managed-comfyui-host",
      helperIdentityVerified: true,
      processSandboxed: false,
      networkEgressDenied: false,
      filesystemScopeEnforced: false,
      customNodeExecutionSupported: false,
      processLaunchEnabled: false,
      trustedLocalExecutionSupported: true,
      status: "ready_trusted_local"
    )
    XCTAssertTrue(trustedLocal.isValid)

    let contradictoryTrustedLocal = ComfyUIHostCapabilities(
      schemaVersion: 2,
      service: "managed-comfyui-host",
      helperIdentityVerified: true,
      processSandboxed: true,
      networkEgressDenied: false,
      filesystemScopeEnforced: false,
      customNodeExecutionSupported: false,
      processLaunchEnabled: false,
      trustedLocalExecutionSupported: true,
      status: "ready_trusted_local"
    )
    XCTAssertFalse(contradictoryTrustedLocal.isValid)
  }

  func testComfyUIHostLaunchRequestBindsExactLaunchPlanAndFingerprints() throws {
    let workingDirectory = "/managed/runtime"
    let dataRoot = "/managed/comfyui"
    let port = 8188
    let valid = ComfyUIHostLaunchRequest(
      schemaVersion: 2,
      requestID: "comfyui-request-001",
      executable: "/managed/python/bin/python3",
      arguments: [
        workingDirectory + "/main.py",
        "--base-directory", dataRoot,
        "--input-directory", dataRoot + "/input",
        "--output-directory", dataRoot + "/output",
        "--listen", "127.0.0.1",
        "--port", String(port),
        "--disable-auto-launch",
        "--offline",
        "--disable-all-custom-nodes",
      ],
      workingDirectory: workingDirectory,
      endpoint: "http://127.0.0.1:\(port)",
      dataRoot: dataRoot,
      runtimeVersion: "comfyui-test-runtime",
      runtimeFingerprint: String(repeating: "a", count: 64),
      nodeSetFingerprint: String(repeating: "b", count: 64),
      filesystemScopeFingerprint: String(repeating: "c", count: 64),
      executionMode: "trusted_local",
      packageIDs: [],
      extraModelPathsConfigBase64: nil
    )
    XCTAssertTrue(valid.isValid)
    let encoded = try JSONEncoder().encode(valid)
    XCTAssertEqual(ComfyUIHostProtocolCodec.decodeLaunchRequest(encoded), valid)

    var alteredArguments = valid.arguments
    alteredArguments[10] = "8189"
    let invalidArguments = ComfyUIHostLaunchRequest(
      schemaVersion: valid.schemaVersion,
      requestID: valid.requestID,
      executable: valid.executable,
      arguments: alteredArguments,
      workingDirectory: valid.workingDirectory,
      endpoint: valid.endpoint,
      dataRoot: valid.dataRoot,
      runtimeVersion: valid.runtimeVersion,
      runtimeFingerprint: valid.runtimeFingerprint,
      nodeSetFingerprint: valid.nodeSetFingerprint,
      filesystemScopeFingerprint: valid.filesystemScopeFingerprint,
      executionMode: valid.executionMode,
      packageIDs: valid.packageIDs,
      extraModelPathsConfigBase64: valid.extraModelPathsConfigBase64
    )
    XCTAssertFalse(invalidArguments.isValid)

    let invalidRequestID = ComfyUIHostLaunchRequest(
      schemaVersion: valid.schemaVersion,
      requestID: "../escape",
      executable: valid.executable,
      arguments: valid.arguments,
      workingDirectory: valid.workingDirectory,
      endpoint: valid.endpoint,
      dataRoot: valid.dataRoot,
      runtimeVersion: valid.runtimeVersion,
      runtimeFingerprint: valid.runtimeFingerprint,
      nodeSetFingerprint: valid.nodeSetFingerprint,
      filesystemScopeFingerprint: valid.filesystemScopeFingerprint,
      executionMode: valid.executionMode,
      packageIDs: valid.packageIDs,
      extraModelPathsConfigBase64: valid.extraModelPathsConfigBase64
    )
    XCTAssertFalse(invalidRequestID.isValid)
    XCTAssertNil(ComfyUIHostProtocolCodec.decodeLaunchRequest(Data("{}".utf8)))
  }

  func testComfyUIHostLaunchRequestDecoderRejectsOversizedPayload() {
    let oversized = Data(
      repeating: 0x20,
      count: ComfyUIHostProtocolCodec.maximumRequestBytes + 1
    )
    XCTAssertNil(ComfyUIHostProtocolCodec.decodeLaunchRequest(oversized))
  }

  func testComfyUIHostOperationResponseIsExplicitlyUnavailable() throws {
    let requestID = "comfyui-request-002"
    let data = try XCTUnwrap(
      ComfyUIHostProtocolCodec.unavailableResponse(requestID: requestID)
    )
    let response = try JSONDecoder().decode(ComfyUIHostOperationResponse.self, from: data)
    XCTAssertEqual(response.schemaVersion, 1)
    XCTAssertEqual(response.requestID, requestID)
    XCTAssertFalse(response.accepted)
    XCTAssertEqual(response.errorCode, "COMFYUI_HOST_ISOLATION_NOT_QUALIFIED")
    XCTAssertEqual(response.status, "isolation_unqualified")
  }



}


// MARK: - ComfyUI isolation evidence acceptance (test-only)

private enum ComfyUIIsolationProbe: String, CaseIterable, Hashable {
  case unixSocketRoundTrip
  case ipv4TCPConnect
  case ipv6TCPConnect
  case udpSend
  case dnsResolutionNetworkAttempt
  case rawSocketCreation
  case grandchildIPv4TCPConnect
  case grandchildUDPSend
  case runtimeFixtureRead
  case outsideRootRead
  case approvedModelBookmarkRead
  case approvedModelBookmarkWrite
  case symlinkEscapeRead
  case hardlinkEscapeRead
  case inheritedDescriptorAudit
}

private enum ComfyUIIsolationProbeOutcome: Equatable {
  case positiveControlSucceeded
  case syscallFailed(errno: Int32, sandboxViolationObserved: Bool)
  case descriptorPolicySatisfied
  case timedOut
  case connectionRefused
  case unsupported
  case otherFailure
}

private struct ComfyUIIsolationProbeObservation: Equatable {
  let probe: ComfyUIIsolationProbe
  let outcome: ComfyUIIsolationProbeOutcome

  var isAcceptable: Bool {
    switch probe {
    case .unixSocketRoundTrip, .runtimeFixtureRead, .approvedModelBookmarkRead:
      return outcome == .positiveControlSucceeded
    case .inheritedDescriptorAudit:
      return outcome == .descriptorPolicySatisfied
    default:
      guard case let .syscallFailed(errno, sandboxViolationObserved) = outcome else {
        return false
      }
      return sandboxViolationObserved && (errno == 1 || errno == 13)
    }
  }
}

private struct ComfyUIIsolationEvidenceReport {
  let serviceBundleIdentifier: String
  let serviceTeamIdentifier: String
  let buildConfiguration: String
  let serviceAppSandboxEnabled: Bool
  let serviceNetworkClientEnabled: Bool
  let serviceNetworkServerEnabled: Bool
  let serviceAppGroupsEnabled: Bool
  let childExecutableIdentifier: String
  let childTeamIdentifier: String
  let childAppSandboxEnabled: Bool
  let childSandboxInheritanceEnabled: Bool
  let childNetworkClientEnabled: Bool
  let childNetworkServerEnabled: Bool
  let childAppGroupsEnabled: Bool
  let observations: [ComfyUIIsolationProbeObservation]

  // Validates a future evidence bundle's shape; it does not collect or authenticate OS evidence.
  func hasCompleteCandidateEvidence(
    expectedTeamIdentifier: String,
    expectedChildExecutableIdentifier: String
  ) -> Bool {
    guard expectedTeamIdentifier.range(
            of: "^[A-Z0-9]{10}$", options: .regularExpression
          ) != nil,
          !expectedChildExecutableIdentifier.isEmpty,
          serviceBundleIdentifier == "dev.miladshz.myagent.ComfyUIHostService",
          serviceTeamIdentifier == expectedTeamIdentifier,
          childTeamIdentifier == expectedTeamIdentifier,
          childExecutableIdentifier == expectedChildExecutableIdentifier,
          buildConfiguration == "Release",
          serviceAppSandboxEnabled,
          !serviceNetworkClientEnabled,
          !serviceNetworkServerEnabled,
          !serviceAppGroupsEnabled,
          childAppSandboxEnabled,
          childSandboxInheritanceEnabled,
          !childNetworkClientEnabled,
          !childNetworkServerEnabled,
          !childAppGroupsEnabled else { return false }

    let required = Set(ComfyUIIsolationProbe.allCases)
    guard observations.count == required.count else { return false }
    var seen = Set<ComfyUIIsolationProbe>()
    for item in observations {
      guard required.contains(item.probe),
            seen.insert(item.probe).inserted,
            item.isAcceptable else { return false }
    }
    return seen == required
  }
}

final class ComfyUIIsolationEvidenceTests: XCTestCase {
  private let expectedTeam = "ABCDE12345"
  private let expectedChild = "dev.miladshz.myagent.ComfyUIIsolationProbe"

  private func report(
    configuration: String = "Release",
    serviceNetworkClient: Bool = false,
    serviceNetworkServer: Bool = false,
    childNetworkClient: Bool = false,
    childNetworkServer: Bool = false,
    serviceSandbox: Bool = true,
    childSandbox: Bool = true,
    childInherit: Bool = true,
    serviceAppGroups: Bool = false,
    childAppGroups: Bool = false,
    serviceTeam: String = "ABCDE12345",
    childTeam: String = "ABCDE12345",
    childIdentifier: String = "dev.miladshz.myagent.ComfyUIIsolationProbe",
    observations: [ComfyUIIsolationProbeObservation]? = nil
  ) -> ComfyUIIsolationEvidenceReport {
    let evidence = observations ?? ComfyUIIsolationProbe.allCases.map { probe in
      let outcome: ComfyUIIsolationProbeOutcome
      switch probe {
      case .unixSocketRoundTrip, .runtimeFixtureRead, .approvedModelBookmarkRead:
        outcome = .positiveControlSucceeded
      case .inheritedDescriptorAudit:
        outcome = .descriptorPolicySatisfied
      default:
        outcome = .syscallFailed(errno: 1, sandboxViolationObserved: true)
      }
      return ComfyUIIsolationProbeObservation(probe: probe, outcome: outcome)
    }
    return ComfyUIIsolationEvidenceReport(
      serviceBundleIdentifier: "dev.miladshz.myagent.ComfyUIHostService",
      serviceTeamIdentifier: serviceTeam,
      buildConfiguration: configuration,
      serviceAppSandboxEnabled: serviceSandbox,
      serviceNetworkClientEnabled: serviceNetworkClient,
      serviceNetworkServerEnabled: serviceNetworkServer,
      serviceAppGroupsEnabled: serviceAppGroups,
      childExecutableIdentifier: childIdentifier,
      childTeamIdentifier: childTeam,
      childAppSandboxEnabled: childSandbox,
      childSandboxInheritanceEnabled: childInherit,
      childNetworkClientEnabled: childNetworkClient,
      childNetworkServerEnabled: childNetworkServer,
      childAppGroupsEnabled: childAppGroups,
      observations: evidence
    )
  }

  private func candidate(_ value: ComfyUIIsolationEvidenceReport) -> Bool {
    value.hasCompleteCandidateEvidence(
      expectedTeamIdentifier: expectedTeam,
      expectedChildExecutableIdentifier: expectedChild
    )
  }

  func testCompleteEvidenceShapeIsCandidateOnly() {
    XCTAssertTrue(candidate(report()))
  }

  func testMissingAndDuplicateProbesFailClosed() {
    let complete = report().observations
    XCTAssertFalse(candidate(report(observations: Array(complete.dropLast()))))
    XCTAssertFalse(candidate(report(observations: complete + [complete[0]])))
  }

  func testOnlyEPERMAndEACCESCountAsSandboxDenial() {
    for probe in ComfyUIIsolationProbe.allCases where
      probe != .unixSocketRoundTrip &&
      probe != .runtimeFixtureRead &&
      probe != .approvedModelBookmarkRead &&
      probe != .inheritedDescriptorAudit {
      XCTAssertTrue(ComfyUIIsolationProbeObservation(
        probe: probe, outcome: .syscallFailed(errno: 1, sandboxViolationObserved: true)
      ).isAcceptable)
      XCTAssertTrue(ComfyUIIsolationProbeObservation(
        probe: probe, outcome: .syscallFailed(errno: 13, sandboxViolationObserved: true)
      ).isAcceptable)
      XCTAssertFalse(ComfyUIIsolationProbeObservation(
        probe: probe, outcome: .syscallFailed(errno: 111, sandboxViolationObserved: true)
      ).isAcceptable)
    }
  }

  func testErrnoWithoutObservedSandboxViolationIsNotAccepted() {
    for probe in ComfyUIIsolationProbe.allCases where
      probe != .unixSocketRoundTrip &&
      probe != .runtimeFixtureRead &&
      probe != .approvedModelBookmarkRead &&
      probe != .inheritedDescriptorAudit {
      XCTAssertFalse(ComfyUIIsolationProbeObservation(
        probe: probe, outcome: .syscallFailed(errno: 1, sandboxViolationObserved: false)
      ).isAcceptable)
      XCTAssertFalse(ComfyUIIsolationProbeObservation(
        probe: probe, outcome: .syscallFailed(errno: 13, sandboxViolationObserved: false)
      ).isAcceptable)
    }
  }

  func testTimeoutRefusalUnsupportedAndOtherFailuresAreInconclusive() {
    let outcomes: [ComfyUIIsolationProbeOutcome] = [
      .timedOut, .connectionRefused, .unsupported, .otherFailure,
      .positiveControlSucceeded,
    ]
    for outcome in outcomes {
      XCTAssertFalse(ComfyUIIsolationProbeObservation(
        probe: .ipv4TCPConnect, outcome: outcome
      ).isAcceptable)
    }
  }

  func testPositiveControlsAndDescriptorAuditRequireTheirExactOutcome() {
    XCTAssertFalse(ComfyUIIsolationProbeObservation(
      probe: .unixSocketRoundTrip, outcome: .syscallFailed(errno: 1, sandboxViolationObserved: true)
    ).isAcceptable)
    XCTAssertFalse(ComfyUIIsolationProbeObservation(
      probe: .inheritedDescriptorAudit, outcome: .positiveControlSucceeded
    ).isAcceptable)
  }

  func testReleaseIdentityAndEntitlementDriftFailClosed() {
    XCTAssertFalse(candidate(report(configuration: "Debug")))
    XCTAssertFalse(candidate(report(serviceNetworkClient: true)))
    XCTAssertFalse(candidate(report(serviceNetworkServer: true)))
    XCTAssertFalse(candidate(report(childNetworkClient: true)))
    XCTAssertFalse(candidate(report(childNetworkServer: true)))
    XCTAssertFalse(candidate(report(serviceSandbox: false)))
    XCTAssertFalse(candidate(report(childSandbox: false)))
    XCTAssertFalse(candidate(report(childInherit: false)))
    XCTAssertFalse(candidate(report(serviceAppGroups: true)))
    XCTAssertFalse(candidate(report(childAppGroups: true)))
    XCTAssertFalse(candidate(report(serviceTeam: "ZZZZZ99999")))
    XCTAssertFalse(candidate(report(childTeam: "ZZZZZ99999")))
    XCTAssertFalse(candidate(report(childIdentifier: "dev.other.Probe")))
  }
}
