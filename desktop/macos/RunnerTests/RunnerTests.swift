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

  func testDevelopmentBackendLocatorFindsExistingCheckoutVirtualenv() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }

    let backend = directory.appendingPathComponent("backend", isDirectory: true)
    let bin = backend.appendingPathComponent(".venv/bin", isDirectory: true)
    try FileManager.default.createDirectory(at: bin, withIntermediateDirectories: true)
    let mainModule = backend.appendingPathComponent("main.py")
    let python = bin.appendingPathComponent("python")
    try Data("app = None\n".utf8).write(to: mainModule)
    try Data("#!/bin/sh\nexit 0\n".utf8).write(to: python)
    try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: python.path)

    let nestedWorkingDirectory = directory.appendingPathComponent("desktop/build", isDirectory: true)
    try FileManager.default.createDirectory(at: nestedWorkingDirectory, withIntermediateDirectories: true)

    let located = DevelopmentBackendLocator.locate(startingAt: [nestedWorkingDirectory])

    XCTAssertEqual(located?.backendRoot.standardizedFileURL, backend.standardizedFileURL)
    XCTAssertEqual(located?.python.standardizedFileURL, python.standardizedFileURL)
  }

  func testDevelopmentBackendLocatorRejectsSymlinkedPython() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }

    let backend = directory.appendingPathComponent("backend", isDirectory: true)
    let bin = backend.appendingPathComponent(".venv/bin", isDirectory: true)
    try FileManager.default.createDirectory(at: bin, withIntermediateDirectories: true)
    try Data("app = None\n".utf8).write(to: backend.appendingPathComponent("main.py"))
    let target = directory.appendingPathComponent("python-target")
    try Data("#!/bin/sh\nexit 0\n".utf8).write(to: target)
    try FileManager.default.setAttributes([.posixPermissions: 0o700], ofItemAtPath: target.path)
    try FileManager.default.createSymbolicLink(
      at: bin.appendingPathComponent("python"),
      withDestinationURL: target
    )

    XCTAssertNil(DevelopmentBackendLocator.locate(startingAt: [directory]))
  }

  func testDevelopmentBackendLocatorFailsClosedWhenCheckoutIsIncomplete() throws {
    let directory = try temporaryDirectory()
    defer { try? FileManager.default.removeItem(at: directory) }

    try FileManager.default.createDirectory(
      at: directory.appendingPathComponent("backend", isDirectory: true),
      withIntermediateDirectories: true
    )
    XCTAssertNil(DevelopmentBackendLocator.locate(startingAt: [directory]))
  }
}
