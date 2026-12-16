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
    case workerSequenceInvalid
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
          (metadata.st_mode & 0o777) == 0o600,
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
            (metadata.st_mode & 0o777) == 0o600,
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

  static let workerWorkspaceDirectoryName = "myagent-offline-runtime-worker"
  static let workerWorkspaceOwnerMarkerName = ".myagent-offline-runtime-worker-owner.json"
  static let workerExecutionStateName = ".myagent-offline-runtime-worker-state"

  // Copy only a fully verified App Group wheel stage into a new private
  // service-TMPDIR workspace. The Worker receives no App Group path and no
  // caller-selected filesystem location.
  func prepareWorkerWorkspace(
    requestData: Data,
    temporaryDirectory: URL = FileManager.default.temporaryDirectory
  ) throws -> URL {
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
    guard markerMatches(stageFD: stageFD, requestData: requestData),
          stageContainsExactInventory(stageFD: stageFD, request: request) else {
      throw StoreError.ownerMarkerInvalid
    }

    let temporaryFD = temporaryDirectory.path.withCString { path in
      open(path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard temporaryFD >= 0 else { throw StoreError.unsafeContainer }
    defer { _ = close(temporaryFD) }
    guard validateDirectoryFD(temporaryFD, requirePrivate: false) else {
      throw StoreError.unsafeContainer
    }

    let workspaceRootFD = try openOrCreateDirectory(
      parentFD: temporaryFD,
      name: Self.workerWorkspaceDirectoryName
    )
    defer { _ = close(workspaceRootFD) }
    try ensureStageCapacity(workspaceRootFD)

    let workspaceFD = try createPrivateDirectory(
      parentFD: workspaceRootFD,
      name: request.stageID
    )
    defer { _ = close(workspaceFD) }

    var ownerMarkerReady = false
    do {
      let markerFD = Self.workerWorkspaceOwnerMarkerName.withCString { name in
        openat(
          workspaceFD,
          name,
          O_WRONLY | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC,
          mode_t(0o600)
        )
      }
      guard markerFD >= 0 else { throw StoreError.ioFailure }
      defer { _ = close(markerFD) }
      guard fchmod(markerFD, mode_t(0o600)) == 0 else {
        throw StoreError.ioFailure
      }
      try writeAll(requestData, to: markerFD)
      guard fsync(markerFD) == 0 else { throw StoreError.ioFailure }
      ownerMarkerReady = true

      let wheelsFD = try createPrivateDirectory(parentFD: workspaceFD, name: "wheels")
      defer { _ = close(wheelsFD) }
      let temporaryWorkFD = try createPrivateDirectory(parentFD: workspaceFD, name: "tmp")
      defer { _ = close(temporaryWorkFD) }
      let homeFD = try createPrivateDirectory(parentFD: workspaceFD, name: "home")
      defer { _ = close(homeFD) }

      for wheel in request.wheels {
        try copyVerifiedWheel(
          wheel,
          from: stageFD,
          to: wheelsFD
        )
      }

      guard markerMatches(stageFD: stageFD, requestData: requestData),
            matchesDirectoryAt(
              parentFD: stagingFD,
              name: request.stageID,
              directoryFD: stageFD
            ),
            matchesDirectoryAt(
              parentFD: temporaryFD,
              name: Self.workerWorkspaceDirectoryName,
              directoryFD: workspaceRootFD
            ),
            fsync(wheelsFD) == 0,
            fsync(workspaceFD) == 0,
            fsync(workspaceRootFD) == 0,
            fsync(temporaryFD) == 0 else {
        throw StoreError.stageUnavailable
      }
    } catch {
      var removedEntries = 0
      if matchesDirectoryAt(
        parentFD: workspaceRootFD,
        name: request.stageID,
        directoryFD: workspaceFD
      ) {
        do {
          try removeDirectoryContents(
            fd: workspaceFD,
            depth: 0,
            removedEntries: &removedEntries,
            skipName: ownerMarkerReady ? Self.workerWorkspaceOwnerMarkerName : nil
          )
          if ownerMarkerReady {
            guard workerWorkspaceMarkerMatches(
              workspaceFD: workspaceFD,
              requestData: requestData
            ) else {
              throw StoreError.ownerMarkerInvalid
            }
            let markerRemoved = Self.workerWorkspaceOwnerMarkerName.withCString {
              unlinkat(workspaceFD, $0, 0)
            }
            guard markerRemoved == 0 else { throw StoreError.ioFailure }
          }
          _ = request.stageID.withCString {
            unlinkat(workspaceRootFD, $0, AT_REMOVEDIR)
          }
          _ = fsync(workspaceRootFD)
        } catch {
          // Keep the request owner marker whenever bounded cleanup is incomplete.
        }
      }
      throw error
    }

    guard let workspaceURL = OfflineRuntimeWorkerProtocol.workerWorkspaceURL(
      stageID: request.stageID,
      temporaryDirectory: temporaryDirectory
    ) else {
      throw StoreError.invalidRequest
    }
    return workspaceURL
  }

  func discardWorkerWorkspace(
    requestData: Data,
    temporaryDirectory: URL = FileManager.default.temporaryDirectory
  ) throws {
    Self.mutationLock.lock()
    defer { Self.mutationLock.unlock() }
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .installWheels else {
      throw StoreError.invalidRequest
    }

    let temporaryFD = temporaryDirectory.path.withCString { path in
      open(path, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard temporaryFD >= 0 else {
      if errno == ENOENT { return }
      throw StoreError.unsafeContainer
    }
    defer { _ = close(temporaryFD) }
    guard validateDirectoryFD(temporaryFD, requirePrivate: false) else {
      throw StoreError.unsafeContainer
    }

    let rootFD = Self.workerWorkspaceDirectoryName.withCString { name in
      openat(temporaryFD, name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard rootFD >= 0 else {
      if errno == ENOENT { return }
      throw StoreError.stageUnavailable
    }
    defer { _ = close(rootFD) }
    guard validateDirectoryFD(rootFD, requirePrivate: true),
          matchesDirectoryAt(
            parentFD: temporaryFD,
            name: Self.workerWorkspaceDirectoryName,
            directoryFD: rootFD
          ) else {
      throw StoreError.stageUnavailable
    }

    let workspaceFD = request.stageID.withCString { name in
      openat(rootFD, name, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard workspaceFD >= 0 else {
      if errno == ENOENT { return }
      throw StoreError.stageUnavailable
    }
    defer { _ = close(workspaceFD) }
    guard validateDirectoryFD(workspaceFD, requirePrivate: true),
          workerWorkspaceMarkerMatches(
            workspaceFD: workspaceFD,
            requestData: requestData
          ),
          matchesDirectoryAt(
            parentFD: rootFD,
            name: request.stageID,
            directoryFD: workspaceFD
          ) else {
      throw StoreError.ownerMarkerInvalid
    }

    let executionStateFD = Self.workerExecutionStateName.withCString {
      openat(workspaceFD, $0, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
    }
    if executionStateFD >= 0 {
      defer { _ = close(executionStateFD) }
      var stateMetadata = stat()
      var state: UInt8 = 0
      guard fstat(executionStateFD, &stateMetadata) == 0,
            (stateMetadata.st_mode & S_IFMT) == S_IFREG,
            stateMetadata.st_uid == geteuid(),
            stateMetadata.st_nlink == 1,
            (stateMetadata.st_mode & 0o777) == 0o600,
            stateMetadata.st_size == 1,
            withUnsafeMutablePointer(to: &state, {
              pread(executionStateFD, $0, 1, 0)
            }) == 1,
            state != 0x63, state != 0x69, state != 0x76 else {
        throw StoreError.workerSequenceInvalid
      }
    } else if errno != ENOENT {
      throw StoreError.workerSequenceInvalid
    }

    var removedEntries = 0
    try removeDirectoryContents(
      fd: workspaceFD,
      depth: 0,
      removedEntries: &removedEntries,
      skipName: Self.workerWorkspaceOwnerMarkerName
    )
    guard workerWorkspaceMarkerMatches(
      workspaceFD: workspaceFD,
      requestData: requestData
    ), matchesDirectoryAt(
      parentFD: rootFD,
      name: request.stageID,
      directoryFD: workspaceFD
    ) else {
      throw StoreError.ownerMarkerInvalid
    }
    let markerRemoved = Self.workerWorkspaceOwnerMarkerName.withCString {
      unlinkat(workspaceFD, $0, 0)
    }
    guard markerRemoved == 0,
          request.stageID.withCString({ unlinkat(rootFD, $0, AT_REMOVEDIR) }) == 0,
          fsync(rootFD) == 0 else {
      throw StoreError.ioFailure
    }
  }


  // Durable, fail-closed command sequencing. The state byte is written and
  // fsynced before Worker launch; an interrupted in-flight command is never
  // replayed automatically.
  func beginWorkerCommand(
    requestData: Data,
    temporaryDirectory: URL = FileManager.default.temporaryDirectory
  ) throws -> URL {
    Self.mutationLock.lock()
    defer { Self.mutationLock.unlock() }
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command != .probe else {
      throw StoreError.invalidRequest
    }

    let temporaryFD = temporaryDirectory.path.withCString {
      open($0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard temporaryFD >= 0 else { throw StoreError.stageUnavailable }
    defer { _ = close(temporaryFD) }
    guard validateDirectoryFD(temporaryFD, requirePrivate: false) else {
      throw StoreError.unsafeContainer
    }
    let rootFD = Self.workerWorkspaceDirectoryName.withCString {
      openat(temporaryFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard rootFD >= 0 else { throw StoreError.stageUnavailable }
    defer { _ = close(rootFD) }
    guard validateDirectoryFD(rootFD, requirePrivate: true),
          matchesDirectoryAt(
            parentFD: temporaryFD,
            name: Self.workerWorkspaceDirectoryName,
            directoryFD: rootFD
          ) else {
      throw StoreError.stageUnavailable
    }
    let workspaceFD = request.stageID.withCString {
      openat(rootFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard workspaceFD >= 0 else { throw StoreError.stageUnavailable }
    defer { _ = close(workspaceFD) }
    guard validateDirectoryFD(workspaceFD, requirePrivate: true),
          matchesDirectoryAt(parentFD: rootFD, name: request.stageID, directoryFD: workspaceFD),
          let ownerData = workerWorkspaceOwnerRequest(workspaceFD: workspaceFD),
          let owner = OfflineRuntimeWorkerProtocol.decodeRequest(ownerData),
          owner.command == .installWheels,
          owner.requestID == request.requestID,
          owner.stageID == request.stageID,
          owner.bundleFingerprint == request.bundleFingerprint,
          owner.timeoutSeconds == request.timeoutSeconds,
          (request.command == .installWheels
            ? request.wheels == owner.wheels
            : request.wheels.isEmpty) else {
      throw StoreError.ownerMarkerInvalid
    }

    let stateFD: Int32
    if request.command == .createEnvironment {
      stateFD = Self.workerExecutionStateName.withCString {
        openat(
          workspaceFD,
          $0,
          O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC,
          mode_t(0o600)
        )
      }
    } else {
      stateFD = Self.workerExecutionStateName.withCString {
        openat(workspaceFD, $0, O_RDWR | O_NOFOLLOW | O_CLOEXEC)
      }
    }
    guard stateFD >= 0 else { throw StoreError.workerSequenceInvalid }
    defer { _ = close(stateFD) }

    if request.command == .createEnvironment {
      guard fchmod(stateFD, mode_t(0o600)) == 0 else {
        throw StoreError.ioFailure
      }
    }
    var stateMetadata = stat()
    guard fstat(stateFD, &stateMetadata) == 0,
          (stateMetadata.st_mode & S_IFMT) == S_IFREG,
          stateMetadata.st_uid == geteuid(),
          stateMetadata.st_nlink == 1,
          (stateMetadata.st_mode & 0o777) == 0o600 else {
      throw StoreError.workerSequenceInvalid
    }

    let expected: UInt8
    let inProgress: UInt8
    switch request.command {
    case .probe:
      throw StoreError.invalidRequest
    case .createEnvironment:
      guard stateMetadata.st_size == 0 else { throw StoreError.workerSequenceInvalid }
      expected = 0
      inProgress = 0x63 // c
    case .installWheels:
      guard stateMetadata.st_size == 1 else { throw StoreError.workerSequenceInvalid }
      expected = 0x43 // C
      inProgress = 0x69 // i
    case .validateEnvironment:
      guard stateMetadata.st_size == 1 else { throw StoreError.workerSequenceInvalid }
      expected = 0x49 // I
      inProgress = 0x76 // v
    }

    if expected != 0 {
      var current: UInt8 = 0
      let count = withUnsafeMutablePointer(to: &current) {
        pread(stateFD, $0, 1, 0)
      }
      guard count == 1, current == expected else {
        throw StoreError.workerSequenceInvalid
      }
    }
    var next = inProgress
    let written = withUnsafePointer(to: &next) { pwrite(stateFD, $0, 1, 0) }
    guard written == 1,
          ftruncate(stateFD, 1) == 0,
          fsync(stateFD) == 0,
          fsync(workspaceFD) == 0,
          let workspaceURL = OfflineRuntimeWorkerProtocol.workerWorkspaceURL(
            stageID: request.stageID,
            temporaryDirectory: temporaryDirectory
          ) else {
      throw StoreError.ioFailure
    }
    return workspaceURL
  }

  func finishWorkerCommand(
    requestData: Data,
    succeeded: Bool,
    temporaryDirectory: URL = FileManager.default.temporaryDirectory
  ) throws {
    Self.mutationLock.lock()
    defer { Self.mutationLock.unlock() }
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command != .probe else {
      throw StoreError.invalidRequest
    }
    let temporaryFD = temporaryDirectory.path.withCString {
      open($0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard temporaryFD >= 0 else { throw StoreError.stageUnavailable }
    defer { _ = close(temporaryFD) }
    guard validateDirectoryFD(temporaryFD, requirePrivate: false) else {
      throw StoreError.unsafeContainer
    }
    let rootFD = Self.workerWorkspaceDirectoryName.withCString {
      openat(temporaryFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard rootFD >= 0 else { throw StoreError.stageUnavailable }
    defer { _ = close(rootFD) }
    guard validateDirectoryFD(rootFD, requirePrivate: true),
          matchesDirectoryAt(
            parentFD: temporaryFD,
            name: Self.workerWorkspaceDirectoryName,
            directoryFD: rootFD
          ) else {
      throw StoreError.stageUnavailable
    }
    let workspaceFD = request.stageID.withCString {
      openat(rootFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard workspaceFD >= 0 else { throw StoreError.stageUnavailable }
    defer { _ = close(workspaceFD) }
    guard validateDirectoryFD(workspaceFD, requirePrivate: true),
          matchesDirectoryAt(parentFD: rootFD, name: request.stageID, directoryFD: workspaceFD),
          let ownerData = workerWorkspaceOwnerRequest(workspaceFD: workspaceFD),
          let owner = OfflineRuntimeWorkerProtocol.decodeRequest(ownerData),
          owner.command == .installWheels,
          owner.requestID == request.requestID,
          owner.stageID == request.stageID,
          owner.bundleFingerprint == request.bundleFingerprint,
          owner.timeoutSeconds == request.timeoutSeconds,
          (request.command == .installWheels
            ? request.wheels == owner.wheels
            : request.wheels.isEmpty) else {
      throw StoreError.ownerMarkerInvalid
    }

    let stateFD = Self.workerExecutionStateName.withCString {
      openat(workspaceFD, $0, O_RDWR | O_NOFOLLOW | O_CLOEXEC)
    }
    guard stateFD >= 0 else { throw StoreError.workerSequenceInvalid }
    defer { _ = close(stateFD) }
    var metadata = stat()
    guard fstat(stateFD, &metadata) == 0,
          (metadata.st_mode & S_IFMT) == S_IFREG,
          metadata.st_uid == geteuid(),
          metadata.st_nlink == 1,
          (metadata.st_mode & 0o777) == 0o600,
          metadata.st_size == 1 else {
      throw StoreError.workerSequenceInvalid
    }
    let inProgress: UInt8
    let completed: UInt8
    switch request.command {
    case .probe:
      throw StoreError.invalidRequest
    case .createEnvironment:
      inProgress = 0x63 // c
      completed = 0x43 // C
    case .installWheels:
      inProgress = 0x69 // i
      completed = 0x49 // I
    case .validateEnvironment:
      inProgress = 0x76 // v
      completed = 0x56 // V
    }
    var current: UInt8 = 0
    let count = withUnsafeMutablePointer(to: &current) {
      pread(stateFD, $0, 1, 0)
    }
    guard count == 1, current == inProgress else {
      throw StoreError.workerSequenceInvalid
    }
    var next = succeeded ? completed : 0x46 // F = terminal failure
    let written = withUnsafePointer(to: &next) { pwrite(stateFD, $0, 1, 0) }
    guard written == 1, fsync(stateFD) == 0, fsync(workspaceFD) == 0 else {
      throw StoreError.ioFailure
    }
  }

  private func workerWorkspaceOwnerRequest(workspaceFD: Int32) -> Data? {
    let markerFD = Self.workerWorkspaceOwnerMarkerName.withCString {
      openat(workspaceFD, $0, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard markerFD >= 0 else { return nil }
    defer { _ = close(markerFD) }
    var metadata = stat()
    guard fstat(markerFD, &metadata) == 0,
          (metadata.st_mode & S_IFMT) == S_IFREG,
          metadata.st_uid == geteuid(),
          metadata.st_nlink == 1,
          (metadata.st_mode & 0o777) == 0o600,
          metadata.st_size >= 1,
          metadata.st_size <= Self.maximumOwnerMarkerBytes,
          let data = try? readBounded(markerFD, maximumBytes: Self.maximumOwnerMarkerBytes) else {
      return nil
    }
    return data
  }

  private func createPrivateDirectory(parentFD: Int32, name: String) throws -> Int32 {
    let created = name.withCString { mkdirat(parentFD, $0, mode_t(0o700)) }
    guard created == 0 else { throw StoreError.stageUnavailable }
    do {
      let descriptor = try openDirectory(parentFD: parentFD, name: name)
      guard fchmod(descriptor, mode_t(0o700)) == 0 else {
        _ = close(descriptor)
        throw StoreError.ioFailure
      }
      return descriptor
    } catch {
      _ = name.withCString { unlinkat(parentFD, $0, AT_REMOVEDIR) }
      throw error
    }
  }

  private func copyVerifiedWheel(
    _ wheel: OfflineRuntimeWorkerProtocol.WheelDescriptor,
    from sourceDirectoryFD: Int32,
    to destinationDirectoryFD: Int32
  ) throws {
    let sourceFD = wheel.filename.withCString { name in
      openat(sourceDirectoryFD, name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard sourceFD >= 0 else { throw StoreError.stageUnavailable }
    defer { _ = close(sourceFD) }

    var sourceBefore = stat()
    guard fstat(sourceFD, &sourceBefore) == 0,
          (sourceBefore.st_mode & S_IFMT) == S_IFREG,
          sourceBefore.st_uid == geteuid(),
          sourceBefore.st_nlink == 1,
          (sourceBefore.st_mode & 0o777) == 0o600,
          sourceBefore.st_size >= 0,
          UInt64(sourceBefore.st_size) == wheel.sizeBytes else {
      throw StoreError.invalidWheelChunk
    }

    let destinationFD = wheel.filename.withCString { name in
      openat(
        destinationDirectoryFD,
        name,
        O_RDWR | O_CREAT | O_EXCL | O_NOFOLLOW | O_CLOEXEC,
        mode_t(0o600)
      )
    }
    guard destinationFD >= 0 else { throw StoreError.ioFailure }
    defer { _ = close(destinationFD) }
    guard fchmod(destinationFD, mode_t(0o600)) == 0 else {
      throw StoreError.ioFailure
    }

    var hasher = OfflineRuntimeSHA256()
    var offset: UInt64 = 0
    var buffer = [UInt8](repeating: 0, count: 64 * 1024)
    while offset < wheel.sizeBytes {
      let requested = Int(min(UInt64(buffer.count), wheel.sizeBytes - offset))
      let count = buffer.withUnsafeMutableBytes { bytes in
        pread(sourceFD, bytes.baseAddress!, requested, off_t(offset))
      }
      if count < 0 && errno == EINTR { continue }
      guard count > 0 else { throw StoreError.wheelIncomplete }
      let chunk = Data(buffer.prefix(count))
      hasher.update(chunk)
      try writeAll(chunk, to: destinationFD)
      offset += UInt64(count)
    }

    var sourceAfter = stat()
    var destinationMetadata = stat()
    guard fstat(sourceFD, &sourceAfter) == 0,
          fstat(destinationFD, &destinationMetadata) == 0,
          sourceAfter.st_dev == sourceBefore.st_dev,
          sourceAfter.st_ino == sourceBefore.st_ino,
          (sourceAfter.st_mode & S_IFMT) == S_IFREG,
          sourceAfter.st_uid == geteuid(),
          sourceAfter.st_nlink == 1,
          (sourceAfter.st_mode & 0o777) == 0o600,
          sourceAfter.st_size == sourceBefore.st_size,
          destinationMetadata.st_uid == geteuid(),
          (destinationMetadata.st_mode & S_IFMT) == S_IFREG,
          destinationMetadata.st_nlink == 1,
          (destinationMetadata.st_mode & 0o777) == 0o600,
          destinationMetadata.st_size >= 0,
          UInt64(destinationMetadata.st_size) == wheel.sizeBytes,
          hasher.finalize() == wheel.sha256,
          (try? digestFile(sourceFD, expectedSize: wheel.sizeBytes)) == wheel.sha256,
          (try? digestFile(destinationFD, expectedSize: wheel.sizeBytes)) == wheel.sha256,
          fsync(destinationFD) == 0 else {
      throw StoreError.wheelDigestMismatch
    }
  }

  private func workerWorkspaceMarkerMatches(
    workspaceFD: Int32,
    requestData: Data
  ) -> Bool {
    let markerFD = Self.workerWorkspaceOwnerMarkerName.withCString { name in
      openat(workspaceFD, name, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard markerFD >= 0 else { return false }
    defer { _ = close(markerFD) }
    var metadata = stat()
    guard fstat(markerFD, &metadata) == 0,
          (metadata.st_mode & S_IFMT) == S_IFREG,
          metadata.st_uid == geteuid(),
          metadata.st_nlink == 1,
          (metadata.st_mode & 0o777) == 0o600,
          metadata.st_size >= 1,
          metadata.st_size <= Self.maximumOwnerMarkerBytes,
          let markerData = try? readBounded(
            markerFD,
            maximumBytes: Self.maximumOwnerMarkerBytes
          ) else {
      return false
    }
    return markerData == requestData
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


  private static let maximumRuntimeOutputEntries = 50_000
  private static let maximumRuntimeOutputDepth = 64
  private static let maximumRuntimeOutputBytes: UInt64 = 8 * 1024 * 1024 * 1024
  private static let maximumRuntimeOutputManifestBytes = 8 * 1024 * 1024

  // Produces a deterministic, bounded inventory only after the durable Worker
  // sequence reached Validate success. No path is accepted from a caller except
  // a relative file path in a subsequent bounded chunk request.
  func runtimeOutputManifest(
    requestData: Data,
    temporaryDirectory: URL = FileManager.default.temporaryDirectory
  ) throws -> Data {
    Self.mutationLock.lock()
    defer { Self.mutationLock.unlock() }
    let (workspaceFD, venvFD) = try openValidatedRuntimeOutput(
      requestData: requestData,
      temporaryDirectory: temporaryDirectory
    )
    defer { _ = close(workspaceFD); _ = close(venvFD) }

    var entries = [[String: Any]]()
    var totalBytes: UInt64 = 0
    try inventoryRuntimeDirectory(
      fd: venvFD,
      relativePath: "",
      entries: &entries,
      totalBytes: &totalBytes,
      depth: 0
    )
    guard !entries.isEmpty,
          entries.count <= Self.maximumRuntimeOutputEntries,
          let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData) else {
      throw StoreError.unexpectedStageEntry
    }
    let payload: [String: Any] = [
      "schema_version": OfflineRuntimeWorkerProtocol.runtimeOutputManifestVersion,
      "request_id": request.requestID,
      "stage_id": request.stageID,
      "bundle_fingerprint": request.bundleFingerprint,
      "entries": entries,
      "total_bytes": totalBytes,
    ]
    let data = try JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys])
    guard !data.isEmpty, data.count <= Self.maximumRuntimeOutputManifestBytes else {
      throw StoreError.unexpectedStageEntry
    }
    return data
  }

  func readRuntimeOutputChunk(
    requestData: Data,
    relativePath: String,
    offset: UInt64,
    length: Int,
    temporaryDirectory: URL = FileManager.default.temporaryDirectory
  ) throws -> Data {
    Self.mutationLock.lock()
    defer { Self.mutationLock.unlock() }
    guard length > 0,
          length <= OfflineRuntimeWorkerProtocol.maximumChunkBytes,
          let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .validateEnvironment else {
      throw StoreError.invalidRequest
    }
    let components = relativePath.split(separator: "/", omittingEmptySubsequences: false).map(String.init)
    guard !components.isEmpty,
          components.count <= Self.maximumRuntimeOutputDepth,
          components.allSatisfy(Self.isSafeRuntimePathComponent) else {
      throw StoreError.invalidRequest
    }

    let (workspaceFD, venvFD) = try openValidatedRuntimeOutput(
      requestData: requestData,
      temporaryDirectory: temporaryDirectory
    )
    defer { _ = close(workspaceFD); _ = close(venvFD) }

    var parentFD = venvFD
    var ownedParentFD: Int32 = -1
    defer { if ownedParentFD >= 0 { _ = close(ownedParentFD) } }
    for component in components.dropLast() {
      let childFD = component.withCString {
        openat(parentFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
      }
      guard childFD >= 0, Self.validateRuntimeDirectoryFD(childFD) else {
        if childFD >= 0 { _ = close(childFD) }
        throw StoreError.unexpectedStageEntry
      }
      var childMetadata = stat()
      var openedMetadata = stat()
      let matched = component.withCString({
        fstatat(parentFD, $0, &childMetadata, AT_SYMLINK_NOFOLLOW)
      }) == 0
        && fstat(childFD, &openedMetadata) == 0
        && (childMetadata.st_mode & S_IFMT) == S_IFDIR
        && childMetadata.st_dev == openedMetadata.st_dev
        && childMetadata.st_ino == openedMetadata.st_ino
      guard matched else {
        _ = close(childFD)
        throw StoreError.unexpectedStageEntry
      }
      if ownedParentFD >= 0 { _ = close(ownedParentFD) }
      ownedParentFD = childFD
      parentFD = childFD
    }

    let filename = components.last!
    let fileFD = filename.withCString {
      openat(parentFD, $0, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)
    }
    guard fileFD >= 0 else { throw StoreError.unexpectedStageEntry }
    defer { _ = close(fileFD) }
    var before = stat()
    guard fstat(fileFD, &before) == 0,
          (before.st_mode & S_IFMT) == S_IFREG,
          before.st_uid == geteuid(),
          before.st_nlink == 1,
          (before.st_mode & 0o7022) == 0,
          (before.st_mode & 0o400) != 0,
          before.st_size >= 0,
          UInt64(before.st_size) <= Self.maximumRuntimeOutputBytes,
          offset <= UInt64(before.st_size),
          UInt64(length) <= UInt64(before.st_size) - offset else {
      throw StoreError.unexpectedStageEntry
    }
    var data = Data(count: length)
    var count: Int
    repeat {
      count = data.withUnsafeMutableBytes { rawBuffer in
        pread(fileFD, rawBuffer.baseAddress!, length, off_t(offset))
      }
    } while count < 0 && errno == EINTR
    guard count == length else { throw StoreError.wheelIncomplete }
    var after = stat()
    guard fstat(fileFD, &after) == 0,
          before.st_dev == after.st_dev,
          before.st_ino == after.st_ino,
          before.st_size == after.st_size,
          before.st_mtimespec.tv_sec == after.st_mtimespec.tv_sec,
          before.st_mtimespec.tv_nsec == after.st_mtimespec.tv_nsec,
          before.st_ctimespec.tv_sec == after.st_ctimespec.tv_sec,
          before.st_ctimespec.tv_nsec == after.st_ctimespec.tv_nsec else {
      throw StoreError.unexpectedStageEntry
    }
    return data
  }

  private func openValidatedRuntimeOutput(
    requestData: Data,
    temporaryDirectory: URL
  ) throws -> (workspaceFD: Int32, venvFD: Int32) {
    guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
          request.command == .validateEnvironment,
          request.wheels.isEmpty else {
      throw StoreError.invalidRequest
    }
    let temporaryFD = temporaryDirectory.path.withCString {
      open($0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard temporaryFD >= 0 else { throw StoreError.stageUnavailable }
    defer { _ = close(temporaryFD) }
    let rootFD = Self.workerWorkspaceDirectoryName.withCString {
      openat(temporaryFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard rootFD >= 0 else { throw StoreError.stageUnavailable }
    defer { _ = close(rootFD) }
    guard validateDirectoryFD(rootFD, requirePrivate: true),
          matchesDirectoryAt(
            parentFD: temporaryFD,
            name: Self.workerWorkspaceDirectoryName,
            directoryFD: rootFD
          ) else {
      throw StoreError.stageUnavailable
    }
    let workspaceFD = request.stageID.withCString {
      openat(rootFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard workspaceFD >= 0 else { throw StoreError.stageUnavailable }
    guard validateDirectoryFD(workspaceFD, requirePrivate: true),
          matchesDirectoryAt(parentFD: rootFD, name: request.stageID, directoryFD: workspaceFD),
          let ownerData = workerWorkspaceOwnerRequest(workspaceFD: workspaceFD),
          let owner = OfflineRuntimeWorkerProtocol.decodeRequest(ownerData),
          owner.command == .installWheels,
          owner.requestID == request.requestID,
          owner.stageID == request.stageID,
          owner.bundleFingerprint == request.bundleFingerprint,
          owner.timeoutSeconds == request.timeoutSeconds else {
      _ = close(workspaceFD)
      throw StoreError.ownerMarkerInvalid
    }

    let stateFD = Self.workerExecutionStateName.withCString {
      openat(workspaceFD, $0, O_RDONLY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard stateFD >= 0 else {
      _ = close(workspaceFD)
      throw StoreError.workerSequenceInvalid
    }
    defer { _ = close(stateFD) }
    var stateMetadata = stat()
    var state: UInt8 = 0
    guard fstat(stateFD, &stateMetadata) == 0,
          (stateMetadata.st_mode & S_IFMT) == S_IFREG,
          stateMetadata.st_uid == geteuid(),
          stateMetadata.st_nlink == 1,
          (stateMetadata.st_mode & 0o777) == 0o600,
          stateMetadata.st_size == 1,
          withUnsafeMutablePointer(to: &state, {
            pread(stateFD, $0, 1, 0)
          }) == 1,
          state == 0x56 else {
      _ = close(workspaceFD)
      throw StoreError.workerSequenceInvalid
    }

    let runtimeFD = "runtime".withCString {
      openat(workspaceFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard runtimeFD >= 0,
          Self.validateRuntimeDirectoryFD(runtimeFD),
          matchesDirectoryAt(parentFD: workspaceFD, name: "runtime", directoryFD: runtimeFD) else {
      if runtimeFD >= 0 { _ = close(runtimeFD) }
      _ = close(workspaceFD)
      throw StoreError.stageUnavailable
    }
    defer { _ = close(runtimeFD) }
    let venvFD = "venv".withCString {
      openat(runtimeFD, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
    }
    guard venvFD >= 0,
          Self.validateRuntimeDirectoryFD(venvFD),
          matchesDirectoryAt(parentFD: runtimeFD, name: "venv", directoryFD: venvFD) else {
      if venvFD >= 0 { _ = close(venvFD) }
      _ = close(workspaceFD)
      throw StoreError.stageUnavailable
    }
    return (workspaceFD, venvFD)
  }

  private func inventoryRuntimeDirectory(
    fd: Int32,
    relativePath: String,
    entries: inout [[String: Any]],
    totalBytes: inout UInt64,
    depth: Int
  ) throws {
    guard depth <= Self.maximumRuntimeOutputDepth else {
      throw StoreError.unexpectedStageEntry
    }
    let duplicateFD = dup(fd)
    guard duplicateFD >= 0, let directory = fdopendir(duplicateFD) else {
      if duplicateFD >= 0 { _ = close(duplicateFD) }
      throw StoreError.ioFailure
    }
    defer { closedir(directory) }
    var names = [String]()
    while true {
      errno = 0
      guard let entry = readdir(directory) else {
        if errno != 0 { throw StoreError.ioFailure }
        break
      }
      let name = Self.directoryEntryName(entry)
      if name == "." || name == ".." { continue }
      guard Self.isSafeRuntimePathComponent(name) else {
        throw StoreError.unexpectedStageEntry
      }
      names.append(name)
      guard names.count <= Self.maximumRuntimeOutputEntries else {
        throw StoreError.unexpectedStageEntry
      }
    }
    names.sort()
    for name in names {
      let path = relativePath.isEmpty ? name : "\(relativePath)/\(name)"
      var metadata = stat()
      guard name.withCString({
        fstatat(fd, $0, &metadata, AT_SYMLINK_NOFOLLOW)
      }) == 0,
      metadata.st_uid == geteuid(),
      (metadata.st_mode & 0o7022) == 0 else {
        throw StoreError.unexpectedStageEntry
      }
      let kind = metadata.st_mode & S_IFMT
      if kind == S_IFDIR {
        let childFD = name.withCString {
          openat(fd, $0, O_RDONLY | O_DIRECTORY | O_NOFOLLOW | O_CLOEXEC)
        }
        guard childFD >= 0, Self.validateRuntimeDirectoryFD(childFD) else {
          if childFD >= 0 { _ = close(childFD) }
          throw StoreError.unexpectedStageEntry
        }
        do {
          defer { _ = close(childFD) }
          var opened = stat()
          guard fstat(childFD, &opened) == 0,
                opened.st_dev == metadata.st_dev,
                opened.st_ino == metadata.st_ino,
                opened.st_mode == metadata.st_mode else {
            throw StoreError.unexpectedStageEntry
          }
          entries.append([
            "path": path,
            "type": "directory",
            "mode": Int(metadata.st_mode & 0o777),
            "size_bytes": 0,
            "sha256": "",
          ])
          guard entries.count <= Self.maximumRuntimeOutputEntries else {
            throw StoreError.unexpectedStageEntry
          }
          try inventoryRuntimeDirectory(
            fd: childFD,
            relativePath: path,
            entries: &entries,
            totalBytes: &totalBytes,
            depth: depth + 1
          )
        }
      } else if kind == S_IFREG {
        guard metadata.st_nlink == 1,
              (metadata.st_mode & 0o400) != 0,
              metadata.st_size >= 0,
              UInt64(metadata.st_size) <= Self.maximumRuntimeOutputBytes,
              totalBytes <= Self.maximumRuntimeOutputBytes - UInt64(metadata.st_size) else {
          throw StoreError.unexpectedStageEntry
        }
        let fileFD = name.withCString {
          openat(fd, $0, O_RDONLY | O_NOFOLLOW | O_NONBLOCK | O_CLOEXEC)
        }
        guard fileFD >= 0 else { throw StoreError.unexpectedStageEntry }
        do {
          defer { _ = close(fileFD) }
          var opened = stat()
          guard fstat(fileFD, &opened) == 0,
                opened.st_dev == metadata.st_dev,
                opened.st_ino == metadata.st_ino,
                opened.st_mode == metadata.st_mode,
                opened.st_size == metadata.st_size else {
            throw StoreError.unexpectedStageEntry
          }
          let digest = try digestFile(fileFD, expectedSize: UInt64(metadata.st_size))
          var after = stat()
          guard fstat(fileFD, &after) == 0,
                opened.st_dev == after.st_dev,
                opened.st_ino == after.st_ino,
                opened.st_mode == after.st_mode,
                opened.st_size == after.st_size,
                opened.st_mtimespec.tv_sec == after.st_mtimespec.tv_sec,
                opened.st_mtimespec.tv_nsec == after.st_mtimespec.tv_nsec,
                opened.st_ctimespec.tv_sec == after.st_ctimespec.tv_sec,
                opened.st_ctimespec.tv_nsec == after.st_ctimespec.tv_nsec else {
            throw StoreError.unexpectedStageEntry
          }
          totalBytes += UInt64(metadata.st_size)
          entries.append([
            "path": path,
            "type": "file",
            "mode": Int(metadata.st_mode & 0o777),
            "size_bytes": UInt64(metadata.st_size),
            "sha256": digest,
          ])
          guard entries.count <= Self.maximumRuntimeOutputEntries else {
            throw StoreError.unexpectedStageEntry
          }
        }
      } else {
        // Reject symlinks, sockets, FIFOs, devices and all other special entries.
        throw StoreError.unexpectedStageEntry
      }
    }
  }

  private static func isSafeRuntimePathComponent(_ value: String) -> Bool {
    !value.isEmpty && value != "." && value != ".."
      && value.utf8.count <= 255
      && !value.contains("/")
      && !value.contains("\\")
      && !value.unicodeScalars.contains(where: { $0.value == 0 })
  }

  private static func validateRuntimeDirectoryFD(_ fd: Int32) -> Bool {
    var metadata = stat()
    return fstat(fd, &metadata) == 0
      && (metadata.st_mode & S_IFMT) == S_IFDIR
      && metadata.st_uid == geteuid()
      && (metadata.st_mode & 0o7022) == 0
      && (metadata.st_mode & 0o500) == 0o500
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
          (markerMetadata.st_mode & 0o777) == 0o600,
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
            (metadata.st_mode & 0o777) == 0o700 else {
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
      ? (metadata.st_mode & 0o777) == 0o700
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
