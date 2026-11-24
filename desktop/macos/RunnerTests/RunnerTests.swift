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

}
