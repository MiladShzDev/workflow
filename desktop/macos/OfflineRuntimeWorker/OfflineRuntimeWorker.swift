import Darwin
import Foundation

enum OfflineRuntimeWorker {
  static let protocolVersion = 1
  static let identity = "managed-offline-runtime-worker"

  static func main(arguments: [String]) -> Never {
    // This binary is intentionally an identity probe only. It does not accept
    // install commands, paths, environment overrides, shell input or payloads.
    guard arguments.count == 2, arguments[1] == "--protocol-version" else {
      FileHandle.standardError.write(Data("unsupported worker invocation\n".utf8))
      exit(64)
    }

    let response = """
    {"schema_version":1,"worker":"managed-offline-runtime-worker","protocol_version":1,"execution_enabled":false}
    """
    FileHandle.standardOutput.write(Data(response.utf8))
    exit(EXIT_SUCCESS)
  }
}

OfflineRuntimeWorker.main(arguments: CommandLine.arguments)
