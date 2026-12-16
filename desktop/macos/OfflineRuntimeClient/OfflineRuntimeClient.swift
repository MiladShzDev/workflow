import Darwin
import Foundation

private enum OfflineRuntimeClientError: Error {
  case invalidInvocation
  case invalidRequest
  case sourceWheelInvalid
  case outputManifestInvalid
  case outputEntryInvalid
  case outputChunkInvalid
  case outputDigestMismatch
  case transferFailed(String)
}

private enum OfflineRuntimeClientSource {
  static let maximumChunkBytes = OfflineRuntimeWorkerProtocol.maximumChunkBytes

  static func run(arguments: [String]) async -> Int32 {
    if arguments.count == 2 {
      guard arguments[1] == "--capabilities" else {
        return fail("invalid_invocation", code: 64)
      }
      do {
        let capabilities = try await OfflineRuntimeXPCClient().getCapabilities()
        let data = try OfflineRuntimeXPCClient.diagnosticJSONData(for: capabilities)
        try FileHandle.standardOutput.write(contentsOf: data)
        try FileHandle.standardOutput.write(contentsOf: Data([0x0a]))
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
          [
            "--transfer-wheelhouse", "--discard-stage",
            "--collect-runtime-output", "--execute-command",
          ].contains(arguments[1]) else {
      return fail("invalid_invocation", code: 64)
    }

    do {
      let requestData = try readFramedRequest()
      guard let request = OfflineRuntimeWorkerProtocol.decodeRequest(requestData),
            request.stageID == arguments[2],
            isRequestAllowed(command: arguments[1], request: request) else {
        throw OfflineRuntimeClientError.invalidRequest
      }

      switch arguments[1] {
      case "--transfer-wheelhouse":
        try await transferWheelhouse(requestData: requestData, request: request)
        let response: [String: Any] = [
          "schema_version": OfflineRuntimeWorkerProtocol.protocolVersion,
          "stage_id": request.stageID,
          "status": "verified",
        ]
        let data = try JSONSerialization.data(withJSONObject: response, options: [.sortedKeys])
        try FileHandle.standardOutput.write(contentsOf: data)
        try FileHandle.standardOutput.write(contentsOf: Data([0x0a]))
      case "--discard-stage":
        try requireInputEOF()
        let response = try await OfflineRuntimeXPCClient().discardStage(requestData: requestData)
        try FileHandle.standardOutput.write(contentsOf: response)
        try FileHandle.standardOutput.write(contentsOf: Data([0x0a]))
      case "--execute-command":
        try requireInputEOF()
        let response: Data
        do {
          response = try await OfflineRuntimeXPCClient().executeCommand(
            requestData: requestData
          )
        } catch {
          throw OfflineRuntimeClientError.transferFailed(
            "xpc_execute_\(OfflineRuntimeXPCClient.diagnosticErrorCode(for: error))"
          )
        }
        try FileHandle.standardOutput.write(contentsOf: response)
        try FileHandle.standardOutput.write(contentsOf: Data([0x0a]))
      case "--collect-runtime-output":
        try requireInputEOF()
        try await collectRuntimeOutput(requestData: requestData, request: request)
      default:
        throw OfflineRuntimeClientError.invalidInvocation
      }
      return 0
    } catch OfflineRuntimeClientError.invalidRequest {
      return fail("invalid_request", code: 65)
    } catch OfflineRuntimeClientError.sourceWheelInvalid {
      return fail("source_wheel_invalid", code: 66)
    } catch OfflineRuntimeClientError.outputManifestInvalid {
      return fail("runtime_output_manifest_invalid", code: 66)
    } catch OfflineRuntimeClientError.outputEntryInvalid {
      return fail("runtime_output_entry_invalid", code: 66)
    } catch OfflineRuntimeClientError.outputChunkInvalid {
      return fail("runtime_output_chunk_invalid", code: 67)
    } catch OfflineRuntimeClientError.outputDigestMismatch {
      return fail("runtime_output_digest_mismatch", code: 67)
    } catch OfflineRuntimeClientError.transferFailed(let reason) {
      return fail(reason, code: 67)
    } catch {
      return fail("xpc_stage_transfer_failed", code: 67)
    }
  }

  /// Tags a wheelhouse-transfer failure with the failing step and the fixed
  /// XPC error code (always a `[a-z0-9_]{1,48}` token). Diagnostics only.
  private static func transferFailure(stage: String, error: Error) -> Error {
    if error is OfflineRuntimeClientError { return error }
    return OfflineRuntimeClientError.transferFailed(
      "xpc_\(stage)_\(OfflineRuntimeXPCClient.diagnosticErrorCode(for: error))"
    )
  }

  private static func isRequestAllowed(
    command: String,
    request: OfflineRuntimeWorkerProtocol.Request
  ) -> Bool {
    switch command {
    case "--transfer-wheelhouse":
      return request.command == .installWheels && !request.wheels.isEmpty
    case "--discard-stage":
      return request.command == .installWheels
    case "--execute-command":
      return request.command != .probe
        && (request.command == .installWheels
          ? !request.wheels.isEmpty
          : request.wheels.isEmpty)
    case "--collect-runtime-output":
      return request.command == .validateEnvironment && request.wheels.isEmpty
    default:
      return false
    }
  }

  // Input frame: 4-byte big-endian JSON length, bounded JSON request, then
  // exactly the declared wheel bytes in descriptor order for transfer only.
  private static func readFramedRequest() throws -> Data {
    let prefix = try readExactly(4)
    guard let length = OfflineRuntimeStreamProtocol.headerLength(
      prefix: prefix,
      maximum: OfflineRuntimeStreamProtocol.maximumInputHeaderBytes
    ) else {
      throw OfflineRuntimeClientError.invalidRequest
    }
    return try readExactly(length)
  }

  private static func readExactly(_ count: Int) throws -> Data {
    guard count > 0 else { throw OfflineRuntimeClientError.invalidRequest }
    var data = Data()
    while data.count < count {
      let next = try FileHandle.standardInput.read(upToCount: count - data.count) ?? Data()
      guard !next.isEmpty else { throw OfflineRuntimeClientError.invalidRequest }
      data.append(next)
    }
    return data
  }

  private static func requireInputEOF() throws {
    let trailing = try FileHandle.standardInput.read(upToCount: 1) ?? Data()
    guard trailing.isEmpty else { throw OfflineRuntimeClientError.invalidRequest }
  }

  private static func transferWheelhouse(
    requestData: Data,
    request: OfflineRuntimeWorkerProtocol.Request
  ) async throws {
    guard let expectedBytes = OfflineRuntimeStreamProtocol.expectedWheelPayloadBytes(
      request: request
    ), expectedBytes <= OfflineRuntimeWorkerProtocol.maximumWheelhouseSizeBytes else {
      throw OfflineRuntimeClientError.invalidRequest
    }

    let client = OfflineRuntimeXPCClient()
    do {
      _ = try await client.prepareStage(requestData: requestData)
    } catch {
      throw transferFailure(stage: "prepare", error: error)
    }
    var stage = "write"
    do {
      for wheel in request.wheels {
        var offset: UInt64 = 0
        while offset < wheel.sizeBytes {
          let count = Int(min(
            UInt64(maximumChunkBytes),
            wheel.sizeBytes - offset
          ))
          let chunk = try readExactly(count)
          let nextOffset = offset + UInt64(chunk.count)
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
      try requireInputEOF()
      stage = "verify"
      _ = try await client.verifyStage(requestData: requestData)
    } catch {
      _ = try? await client.discardStage(requestData: requestData)
      throw transferFailure(stage: stage, error: error)
    }
  }

  private struct RuntimeOutputEntry {
    let path: String
    let sizeBytes: UInt64
    let sha256: String
  }

  // Output frame: 4-byte big-endian manifest length, the exact validated
  // XPC manifest, then file bytes concatenated in manifest entry order.
  // Directory entries contribute no payload. Backend reconstructs paths from
  // the manifest and validates every byte/hash before publishing its temp tree.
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
    let rawEntries = payload["entries"] as? [[String: Any]],
    let totalNumber = payload["total_bytes"] as? NSNumber,
    totalNumber.int64Value >= 0 else {
      throw OfflineRuntimeClientError.outputManifestInvalid
    }

    var entries = [RuntimeOutputEntry]()
    entries.reserveCapacity(rawEntries.count)
    var totalBytes: UInt64 = 0
    for raw in rawEntries {
      guard let path = raw["path"] as? String,
            OfflineRuntimeWorkerProtocol.isSafeRuntimeOutputPath(path),
            let type = raw["type"] as? String,
            let size = raw["size_bytes"] as? NSNumber,
            size.int64Value >= 0 else {
        throw OfflineRuntimeClientError.outputEntryInvalid
      }
      if type == "directory" {
        continue
      }
      guard type == "file",
            let digest = raw["sha256"] as? String,
            digest.range(of: "^[0-9a-f]{64}$", options: .regularExpression) != nil else {
        throw OfflineRuntimeClientError.outputEntryInvalid
      }
      let sizeBytes = size.uint64Value
      let (nextTotal, overflow) = totalBytes.addingReportingOverflow(sizeBytes)
      guard !overflow,
            nextTotal <= OfflineRuntimeWorkerProtocol.maximumRuntimeOutputBytes else {
        throw OfflineRuntimeClientError.outputEntryInvalid
      }
      totalBytes = nextTotal
      entries.append(RuntimeOutputEntry(path: path, sizeBytes: sizeBytes, sha256: digest))
    }
    guard totalBytes == totalNumber.uint64Value else {
      throw OfflineRuntimeClientError.outputManifestInvalid
    }

    guard let prefix = OfflineRuntimeStreamProtocol.headerPrefix(
      length: manifest.count,
      maximum: OfflineRuntimeStreamProtocol.maximumOutputHeaderBytes
    ) else {
      throw OfflineRuntimeClientError.outputManifestInvalid
    }
    try FileHandle.standardOutput.write(contentsOf: prefix)
    try FileHandle.standardOutput.write(contentsOf: manifest)

    for entry in entries {
      var offset: UInt64 = 0
      var hasher = OfflineRuntimeSHA256()
      while offset < entry.sizeBytes {
        let count = Int(min(
          UInt64(maximumChunkBytes),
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
        try FileHandle.standardOutput.write(contentsOf: chunk)
        offset += UInt64(chunk.count)
      }
      guard hasher.finalize() == entry.sha256 else {
        throw OfflineRuntimeClientError.outputDigestMismatch
      }
    }
  }

  private static func fail(_ reason: String, code: Int32) -> Int32 {
    FileHandle.standardError.write(Data((reason + "\n").utf8))
    return code
  }
}

@main
enum OfflineRuntimeClientMain {
  static func main() async {
    let status = await OfflineRuntimeClientSource.run(arguments: CommandLine.arguments)
    exit(status)
  }
}
