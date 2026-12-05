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
  case outputTransferUnavailable
  case outputManifestInvalid
  case outputEntryInvalid
  case outputChunkInvalid
  case outputDigestMismatch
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
        return fail(
          "xpc_capability_probe_\(OfflineRuntimeXPCClient.diagnosticErrorCode(for: error))",
          code: 68
        )
      }
    }

    guard arguments.count == 3,
          OfflineRuntimeWorkerProtocol.isIdentifier(arguments[2]),
          arguments[1] == "--transfer-wheelhouse"
            || arguments[1] == "--discard-stage"
            || arguments[1] == "--collect-runtime-output"
            || arguments[1] == "--execute-command" else {
      return fail("invalid_invocation", code: 64)
    }

    do {
      let requestData = try readRequest()
      guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
            request.stageID == arguments[2],
            (arguments[1] == "--collect-runtime-output"
              ? request.command == .validateEnvironment && request.wheels.isEmpty
              : arguments[1] == "--execute-command"
                ? request.command != .probe
                  && (request.command == .installWheels
                    ? !request.wheels.isEmpty
                    : request.wheels.isEmpty)
                : request.command == .installWheels) else {
        throw OfflineRuntimeClientError.invalidRequest
      }

      if arguments[1] == "--discard-stage" {
        let response = try await OfflineRuntimeXPCClient().discardStage(requestData: requestData)
        FileHandle.standardOutput.write(response)
        FileHandle.standardOutput.write(Data([0x0a]))
        return 0
      }

      if arguments[1] == "--collect-runtime-output" {
        try await collectRuntimeOutput(requestData: requestData, request: request)
        return 0
      }

      if arguments[1] == "--execute-command" {
        let response = try await OfflineRuntimeXPCClient().executeCommand(
          requestData: requestData
        )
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
    } catch OfflineRuntimeClientError.outputTransferUnavailable {
      return fail("runtime_output_transfer_unavailable", code: 66)
    } catch OfflineRuntimeClientError.outputManifestInvalid {
      return fail("runtime_output_manifest_invalid", code: 66)
    } catch OfflineRuntimeClientError.outputEntryInvalid {
      return fail("runtime_output_entry_invalid", code: 66)
    } catch OfflineRuntimeClientError.outputChunkInvalid {
      return fail("runtime_output_chunk_invalid", code: 67)
    } catch OfflineRuntimeClientError.outputDigestMismatch {
      return fail("runtime_output_digest_mismatch", code: 67)
    } catch {
      return fail("xpc_stage_transfer_failed", code: 67)
    }
  }



  private static let outputDirectoryName = "offline-runtime-output"
  private static let outputManifestName = "manifest.json"

  private struct RuntimeOutputEntry {
    let path: String
    let type: String
    let sizeBytes: UInt64
    let sha256: String
    let mode: Int32
  }

  private static func collectRuntimeOutput(
    requestData: Data,
    request: OfflineRuntimeWorkerProtocol.Request
  ) async throws {
    let client = OfflineRuntimeXPCClient()
    let manifest = try await client.runtimeOutputManifest(requestData: requestData)
    guard OfflineRuntimeWorkerProtocol.decodeRuntimeOutputManifest(
      manifest,
      expectedRequest: request
    ),
    let payload = try JSONSerialization.jsonObject(with: manifest) as? [String: Any],
    let rawEntries = payload["entries"] as? [[String: Any]] else {
      throw OfflineRuntimeClientError.outputManifestInvalid
    }

    var entries = [RuntimeOutputEntry]()
    entries.reserveCapacity(rawEntries.count)
    for raw in rawEntries {
      guard let path = raw["path"] as? String,
            let type = raw["type"] as? String,
            let size = raw["size_bytes"] as? NSNumber,
            size.int64Value >= 0,
            let digest = raw["sha256"] as? String,
            let mode = raw["mode"] as? NSNumber,
            mode.int64Value >= 0,
            mode.int64Value <= 0o777 else {
        throw OfflineRuntimeClientError.outputManifestInvalid
      }
      entries.append(RuntimeOutputEntry(
        path: path,
        type: type,
        sizeBytes: size.uint64Value,
        sha256: digest,
        mode: Int32(mode.int64Value)
      ))
    }

    let output = try openOutputStage(stageID: request.stageID)
    defer {
      _ = close(output.stageFD)
      _ = close(output.transferFD)
      _ = close(output.containerFD)
    }

    do {
      let ownerData = try JSONSerialization.data(
        withJSONObject: [
          "schema_version": OfflineRuntimeWorkerProtocol.protocolVersion,
          "request_id": request.requestID,
          "stage_id": request.stageID,
          "bundle_fingerprint": request.bundleFingerprint,
        ],
        options: [.sortedKeys]
      )
      let ownerFD = ".owner".withCString {
        openat(
          output.stageFD,
          $0,
          O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC,
          mode_t(0o600)
        )
      }
      guard ownerFD >= 0 else {
        throw OfflineRuntimeClientError.outputTransferUnavailable
      }
      do {
        defer { _ = close(ownerFD) }
        try writeAll(ownerData, to: ownerFD)
        guard fsync(ownerFD) == 0 else {
          throw OfflineRuntimeClientError.outputTransferUnavailable
        }
      }

      let manifestFD = output.stageFD
      let manifestFileFD = Self.outputManifestName.withCString {
        openat(
          manifestFD,
          $0,
          O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC,
          mode_t(0o600)
        )
      }
      guard manifestFileFD >= 0 else {
        throw OfflineRuntimeClientError.outputTransferUnavailable
      }
      do {
        defer { _ = close(manifestFileFD) }
        try writeAll(manifest, to: manifestFileFD)
        guard fsync(manifestFileFD) == 0 else {
          throw OfflineRuntimeClientError.outputTransferUnavailable
        }
      }

      let venvFD = try openOutputDirectory(
        parentFD: output.stageFD,
        components: ["venv"],
        create: true
      )
      _ = close(venvFD)

      var directoryModes = [([String], Int32)]()
      for entry in entries {
        let components = entry.path.split(separator: "/").map(String.init)
        guard !components.isEmpty,
              OfflineRuntimeWorkerProtocol.isSafeRuntimeOutputPath(entry.path) else {
          throw OfflineRuntimeClientError.outputEntryInvalid
        }
        if entry.type == "directory" {
          let directoryFD = try openOutputDirectory(
            parentFD: output.stageFD,
            components: ["venv"] + components,
            create: true
          )
          _ = close(directoryFD)
          directoryModes.append((components, entry.mode))
          continue
        }
        guard entry.type == "file" else {
          throw OfflineRuntimeClientError.outputEntryInvalid
        }

        let parentFD = try openOutputDirectory(
          parentFD: output.stageFD,
          components: ["venv"] + Array(components.dropLast()),
          create: true
        )
        defer { _ = close(parentFD) }
        let fileFD = components.last!.withCString {
          openat(
            parentFD,
            $0,
            O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC,
            mode_t(0o600)
          )
        }
        guard fileFD >= 0 else {
          throw OfflineRuntimeClientError.outputTransferUnavailable
        }
        do {
          defer { _ = close(fileFD) }
          var hasher = OfflineRuntimeSHA256()
          var offset: UInt64 = 0
          while offset < entry.sizeBytes {
            let count = Int(min(
              UInt64(OfflineRuntimeWorkerProtocol.maximumChunkBytes),
              entry.sizeBytes - offset
            ))
            let chunk = try await client.readRuntimeOutputChunk(
              requestData: requestData,
              relativePath: entry.path,
              offset: offset,
              length: count
            )
            guard chunk.count == count else {
              throw OfflineRuntimeClientError.outputChunkInvalid
            }
            hasher.update(chunk)
            try writeAll(chunk, to: fileFD)
            offset += UInt64(chunk.count)
          }
          guard hasher.finalize() == entry.sha256 else {
            throw OfflineRuntimeClientError.outputDigestMismatch
          }
          guard fchmod(fileFD, mode_t(entry.mode)) == 0,
                fsync(fileFD) == 0 else {
            throw OfflineRuntimeClientError.outputTransferUnavailable
          }
          var metadata = stat()
          guard fstat(fileFD, &metadata) == 0,
                (metadata.st_mode & S_IFMT) == S_IFREG,
                metadata.st_uid == geteuid(),
                metadata.st_nlink == 1,
                (metadata.st_mode & 0o777) == mode_t(entry.mode),
                metadata.st_size >= 0,
                UInt64(metadata.st_size) == entry.sizeBytes,
                fsync(parentFD) == 0 else {
            throw OfflineRuntimeClientError.outputTransferUnavailable
          }
        }
      }

      for directory in directoryModes.sorted(by: { $0.0.count > $1.0.count }) {
        let directoryFD = try openOutputDirectory(
          parentFD: output.stageFD,
          components: ["venv"] + directory.0,
          create: false
        )
        guard fchmod(directoryFD, mode_t(directory.1)) == 0,
              fsync(directoryFD) == 0 else {
          _ = close(directoryFD)
          throw OfflineRuntimeClientError.outputTransferUnavailable
        }
        _ = close(directoryFD)
      }

      guard fsync(output.stageFD) == 0,
            fsync(output.transferFD) == 0,
            fsync(output.containerFD) == 0 else {
        throw OfflineRuntimeClientError.outputTransferUnavailable
      }
      let response: [String: Any] = [
        "schema_version": OfflineRuntimeWorkerProtocol.protocolVersion,
        "request_id": request.requestID,
        "stage_id": request.stageID,
        "status": "collected",
        "manifest_sha256": Self.sha256(manifest),
        "entry_count": entries.count,
        "total_bytes": (payload["total_bytes"] as? NSNumber)?.uint64Value ?? 0,
      ]
      let responseData = try JSONSerialization.data(
        withJSONObject: response,
        options: [.sortedKeys]
      )
      FileHandle.standardOutput.write(responseData)
      FileHandle.standardOutput.write(Data([0x0a]))
    } catch {
      Self.removeOutputStage(stageID: request.stageID, transferFD: output.transferFD)
      throw error
    }
  }

  private static func openOutputStage(stageID: String) throws -> (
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
    guard containerURL.path.withCString({ Darwin.lstat($0, &rootMetadata) }) == 0,
          (rootMetadata.st_mode & S_IFMT) == S_IFDIR,
          rootMetadata.st_uid == geteuid(),
          (rootMetadata.st_mode & 0o700) == 0o700,
          (rootMetadata.st_mode & 0o022) == 0 else {
      throw OfflineRuntimeClientError.appGroupUnavailable
    }
    let containerFD = containerURL.path.withCString {
      open($0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard containerFD >= 0 else {
      throw OfflineRuntimeClientError.appGroupUnavailable
    }
    var opened = stat()
    guard fstat(containerFD, &opened) == 0,
          opened.st_dev == rootMetadata.st_dev,
          opened.st_ino == rootMetadata.st_ino,
          (opened.st_mode & S_IFMT) == S_IFDIR,
          opened.st_uid == geteuid(),
          (opened.st_mode & 0o022) == 0 else {
      _ = close(containerFD)
      throw OfflineRuntimeClientError.appGroupUnavailable
    }

    let mkdirResult = outputDirectoryName.withCString {
      mkdirat(containerFD, $0, mode_t(0o700))
    }
    guard mkdirResult == 0 || errno == EEXIST else {
      _ = close(containerFD)
      throw OfflineRuntimeClientError.outputTransferUnavailable
    }
    let transferFD = outputDirectoryName.withCString {
      openat(containerFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard transferFD >= 0, validatePrivateDirectory(transferFD) else {
      if transferFD >= 0 { _ = close(transferFD) }
      _ = close(containerFD)
      throw OfflineRuntimeClientError.outputTransferUnavailable
    }
    let stageResult = stageID.withCString {
      mkdirat(transferFD, $0, mode_t(0o700))
    }
    guard stageResult == 0 else {
      _ = close(transferFD)
      _ = close(containerFD)
      throw OfflineRuntimeClientError.outputTransferUnavailable
    }
    let stageFD = stageID.withCString {
      openat(transferFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard stageFD >= 0, validatePrivateDirectory(stageFD) else {
      if stageFD >= 0 { _ = close(stageFD) }
      _ = unlinkat(transferFD, stageID, AT_REMOVEDIR)
      _ = close(transferFD)
      _ = close(containerFD)
      throw OfflineRuntimeClientError.outputTransferUnavailable
    }
    return (containerFD, transferFD, stageFD)
  }

  private static func openOutputDirectory(
    parentFD: Int32,
    components: [String],
    create: Bool
  ) throws -> Int32 {
    var currentFD = dup(parentFD)
    guard currentFD >= 0 else {
      throw OfflineRuntimeClientError.outputTransferUnavailable
    }
    for component in components {
      if create {
        let result = component.withCString {
          mkdirat(currentFD, $0, mode_t(0o700))
        }
        guard result == 0 || errno == EEXIST else {
          _ = close(currentFD)
          throw OfflineRuntimeClientError.outputTransferUnavailable
        }
      }
      let nextFD = component.withCString {
        openat(currentFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
      }
      _ = close(currentFD)
      guard nextFD >= 0, validateRuntimeOutputDirectory(nextFD) else {
        if nextFD >= 0 { _ = close(nextFD) }
        throw OfflineRuntimeClientError.outputTransferUnavailable
      }
      currentFD = nextFD
    }
    return currentFD
  }

  private static func validateRuntimeOutputDirectory(_ fd: Int32) -> Bool {
    var metadata = stat()
    return fstat(fd, &metadata) == 0
      && (metadata.st_mode & S_IFMT) == S_IFDIR
      && metadata.st_uid == geteuid()
      && (metadata.st_mode & 0o7022) == 0
      && (metadata.st_mode & 0o500) == 0o500
  }

  private static func writeAll(_ data: Data, to fd: Int32) throws {
    try data.withUnsafeBytes { rawBuffer in
      guard let base = rawBuffer.baseAddress else { return }
      var offset = 0
      while offset < rawBuffer.count {
        let written = Darwin.write(fd, base.advanced(by: offset), rawBuffer.count - offset)
        if written < 0 && errno == EINTR { continue }
        guard written > 0 else {
          throw OfflineRuntimeClientError.outputTransferUnavailable
        }
        offset += written
      }
    }
  }

  private static func sha256(_ data: Data) -> String {
    var hasher = OfflineRuntimeSHA256()
    hasher.update(data)
    return hasher.finalize()
  }

  private static func removeOutputStage(stageID: String, transferFD: Int32) {
    let stageFD = stageID.withCString {
      openat(transferFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard stageFD >= 0 else { return }
    defer { _ = close(stageFD) }
    var removedEntries = 0
    guard removeOutputDirectoryContents(
      stageFD,
      depth: 0,
      removedEntries: &removedEntries
    ) else { return }
    _ = unlinkat(transferFD, stageID, AT_REMOVEDIR)
    _ = fsync(transferFD)
  }

  private static func removeOutputDirectoryContents(
    _ fd: Int32,
    depth: Int,
    removedEntries: inout Int
  ) -> Bool {
    guard depth <= 64 else { return false }
    let scanFD = dup(fd)
    guard scanFD >= 0, let directory = fdopendir(scanFD) else {
      if scanFD >= 0 { _ = close(scanFD) }
      return false
    }
    defer { _ = closedir(directory) }
    while true {
      errno = 0
      guard let entry = readdir(directory) else {
        return errno == 0 && fsync(fd) == 0
      }
      let name = directoryEntryName(entry)
      if name == "." || name == ".." { continue }
      removedEntries += 1
      guard removedEntries <= OfflineRuntimeWorkerProtocol.maximumRuntimeOutputEntries + 2 else {
        return false
      }
      var metadata = stat()
      guard name.withCString({
        fstatat(fd, $0, &metadata, AT_SYMLINK_NOFOLLOW)
      }) == 0,
      metadata.st_uid == geteuid() else { return false }
      if (metadata.st_mode & S_IFMT) == S_IFDIR {
        let childFD = name.withCString {
          openat(fd, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        }
        guard childFD >= 0 else { return false }
        let cleaned = removeOutputDirectoryContents(
          childFD,
          depth: depth + 1,
          removedEntries: &removedEntries
        )
        _ = close(childFD)
        guard cleaned,
              name.withCString({ unlinkat(fd, $0, AT_REMOVEDIR) }) == 0 else {
          return false
        }
      } else if (metadata.st_mode & S_IFMT) == S_IFREG,
                metadata.st_nlink == 1 {
        guard name.withCString({ unlinkat(fd, $0, 0) }) == 0 else { return false }
      } else {
        return false
      }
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
