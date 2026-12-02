#if canImport(Darwin)
import Darwin
#elseif canImport(Glibc)
import Glibc
#endif
import Foundation

struct OfflineRuntimeStageStore {
  enum StoreError: Error {
    case invalidRequest
    case unsafeContainer
    case stageAlreadyExists
    case stageUnavailable
    case ownerMarkerInvalid
    case stageLimitReached
    case invalidWheelChunk
    case wheelDigestMismatch
    case wheelIncomplete
    case unexpectedStageEntry
    case ioFailure
  }

  static let stagingDirectoryName = "offline-runtime-staging"
  static let ownerMarkerName = ".myagent-offline-runtime-owner.json"
  static let maximumOwnerMarkerBytes = OfflineRuntimeWorkerProtocol.maximumRequestBytes
  static let maximumActiveStages = 8
  static let maximumRemovalEntries = 100_000
  static let maximumRemovalDepth = 32
  private static let mutationLock = NSLock()

  let containerURL: URL

  static func isSafeContainer(_ containerURL: URL) -> Bool {
    let store = OfflineRuntimeStageStore(containerURL: containerURL)
    guard let descriptor = try? store.openContainer() else { return false }
    _ = close(descriptor)
    return true
  }

  func prepare(requestData: Data) throws -> Data {
    Self.mutationLock.lock()
    defer { Self.mutationLock.unlock() }
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .installWheels else {
      throw StoreError.invalidRequest
    }

    let containerFD = try openContainer()
    defer { _ = close(containerFD) }
    let stagingFD = try openOrCreateDirectory(
      parentFD: containerFD,
      name: Self.stagingDirectoryName
    )
    defer { _ = close(stagingFD) }
    try ensureStageCapacity(stagingFD)

    let created = request.stageID.withCString { name in
      mkdirat(stagingFD, name, mode_t(0o700))
    }
    guard created == 0 else {
      if errno == EEXIST { throw StoreError.stageAlreadyExists }
      throw StoreError.ioFailure
    }

    let stageFD: Int32
    do {
      stageFD = try openDirectory(parentFD: stagingFD, name: request.stageID)
    } catch {
      _ = request.stageID.withCString { unlinkat(stagingFD, $0, AT_REMOVEDIR) }
      throw error
    }
    defer { _ = close(stageFD) }

    let markerFD = Self.ownerMarkerName.withCString { name in
      openat(
        stageFD,
        name,
        O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC,
        mode_t(0o600)
      )
    }
    guard markerFD >= 0 else {
      _ = request.stageID.withCString { unlinkat(stagingFD, $0, AT_REMOVEDIR) }
      throw StoreError.ioFailure
    }
    defer { _ = close(markerFD) }
    guard fchmod(markerFD, mode_t(0o600)) == 0 else {
      _ = Self.ownerMarkerName.withCString { unlinkat(stageFD, $0, 0) }
      _ = request.stageID.withCString { unlinkat(stagingFD, $0, AT_REMOVEDIR) }
      throw StoreError.ioFailure
    }

    do {
      try writeAll(requestData, to: markerFD)
      guard fsync(markerFD) == 0,
            fsync(stageFD) == 0,
            fsync(stagingFD) == 0,
            fsync(containerFD) == 0 else {
        throw StoreError.ioFailure
      }
    } catch {
      _ = Self.ownerMarkerName.withCString { unlinkat(stageFD, $0, 0) }
      _ = request.stageID.withCString { unlinkat(stagingFD, $0, AT_REMOVEDIR) }
      throw error
    }

    let response: [String: Any] = [
      "schema_version": OfflineRuntimeWorkerProtocol.protocolVersion,
      "stage_id": request.stageID,
      "status": "prepared",
    ]
    guard let data = try? JSONSerialization.data(withJSONObject: response, options: [.sortedKeys]),
          !data.isEmpty,
          data.count <= 512 else {
      _ = Self.ownerMarkerName.withCString { unlinkat(stageFD, $0, 0) }
      _ = request.stageID.withCString { unlinkat(stagingFD, $0, AT_REMOVEDIR) }
      throw StoreError.ioFailure
    }
    return data
  }

  func writeWheelChunk(
    requestData: Data,
    filename: String,
    offset: UInt64,
    chunk: Data,
    isFinalChunk: Bool
  ) throws -> Data {
    Self.mutationLock.lock()
    defer { Self.mutationLock.unlock() }
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .installWheels,
          let wheel = request.wheels.first(where: { $0.filename == filename }),
          !chunk.isEmpty,
          chunk.count <= OfflineRuntimeWorkerProtocol.maximumChunkBytes else {
      throw StoreError.invalidWheelChunk
    }
    let (endOffset, overflow) = offset.addingReportingOverflow(UInt64(chunk.count))
    guard !overflow,
          endOffset <= wheel.sizeBytes,
          isFinalChunk == (endOffset == wheel.sizeBytes) else {
      throw StoreError.invalidWheelChunk
    }

    let containerFD = try openContainer()
    defer { _ = close(containerFD) }
    let stagingFD = try openDirectory(parentFD: containerFD, name: Self.stagingDirectoryName)
    defer { _ = close(stagingFD) }
    let stageFD = try openDirectory(parentFD: stagingFD, name: request.stageID)
    defer { _ = close(stageFD) }
    guard markerMatches(stageFD: stageFD, requestData: requestData) else {
      throw StoreError.ownerMarkerInvalid
    }

    let openFlags = O_RDWR | O_NOFOLLOW | O_CLOEXEC
      | (offset == 0 ? O_CREAT | O_EXCL : 0)
    let wheelFD = filename.withCString { name in
      openat(stageFD, name, openFlags, mode_t(0o600))
    }
    guard wheelFD >= 0 else { throw StoreError.invalidWheelChunk }
    defer { _ = close(wheelFD) }
    if offset == 0 && fchmod(wheelFD, mode_t(0o600)) != 0 {
      _ = filename.withCString { unlinkat(stageFD, $0, 0) }
      throw StoreError.ioFailure
    }

    var metadata = stat()
    guard fstat(wheelFD, &metadata) == 0,
          (metadata.st_mode & S_IFMT) == S_IFREG,
          metadata.st_uid == geteuid(),
          metadata.st_nlink == 1,
          (metadata.st_mode & 0o600) == 0o600,
          (metadata.st_mode & 0o077) == 0,
          metadata.st_size >= 0,
          UInt64(metadata.st_size) == offset else {
      throw StoreError.invalidWheelChunk
    }
    try pwriteAll(chunk, to: wheelFD, offset: offset)

    if isFinalChunk {
      guard fsync(wheelFD) == 0, fsync(stageFD) == 0 else {
        throw StoreError.ioFailure
      }
      let digest = try digestFile(wheelFD, expectedSize: wheel.sizeBytes)
      guard digest == wheel.sha256 else {
        _ = filename.withCString { unlinkat(stageFD, $0, 0) }
        _ = fsync(stageFD)
        throw StoreError.wheelDigestMismatch
      }
    }

    let response: [String: Any] = [
      "schema_version": OfflineRuntimeWorkerProtocol.protocolVersion,
      "stage_id": request.stageID,
      "filename": filename,
      "next_offset": endOffset,
      "complete": isFinalChunk,
    ]
    guard let data = try? JSONSerialization.data(withJSONObject: response, options: [.sortedKeys]),
          !data.isEmpty,
          data.count <= 1024 else {
      throw StoreError.ioFailure
    }
    return data
  }

  func verifyComplete(requestData: Data) -> Data? {
    Self.mutationLock.lock()
    defer { Self.mutationLock.unlock() }
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .installWheels,
          let containerFD = try? openContainer() else {
      return nil
    }
    defer { _ = close(containerFD) }
    guard let stagingFD = try? openDirectory(parentFD: containerFD, name: Self.stagingDirectoryName) else {
      return nil
    }
    defer { _ = close(stagingFD) }
    guard let stageFD = try? openDirectory(parentFD: stagingFD, name: request.stageID) else {
      return nil
    }
    defer { _ = close(stageFD) }
    guard markerMatches(stageFD: stageFD, requestData: requestData),
          stageContainsExactInventory(stageFD: stageFD, request: request) else {
      return nil
    }

    for wheel in request.wheels {
      let fd = wheel.filename.withCString { name in
        openat(stageFD, name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
      }
      guard fd >= 0 else { return nil }
      defer { _ = close(fd) }
      var metadata = stat()
      guard fstat(fd, &metadata) == 0,
            (metadata.st_mode & S_IFMT) == S_IFREG,
            metadata.st_uid == geteuid(),
            metadata.st_nlink == 1,
            (metadata.st_mode & 0o600) == 0o600,
            (metadata.st_mode & 0o077) == 0,
            metadata.st_size >= 0,
            UInt64(metadata.st_size) == wheel.sizeBytes,
            let digest = try? digestFile(fd, expectedSize: wheel.sizeBytes),
            digest == wheel.sha256 else {
        return nil
      }
    }

    let response: [String: Any] = [
      "schema_version": OfflineRuntimeWorkerProtocol.protocolVersion,
      "stage_id": request.stageID,
      "status": "verified",
    ]
    guard let data = try? JSONSerialization.data(withJSONObject: response, options: [.sortedKeys]),
          !data.isEmpty,
          data.count <= 512 else {
      return nil
    }
    return data
  }

  private func stageContainsExactInventory(
    stageFD: Int32,
    request: OfflineRuntimeWorkerProtocol.Request
  ) -> Bool {
    let expected = Set(request.wheels.map(\.filename) + [Self.ownerMarkerName])
    let scanFD = dup(stageFD)
    guard scanFD >= 0, let directory = fdopendir(scanFD) else {
      if scanFD >= 0 { _ = close(scanFD) }
      return false
    }
    defer { _ = closedir(directory) }
    var actual = Set<String>()
    while true {
      errno = 0
      guard let entry = readdir(directory) else {
        if errno != 0 { return false }
        break
      }
      let name = Self.directoryEntryName(entry)
      if name == "." || name == ".." { continue }
      guard actual.insert(name).inserted, actual.count <= expected.count else {
        return false
      }
    }
    return actual == expected
  }

  private func pwriteAll(_ data: Data, to fd: Int32, offset: UInt64) throws {
    try data.withUnsafeBytes { buffer in
      guard let baseAddress = buffer.baseAddress else { throw StoreError.ioFailure }
      var writtenTotal = 0
      while writtenTotal < buffer.count {
        let position = offset + UInt64(writtenTotal)
        let written = pwrite(
          fd,
          baseAddress.advanced(by: writtenTotal),
          buffer.count - writtenTotal,
          off_t(position)
        )
        if written < 0 && errno == EINTR { continue }
        guard written > 0 else { throw StoreError.ioFailure }
        writtenTotal += written
      }
    }
  }

  private func digestFile(_ fd: Int32, expectedSize: UInt64) throws -> String {
    var hasher = OfflineRuntimeSHA256()
    var offset: UInt64 = 0
    var buffer = [UInt8](repeating: 0, count: 64 * 1024)
    while offset < expectedSize {
      let remaining = expectedSize - offset
      let requested = Int(min(UInt64(buffer.count), remaining))
      let count = buffer.withUnsafeMutableBytes { rawBuffer in
        pread(fd, rawBuffer.baseAddress!, requested, off_t(offset))
      }
      if count < 0 && errno == EINTR { continue }
      guard count > 0 else { throw StoreError.wheelIncomplete }
      hasher.update(Data(buffer.prefix(count)))
      offset += UInt64(count)
    }
    return hasher.finalize()
  }

  func verifiesOwnership(requestData: Data) -> Bool {
    Self.mutationLock.lock()
    defer { Self.mutationLock.unlock() }
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .installWheels,
          let containerFD = try? openContainer() else {
      return false
    }
    defer { _ = close(containerFD) }
    guard let stagingFD = try? openDirectory(
      parentFD: containerFD,
      name: Self.stagingDirectoryName
    ) else {
      return false
    }
    defer { _ = close(stagingFD) }
    guard let stageFD = try? openDirectory(parentFD: stagingFD, name: request.stageID) else {
      return false
    }
    defer { _ = close(stageFD) }
    return markerMatches(stageFD: stageFD, requestData: requestData)
  }

  func discard(requestData: Data) throws -> Data {
    Self.mutationLock.lock()
    defer { Self.mutationLock.unlock() }
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .installWheels else {
      throw StoreError.invalidRequest
    }
    let containerFD = try openContainer()
    defer { _ = close(containerFD) }
    let stagingFD = try openDirectory(
      parentFD: containerFD,
      name: Self.stagingDirectoryName
    )
    defer { _ = close(stagingFD) }
    let stageFD = try openDirectory(parentFD: stagingFD, name: request.stageID)
    defer { _ = close(stageFD) }
    guard markerMatches(stageFD: stageFD, requestData: requestData) else {
      throw StoreError.ownerMarkerInvalid
    }

    guard matchesDirectoryAt(
      parentFD: stagingFD,
      name: request.stageID,
      directoryFD: stageFD
    ) else {
      throw StoreError.stageUnavailable
    }
    var removedEntries = 0
    try removeDirectoryContents(
      fd: stageFD,
      depth: 0,
      removedEntries: &removedEntries,
      skipName: Self.ownerMarkerName
    )
    guard markerMatches(stageFD: stageFD, requestData: requestData),
          matchesDirectoryAt(
            parentFD: stagingFD,
            name: request.stageID,
            directoryFD: stageFD
          ) else {
      throw StoreError.ownerMarkerInvalid
    }
    let markerRemoved = Self.ownerMarkerName.withCString {
      unlinkat(stageFD, $0, 0)
    }
    guard markerRemoved == 0 else { throw StoreError.ioFailure }
    let removed = request.stageID.withCString {
      unlinkat(stagingFD, $0, AT_REMOVEDIR)
    }
    guard removed == 0, fsync(stagingFD) == 0 else {
      throw StoreError.ioFailure
    }
    let response: [String: Any] = [
      "schema_version": OfflineRuntimeWorkerProtocol.protocolVersion,
      "stage_id": request.stageID,
      "status": "discarded",
    ]
    guard let data = try? JSONSerialization.data(withJSONObject: response, options: [.sortedKeys]),
          !data.isEmpty,
          data.count <= 512 else {
      throw StoreError.ioFailure
    }
    return data
  }

  private func markerMatches(stageFD: Int32, requestData: Data) -> Bool {
    let markerFD = Self.ownerMarkerName.withCString { name in
      openat(stageFD, name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard markerFD >= 0 else { return false }
    defer { _ = close(markerFD) }

    var markerMetadata = stat()
    guard fstat(markerFD, &markerMetadata) == 0,
          (markerMetadata.st_mode & S_IFMT) == S_IFREG,
          markerMetadata.st_uid == geteuid(),
          (markerMetadata.st_mode & 0o077) == 0,
          markerMetadata.st_nlink == 1,
          markerMetadata.st_size >= 1,
          markerMetadata.st_size <= Self.maximumOwnerMarkerBytes,
          let markerData = try? readBounded(
            markerFD,
            maximumBytes: Self.maximumOwnerMarkerBytes
          ) else {
      return false
    }
    return markerData == requestData
  }

  private func matchesDirectoryAt(
    parentFD: Int32,
    name: String,
    directoryFD: Int32
  ) -> Bool {
    var pathMetadata = stat()
    var descriptorMetadata = stat()
    let result = name.withCString {
      fstatat(parentFD, $0, &pathMetadata, AT_SYMLINK_NOFOLLOW)
    }
    guard result == 0,
          fstat(directoryFD, &descriptorMetadata) == 0,
          (pathMetadata.st_mode & S_IFMT) == S_IFDIR,
          (descriptorMetadata.st_mode & S_IFMT) == S_IFDIR else {
      return false
    }
    return pathMetadata.st_dev == descriptorMetadata.st_dev
      && pathMetadata.st_ino == descriptorMetadata.st_ino
  }

  private func ensureStageCapacity(_ stagingFD: Int32) throws {
    let scanFD = dup(stagingFD)
    guard scanFD >= 0, let directory = fdopendir(scanFD) else {
      if scanFD >= 0 { _ = close(scanFD) }
      throw StoreError.ioFailure
    }
    defer { _ = closedir(directory) }
    var count = 0
    while true {
      errno = 0
      guard let entry = readdir(directory) else {
        if errno != 0 { throw StoreError.ioFailure }
        break
      }
      let name = Self.directoryEntryName(entry)
      if name == "." || name == ".." { continue }
      count += 1
      guard count < Self.maximumActiveStages else {
        throw StoreError.stageLimitReached
      }
      var metadata = stat()
      let result = name.withCString {
        fstatat(stagingFD, $0, &metadata, AT_SYMLINK_NOFOLLOW)
      }
      guard result == 0,
            (metadata.st_mode & S_IFMT) == S_IFDIR,
            metadata.st_uid == geteuid(),
            (metadata.st_mode & 0o700) == 0o700,
            (metadata.st_mode & 0o077) == 0 else {
        throw StoreError.stageUnavailable
      }
    }
  }

  private func removeDirectoryContents(
    fd: Int32,
    depth: Int,
    removedEntries: inout Int,
    skipName: String? = nil
  ) throws {
    guard depth <= Self.maximumRemovalDepth else { throw StoreError.stageLimitReached }
    let scanFD = dup(fd)
    guard scanFD >= 0, let directory = fdopendir(scanFD) else {
      if scanFD >= 0 { _ = close(scanFD) }
      throw StoreError.ioFailure
    }
    defer { _ = closedir(directory) }

    while true {
      errno = 0
      guard let entry = readdir(directory) else {
        if errno != 0 { throw StoreError.ioFailure }
        break
      }
      let name = Self.directoryEntryName(entry)
      if name == "." || name == ".." || name == skipName { continue }
      removedEntries += 1
      guard removedEntries <= Self.maximumRemovalEntries else {
        throw StoreError.stageLimitReached
      }
      var metadata = stat()
      let statResult = name.withCString {
        fstatat(fd, $0, &metadata, AT_SYMLINK_NOFOLLOW)
      }
      guard statResult == 0 else { throw StoreError.ioFailure }

      if (metadata.st_mode & S_IFMT) == S_IFDIR {
        let childFD = name.withCString {
          openat(fd, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        }
        guard childFD >= 0 else { throw StoreError.stageUnavailable }
        var openedChildMetadata = stat()
        guard fstat(childFD, &openedChildMetadata) == 0,
              openedChildMetadata.st_dev == metadata.st_dev,
              openedChildMetadata.st_ino == metadata.st_ino else {
          _ = close(childFD)
          throw StoreError.stageUnavailable
        }
        do {
          try removeDirectoryContents(
            fd: childFD,
            depth: depth + 1,
            removedEntries: &removedEntries,
            skipName: nil
          )
        } catch {
          _ = close(childFD)
          throw error
        }
        _ = close(childFD)
        let result = name.withCString { unlinkat(fd, $0, AT_REMOVEDIR) }
        guard result == 0 else { throw StoreError.ioFailure }
      } else {
        let result = name.withCString { unlinkat(fd, $0, 0) }
        guard result == 0 else { throw StoreError.ioFailure }
      }
    }
  }

  private static func directoryEntryName(_ entry: UnsafeMutablePointer<dirent>) -> String {
    withUnsafePointer(to: &entry.pointee.d_name) { pointer in
      pointer.withMemoryRebound(to: CChar.self, capacity: Int(NAME_MAX)) {
        String(cString: $0)
      }
    }
  }

  private func openContainer() throws -> Int32 {
    var pathMetadata = stat()
    let lstatResult = containerURL.path.withCString { path in
      lstat(path, &pathMetadata)
    }
    guard lstatResult == 0,
          (pathMetadata.st_mode & S_IFMT) == S_IFDIR,
          pathMetadata.st_uid == geteuid(),
          (pathMetadata.st_mode & 0o022) == 0 else {
      throw StoreError.unsafeContainer
    }
    let fd = containerURL.path.withCString { path in
      open(path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard fd >= 0 else { throw StoreError.unsafeContainer }
    var openedMetadata = stat()
    guard fstat(fd, &openedMetadata) == 0,
          openedMetadata.st_dev == pathMetadata.st_dev,
          openedMetadata.st_ino == pathMetadata.st_ino,
          validateDirectoryFD(fd, requirePrivate: false) else {
      _ = close(fd)
      throw StoreError.unsafeContainer
    }
    return fd
  }

  private func openOrCreateDirectory(parentFD: Int32, name: String) throws -> Int32 {
    let result = name.withCString { mkdirat(parentFD, $0, mode_t(0o700)) }
    if result != 0 && errno != EEXIST { throw StoreError.ioFailure }
    return try openDirectory(parentFD: parentFD, name: name)
  }

  private func openDirectory(parentFD: Int32, name: String) throws -> Int32 {
    let fd = name.withCString { namePointer in
      openat(
        parentFD,
        namePointer,
        O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC
      )
    }
    guard fd >= 0 else { throw StoreError.stageUnavailable }
    guard validateDirectoryFD(fd, requirePrivate: true) else {
      _ = close(fd)
      throw StoreError.stageUnavailable
    }
    return fd
  }

  private func validateDirectoryFD(_ fd: Int32, requirePrivate: Bool) -> Bool {
    var metadata = stat()
    guard fstat(fd, &metadata) == 0,
          (metadata.st_mode & S_IFMT) == S_IFDIR,
          metadata.st_uid == geteuid() else {
      return false
    }
    let ownerAccess = (metadata.st_mode & 0o700) == 0o700
    return requirePrivate
      ? ownerAccess && (metadata.st_mode & 0o077) == 0
      : ownerAccess && (metadata.st_mode & 0o022) == 0
  }

  private func writeAll(_ data: Data, to fd: Int32) throws {
    try data.withUnsafeBytes { buffer in
      guard let baseAddress = buffer.baseAddress else { throw StoreError.ioFailure }
      var offset = 0
      while offset < buffer.count {
        let written = write(fd, baseAddress.advanced(by: offset), buffer.count - offset)
        if written < 0 && errno == EINTR { continue }
        guard written > 0 else { throw StoreError.ioFailure }
        offset += written
      }
    }
  }

  private func readBounded(_ fd: Int32, maximumBytes: Int) throws -> Data {
    var result = Data()
    var buffer = [UInt8](repeating: 0, count: min(4096, maximumBytes + 1))
    while result.count <= maximumBytes {
      let remaining = maximumBytes + 1 - result.count
      let count = buffer.withUnsafeMutableBytes { rawBuffer in
        read(fd, rawBuffer.baseAddress!, min(rawBuffer.count, remaining))
      }
      if count < 0 && errno == EINTR { continue }
      guard count >= 0 else { throw StoreError.ioFailure }
      if count == 0 { break }
      result.append(contentsOf: buffer.prefix(count))
    }
    guard result.count <= maximumBytes else { throw StoreError.ownerMarkerInvalid }
    return result
  }
}
