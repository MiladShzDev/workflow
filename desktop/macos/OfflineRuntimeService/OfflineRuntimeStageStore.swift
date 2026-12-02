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
    case ioFailure
  }

  static let stagingDirectoryName = "offline-runtime-staging"
  static let ownerMarkerName = ".myagent-offline-runtime-owner.json"
  static let maximumOwnerMarkerBytes = OfflineRuntimeWorkerProtocol.maximumRequestBytes

  let containerURL: URL

  func prepare(requestData: Data) throws -> Data {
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

    do {
      try writeAll(requestData, to: markerFD)
      guard fsync(markerFD) == 0,
            fsync(stageFD) == 0,
            fsync(stagingFD) == 0 else {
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

  func verifiesOwnership(requestData: Data) -> Bool {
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
          markerMetadata.st_size <= Self.maximumOwnerMarkerBytes else {
      return false
    }

    guard let markerData = try? readBounded(
      markerFD,
      maximumBytes: Self.maximumOwnerMarkerBytes
    ) else {
      return false
    }
    return markerData == requestData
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
    guard validateDirectoryFD(fd, requirePrivate: false) else {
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
    return requirePrivate
      ? (metadata.st_mode & 0o077) == 0
      : (metadata.st_mode & 0o022) == 0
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
