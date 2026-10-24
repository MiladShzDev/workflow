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
}
