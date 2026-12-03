import Darwin
import Foundation
import Security

enum OfflineRuntimeWorker {
  private static func effectiveEntitlement(_ task: SecTask, _ name: String) -> Bool {
    guard let value = SecTaskCopyValueForEntitlement(task, name as CFString, nil) else {
      return false
    }
    return (value as? Bool) == true
  }

  static func main(arguments: [String]) -> Never {
    guard let task = SecTaskCreateFromSelf(nil) else {
      FileHandle.standardError.write(Data("worker entitlement probe unavailable\n".utf8))
      exit(78)
    }
    let response = OfflineRuntimeWorkerProtocol.response(
      arguments: arguments,
      sandboxEnabled: effectiveEntitlement(task, "com.apple.security.app-sandbox"),
      sandboxInherited: effectiveEntitlement(task, "com.apple.security.inherit"),
      networkClientEnabled: effectiveEntitlement(task, "com.apple.security.network.client"),
      managedPythonRuntimeReady: OfflineRuntimeWorkerProtocol.managedPythonRuntimeLaunches(
        workerExecutableURL: URL(fileURLWithPath: arguments[0])
      )
    )
    guard let response else {
      FileHandle.standardError.write(Data("unsupported worker invocation\n".utf8))
      exit(64)
    }
    FileHandle.standardOutput.write(response)
    exit(EXIT_SUCCESS)
  }
}

@main
enum OfflineRuntimeWorkerMain {
  static func main() {
    OfflineRuntimeWorker.main(arguments: CommandLine.arguments)
  }
}
