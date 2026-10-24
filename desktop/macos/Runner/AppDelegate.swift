import Cocoa
import FlutterMacOS

@main
class AppDelegate: FlutterAppDelegate {
  private let backendChannelName = "com.myagent/backend-supervisor"
  private var backendProcess: Process?

  override func applicationDidFinishLaunching(_ notification: Notification) {
    super.applicationDidFinishLaunching(notification)

    guard let registrar = registrar(forPlugin: "BackendSupervisor") else {
      return
    }
    let channel = FlutterMethodChannel(
      name: backendChannelName,
      binaryMessenger: registrar.messenger
    )
    channel.setMethodCallHandler { [weak self] call, result in
      guard call.method == "startBackend" else {
        result(FlutterMethodNotImplemented)
        return
      }
      self?.startBackend(result: result)
    }
  }

  private func startBackend(result: @escaping FlutterResult) {
    if backendProcess?.isRunning == true {
      result(nil)
      return
    }

    guard let resources = Bundle.main.resourceURL else {
      result(FlutterError(code: "backend_bundle_unavailable",
                          message: "Application resources are unavailable.",
                          details: nil))
      return
    }
    let executable = resources.appendingPathComponent("backend/myagent-backend")
    var isDirectory: ObjCBool = false
    guard FileManager.default.fileExists(atPath: executable.path, isDirectory: &isDirectory),
          !isDirectory.boolValue,
          !isSymbolicLink(executable),
          FileManager.default.isExecutableFile(atPath: executable.path) else {
      result(FlutterError(code: "backend_executable_missing",
                          message: "The packaged backend executable is missing or unsafe.",
                          details: nil))
      return
    }

    do {
      let appStateRoot = try applicationStateRoot()
      let process = Process()
      process.executableURL = executable
      process.currentDirectoryURL = executable.deletingLastPathComponent()
      var childEnvironment = [
        "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
        "HOME": NSHomeDirectory(),
        "TMPDIR": NSTemporaryDirectory(),
        "MYAGENT_APP_STATE_ROOT": appStateRoot.path,
        "MYAGENT_MANAGED_RUNTIME_ROOT": appStateRoot.appendingPathComponent("runtimes").path
      ]
      // A missing or invalid release-owned resource intentionally leaves the variable
      // unset so the backend catalog endpoint fails closed. Never inherit this setting.
      if let acquisitionConfig = runtimeAcquisitionConfigJSON() {
        childEnvironment["MYAGENT_RUNTIME_ACQUISITION_CONFIG"] = acquisitionConfig
      }
      process.environment = childEnvironment
      process.standardInput = FileHandle.nullDevice
      process.standardOutput = FileHandle.nullDevice
      process.standardError = FileHandle.nullDevice
      process.terminationHandler = { [weak self] terminated in
        DispatchQueue.main.async {
          if self?.backendProcess === terminated {
            self?.backendProcess = nil
          }
        }
      }
      try process.run()
      backendProcess = process
      result(nil)
    } catch {
      result(FlutterError(code: "backend_launch_failed",
                          message: "The packaged backend could not be started.",
                          details: nil))
    }
  }

  private func runtimeAcquisitionConfigJSON() -> String? {
    guard let url = Bundle.main.resourceURL?.appendingPathComponent(
      "runtime-acquisition-config.json",
      isDirectory: false
    ) else {
      return nil
    }

    // The trust policy is release-owned bundle data, never an inherited environment
    // variable or user-writable application state. Reject links and non-regular files.
    guard !isSymbolicLink(url) else {
      return nil
    }
    do {
      let values = try url.resourceValues(forKeys: [.isRegularFileKey, .fileSizeKey])
      guard values.isRegularFile == true,
            let fileSize = values.fileSize,
            fileSize >= 0,
            fileSize <= 64 * 1024 else {
        return nil
      }

      let data = try Data(contentsOf: url, options: [.mappedIfSafe])
      guard data.count <= 64 * 1024,
            let text = String(data: data, encoding: .utf8),
            let json = try JSONSerialization.jsonObject(with: data, options: []) as? [String: Any],
            !json.isEmpty else {
        return nil
      }
      return text
    } catch {
      return nil
    }
  }

  private func applicationStateRoot() throws -> URL {
    guard let supportDirectory = FileManager.default.urls(
      for: .applicationSupportDirectory, in: .userDomainMask
    ).first else {
      throw NSError(domain: "MyAgentBackendSupervisor", code: 1)
    }
    let root = supportDirectory.appendingPathComponent("MyAgent", isDirectory: true)
    if FileManager.default.fileExists(atPath: root.path) {
      guard !isSymbolicLink(root) else {
        throw NSError(domain: "MyAgentBackendSupervisor", code: 2)
      }
      var isDirectory: ObjCBool = false
      guard FileManager.default.fileExists(atPath: root.path, isDirectory: &isDirectory),
            isDirectory.boolValue else {
        throw NSError(domain: "MyAgentBackendSupervisor", code: 3)
      }
    } else {
      try FileManager.default.createDirectory(
        at: root,
        withIntermediateDirectories: true,
        attributes: [.posixPermissions: 0o700]
      )
    }
    try FileManager.default.setAttributes(
      [.posixPermissions: 0o700],
      ofItemAtPath: root.path
    )
    return root
  }

  private func isSymbolicLink(_ url: URL) -> Bool {
    do {
      let values = try url.resourceValues(forKeys: [.isSymbolicLinkKey])
      return values.isSymbolicLink == true
    } catch {
      return true
    }
  }

  override func applicationWillTerminate(_ notification: Notification) {
    if let process = backendProcess, process.isRunning {
      process.terminate()
      process.waitUntilExit()
    }
    backendProcess = nil
    super.applicationWillTerminate(notification)
  }

  override func applicationShouldTerminateAfterLastWindowClosed(_ sender: NSApplication) -> Bool {
    return true
  }

  override func applicationSupportsSecureRestorableState(_ app: NSApplication) -> Bool {
    return true
  }
}
