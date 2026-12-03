import Darwin
import Foundation

private enum OfflineRuntimeClientError: Error {
  case invalidInvocation
  case invalidRequest
  case appGroupUnavailable
  case sourceStageUnavailable
  case sourceWheelInvalid
  case sourceWheelDigestMismatch
  case unexpectedSourceEntry
  case transferFailed
}

private enum OfflineRuntimeClientSource {
  static let transferDirectoryName = "offline-runtime-transfer"
  static let maximumRequestBytes = OfflineRuntimeWorkerProtocol.maximumRequestBytes
  static let maximumChunkBytes = OfflineRuntimeWorkerProtocol.maximumChunkBytes

  static func run(arguments: [String]) async -> Int32 {
    if arguments.count == 2 {
      guard arguments[1] == "--capabilities" else {
        return fail("invalid_invocation", code: 64)
      }
      do {
        let capabilities = try await OfflineRuntimeXPCClient().getCapabilities()
        let data = try OfflineRuntimeXPCClient.diagnosticJSONData(for: capabilities)
        FileHandle.standardOutput.write(data)
        FileHandle.standardOutput.write(Data([0x0a]))
        return 0
      } catch {
        return fail("xpc_capability_probe_failed", code: 68)
      }
    }

    guard arguments.count == 3,
          OfflineRuntimeWorkerProtocol.isIdentifier(arguments[2]),
          arguments[1] == "--transfer-wheelhouse" || arguments[1] == "--discard-stage" else {
      return fail("invalid_invocation", code: 64)
    }

    do {
      let requestData = try readRequest()
      guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
            request.command == .installWheels,
            request.stageID == arguments[2] else {
        throw OfflineRuntimeClientError.invalidRequest
      }

      if arguments[1] == "--discard-stage" {
        let response = try await OfflineRuntimeXPCClient().discardStage(requestData: requestData)
        FileHandle.standardOutput.write(response)
        FileHandle.standardOutput.write(Data([0x0a]))
        return 0
      }

      let source = try openSourceStage(stageID: request.stageID)
      defer {
        _ = close(source.stageFD)
        _ = close(source.transferFD)
        _ = close(source.containerFD)
      }
      try validateSourceInventory(stageFD: source.stageFD, request: request)

      let client = OfflineRuntimeXPCClient()
      _ = try await client.prepareStage(requestData: requestData)

      do {
        for wheel in request.wheels {
          let fd = wheel.filename.withCString { name in
            openat(source.stageFD, name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
          }
          guard fd >= 0 else { throw OfflineRuntimeClientError.sourceWheelInvalid }
          defer { _ = close(fd) }

          var offset: UInt64 = 0
          var buffer = [UInt8](repeating: 0, count: Self.maximumChunkBytes)
          while offset < wheel.sizeBytes {
            let remaining = wheel.sizeBytes - offset
            let requested = Int(min(UInt64(buffer.count), remaining))
            let count = buffer.withUnsafeMutableBytes { rawBuffer in
              pread(fd, rawBuffer.baseAddress!, requested, off_t(offset))
            }
            if count < 0 && errno == EINTR { continue }
            guard count > 0 else { throw OfflineRuntimeClientError.sourceWheelInvalid }
            let chunk = Data(buffer.prefix(count))
            let nextOffset = offset + UInt64(count)
            _ = try await client.writeWheelChunk(
              requestData: requestData,
              filename: wheel.filename,
              offset: offset,
              chunk: chunk,
              isFinalChunk: nextOffset == wheel.sizeBytes
            )
            offset = nextOffset
          }
        }
        _ = try await client.verifyStage(requestData: requestData)
      } catch {
        _ = try? await client.discardStage(requestData: requestData)
        throw error
      }

      let response: [String: Any] = [
        "schema_version": OfflineRuntimeWorkerProtocol.protocolVersion,
        "stage_id": request.stageID,
        "status": "verified",
      ]
      let data = try JSONSerialization.data(withJSONObject: response, options: [.sortedKeys])
      FileHandle.standardOutput.write(data)
      FileHandle.standardOutput.write(Data([0x0a]))
      return 0
    } catch OfflineRuntimeClientError.invalidRequest {
      return fail("invalid_request", code: 65)
    } catch OfflineRuntimeClientError.appGroupUnavailable {
      return fail("app_group_unavailable", code: 66)
    } catch OfflineRuntimeClientError.sourceStageUnavailable {
      return fail("source_stage_unavailable", code: 66)
    } catch OfflineRuntimeClientError.sourceWheelInvalid {
      return fail("source_wheel_invalid", code: 66)
    } catch OfflineRuntimeClientError.sourceWheelDigestMismatch {
      return fail("source_wheel_digest_mismatch", code: 66)
    } catch OfflineRuntimeClientError.unexpectedSourceEntry {
      return fail("source_inventory_invalid", code: 66)
    } catch {
      return fail("xpc_stage_transfer_failed", code: 67)
    }
  }

  private static func fail(_ reason: String, code: Int32) -> Int32 {
    FileHandle.standardError.write(Data((reason + "\n").utf8))
    return code
  }

  private static func readRequest() throws -> Data {
    var data = Data()
    while true {
      let remaining = maximumRequestBytes + 1 - data.count
      guard remaining > 0 else { throw OfflineRuntimeClientError.invalidRequest }
      let chunk = try FileHandle.standardInput.read(upToCount: min(4096, remaining)) ?? Data()
      if chunk.isEmpty { break }
      data.append(chunk)
      guard data.count <= maximumRequestBytes else {
        throw OfflineRuntimeClientError.invalidRequest
      }
    }
    guard !data.isEmpty else { throw OfflineRuntimeClientError.invalidRequest }
    return data
  }

  private static func openSourceStage(stageID: String) throws -> (
    containerFD: Int32,
    transferFD: Int32,
    stageFD: Int32
  ) {
    guard let teamIdentifier = ProcessInfo.processInfo.environment[
      "MYAGENT_EXPECTED_TEAM_IDENTIFIER"
    ],
          let appGroupIdentifier =
            OfflineRuntimeWorkerProtocol.macOSAppGroupIdentifier(forTeamIdentifier: teamIdentifier),
          let containerURL = FileManager.default.containerURL(
            forSecurityApplicationGroupIdentifier: appGroupIdentifier
          ) else {
      throw OfflineRuntimeClientError.appGroupUnavailable
    }

    var rootMetadata = stat()
    let rootStat = containerURL.path.withCString {
      Darwin.lstat($0, &rootMetadata)
    }
    guard rootStat == 0,
          (rootMetadata.st_mode & S_IFMT) == S_IFDIR,
          rootMetadata.st_uid == geteuid(),
          (rootMetadata.st_mode & 0o700) == 0o700,
          (rootMetadata.st_mode & 0o022) == 0 else {
      throw OfflineRuntimeClientError.appGroupUnavailable
    }

    let containerFD = containerURL.path.withCString {
      open($0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard containerFD >= 0 else { throw OfflineRuntimeClientError.appGroupUnavailable }
    var openedRoot = stat()
    guard fstat(containerFD, &openedRoot) == 0,
          openedRoot.st_dev == rootMetadata.st_dev,
          openedRoot.st_ino == rootMetadata.st_ino,
          (openedRoot.st_mode & S_IFMT) == S_IFDIR,
          openedRoot.st_uid == geteuid(),
          (openedRoot.st_mode & 0o700) == 0o700,
          (openedRoot.st_mode & 0o022) == 0 else {
      _ = close(containerFD)
      throw OfflineRuntimeClientError.appGroupUnavailable
    }

    let transferFD = transferDirectoryName.withCString {
      openat(containerFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard transferFD >= 0 else {
      _ = close(containerFD)
      throw OfflineRuntimeClientError.sourceStageUnavailable
    }
    guard validatePrivateDirectory(transferFD) else {
      _ = close(transferFD)
      _ = close(containerFD)
      throw OfflineRuntimeClientError.sourceStageUnavailable
    }

    let stageFD = stageID.withCString {
      openat(transferFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard stageFD >= 0 else {
      _ = close(transferFD)
      _ = close(containerFD)
      throw OfflineRuntimeClientError.sourceStageUnavailable
    }
    guard validatePrivateDirectory(stageFD) else {
      _ = close(stageFD)
      _ = close(transferFD)
      _ = close(containerFD)
      throw OfflineRuntimeClientError.sourceStageUnavailable
    }
    return (containerFD, transferFD, stageFD)
  }

  private static func validatePrivateDirectory(_ fd: Int32) -> Bool {
    var metadata = stat()
    return fstat(fd, &metadata) == 0
      && (metadata.st_mode & S_IFMT) == S_IFDIR
      && metadata.st_uid == geteuid()
      && (metadata.st_mode & 0o777) == 0o700
  }

  private static func validateSourceInventory(
    stageFD: Int32,
    request: OfflineRuntimeWorkerProtocol.Request
  ) throws {
    let expected = Set(request.wheels.map(\.filename))
    let scanFD = dup(stageFD)
    guard scanFD >= 0, let directory = fdopendir(scanFD) else {
      if scanFD >= 0 { _ = close(scanFD) }
      throw OfflineRuntimeClientError.sourceStageUnavailable
    }
    defer { _ = closedir(directory) }
    var actual = Set<String>()
    while true {
      errno = 0
      guard let entry = readdir(directory) else {
        if errno != 0 { throw OfflineRuntimeClientError.sourceStageUnavailable }
        break
      }
      let name = directoryEntryName(entry)
      if name == "." || name == ".." { continue }
      guard actual.insert(name).inserted, actual.count <= expected.count else {
        throw OfflineRuntimeClientError.unexpectedSourceEntry
      }
    }
    guard actual == expected else {
      throw OfflineRuntimeClientError.unexpectedSourceEntry
    }

    for wheel in request.wheels {
      let fd = wheel.filename.withCString {
        openat(stageFD, $0, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
      }
      guard fd >= 0 else { throw OfflineRuntimeClientError.sourceWheelInvalid }
      defer { _ = close(fd) }
      var metadata = stat()
      guard fstat(fd, &metadata) == 0,
            (metadata.st_mode & S_IFMT) == S_IFREG,
            metadata.st_uid == geteuid(),
            metadata.st_nlink == 1,
            (metadata.st_mode & 0o777) == 0o600,
            metadata.st_size >= 0,
            UInt64(metadata.st_size) == wheel.sizeBytes else {
        throw OfflineRuntimeClientError.sourceWheelInvalid
      }
      guard try digestFile(fd, expectedSize: wheel.sizeBytes) == wheel.sha256 else {
        throw OfflineRuntimeClientError.sourceWheelDigestMismatch
      }
    }
  }

  private static func digestFile(_ fd: Int32, expectedSize: UInt64) throws -> String {
    var hasher = OfflineRuntimeSHA256()
    var offset: UInt64 = 0
    var buffer = [UInt8](repeating: 0, count: 64 * 1024)
    while offset < expectedSize {
      let requested = Int(min(UInt64(buffer.count), expectedSize - offset))
      let count = buffer.withUnsafeMutableBytes { rawBuffer in
        pread(fd, rawBuffer.baseAddress!, requested, off_t(offset))
      }
      if count < 0 && errno == EINTR { continue }
      guard count > 0 else { throw OfflineRuntimeClientError.sourceWheelInvalid }
      hasher.update(Data(buffer.prefix(count)))
      offset += UInt64(count)
    }
    return hasher.finalize()
  }

  private static func directoryEntryName(_ entry: UnsafeMutablePointer<dirent>) -> String {
    withUnsafePointer(to: &entry.pointee.d_name) { pointer in
      pointer.withMemoryRebound(to: CChar.self, capacity: Int(NAME_MAX)) {
        String(cString: $0)
      }
    }
  }
}

@main
enum OfflineRuntimeClientMain {
  static func main() async {
    let status = await OfflineRuntimeClientSource.run(arguments: CommandLine.arguments)
    exit(status)
  }
}
