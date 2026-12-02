import Cocoa
import FlutterMacOS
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

  import Cocoa
import FlutterMacOS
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

   {
    let payload = Data("""
    {
      "schema_version": 1,
      "service": "managed-offline-runtime",
      "staging_available": false,
      "worker_ready": true,
      "execution_enabled": false,
      "status": "worker_not_configured"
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

}
