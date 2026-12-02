import Darwin
import Foundation

enum OfflineRuntimeWorker {
  static func main(arguments: [String]) -> Never {
    guard let response = OfflineRuntimeWorkerProtocol.response(arguments: arguments) else {
      FileHandle.standardError.write(Data("unsupported worker invocation\n".utf8))
      exit(64)
    }
    FileHandle.standardOutput.write(response)
    exit(EXIT_SUCCESS)
  }
}

@main
enum OfflineRuntimeWorkerMain {
  static func main() -> Never {
    OfflineRuntimeWorker.main(arguments: CommandLine.arguments)
  }
}
