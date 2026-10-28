import Cocoa
import FlutterMacOS

@main
class AppDelegate: FlutterAppDelegate {
  private let backendChannelName = "com.myagent/backend-supervisor"
  private var backendChannel: FlutterMethodChannel?
  private var backendProcess: Process?

  override func applicationDidFinishLaunching(_ notification: Notification) {
    super.applicationDidFinishLaunching(notification)
  }

  // Register against the actual Flutter engine created by MainFlutterWindow.
  // FlutterAppDelegate is not itself a FlutterPluginRegistry.
  func registerBackendChannel(binaryMessenger: FlutterBinaryMessenger) {
    let channel = FlutterMethodChannel(
      name: backendChannelName,
      binaryMessenger: binaryMessenger
    )
    backendChannel = channel
    channel.setMethodCallHandler { [weak self] call, result in
      if call.method == "getAppBundlePath" {
        result(Bundle.main.bundleURL.path)
        return
      }
      guard call.method == "startBackend" else {
        result(FlutterMethodNotImplemented)
        return
      }
      guard let self else {
        result(FlutterError(
          code: "backend_supervisor_unavailable",
          message: "The backend supervisor is unavailable.",
          details: nil
        ))
        return
      }
      self.startBackend(result: result)
    }
  }

  private func startBackend(result: @escaping FlutterResult) {
    if backendProcess?.isRunning == true {
      result(nil)
      return
    }

    #if DEBUG
    // In a source checkout, run the existing backend virtualenv directly. This
    // keeps Flutter development self-contained and passes the same private
    // application-state root used by packaged macOS builds. No dependency is
    // installed or downloaded here.
    guard let development = DevelopmentBackendLocator.locate(startingAt: [
      Bundle.main.bundleURL,
      URL(fileURLWithPath: FileManager.default.currentDirectoryPath)
    ]) else {
      result(FlutterError(
        code: "development_backend_not_found",
        message: "Could not locate backend/main.py and backend/.venv/bin/python from the source checkout.",
        details: nil
      ))
      return
    }
    do {
        let appStateRoot = try applicationStateRoot()
        let process = Process()
        process.executableURL = development.python
        process.arguments = [
          "-m", "uvicorn", "main:app",
          "--host", "127.0.0.1", "--port", "8765"
        ]
        process.currentDirectoryURL = development.backendRoot
        var childEnvironment = [
          "PATH": "/usr/bin:/bin:/usr/sbin:/sbin",
          "HOME": NSHomeDirectory(),
          "TMPDIR": NSTemporaryDirectory(),
          "PYTHONPATH": development.backendRoot.path,
          "MYAGENT_APP_STATE_ROOT": appStateRoot.path,
          "MYAGENT_APP_BUNDLE_PATH": Bundle.main.bundleURL.path,
          "MYAGENT_MANAGED_RUNTIME_ROOT": appStateRoot.appendingPathComponent("runtimes").path,
          "MYAGENT_MODEL_STORE_ROOT": appStateRoot.appendingPathComponent("models").path
        ]
        // Keep development and packaged backend behavior aligned: only a bounded
        // app-bundled config can enable catalog access. Never inherit trust settings
        // from the developer shell or accept a user-editable endpoint/key here.
        let acquisitionConfigURL = Bundle.main.resourceURL?.appendingPathComponent(
          "runtime-acquisition-config.json",
          isDirectory: false
        )
        if let acquisitionConfig = RuntimeAcquisitionConfigResource.read(from: acquisitionConfigURL) {
          childEnvironment["MYAGENT_RUNTIME_ACQUISITION_CONFIG"] = acquisitionConfig
        }
        process.environment = childEnvironment
        process.standardInput = FileHandle.nullDevice
        // In Debug, inherit the launching terminal so Uvicorn startup errors
        // are immediately visible during `flutter run -d macos`.
        process.standardOutput = FileHandle.standardOutput
        process.standardError = FileHandle.standardError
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
        return
      } catch {
        result(FlutterError(
          code: "development_backend_launch_failed",
          message: "The source-checkout backend could not be started.",
          details: nil
        ))
        return
      }
    #endif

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
          "MYAGENT_APP_BUNDLE_PATH": Bundle.main.bundleURL.path,
        "MYAGENT_MANAGED_RUNTIME_ROOT": appStateRoot.appendingPathComponent("runtimes").path
      ]
      // A missing or invalid release-owned resource intentionally leaves the variable
      // unset so the backend catalog endpoint fails closed. Never inherit this setting.
      let acquisitionConfigURL = Bundle.main.resourceURL?.appendingPathComponent(
        "runtime-acquisition-config.json",
        isDirectory: false
      )
      if let acquisitionConfig = RuntimeAcquisitionConfigResource.read(from: acquisitionConfigURL) {
        childEnvironment["MYAGENT_RUNTIME_ACQUISITION_CONFIG"] = acquisitionConfig
      }
      process.environment = childEnvironment
      process.standardInput = FileHandle.nullDevice
      let logHandles = try backendLogHandles(appStateRoot: appStateRoot)
      process.standardOutput = logHandles.stdout
      process.standardError = logHandles.stderr
      process.terminationHandler = { [weak self, stdoutLog = logHandles.stdout, stderrLog = logHandles.stderr] terminated in
        try? stdoutLog.close()
        try? stderrLog.close()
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

  // Keep backend startup failures inspectable instead of discarding Python/Uvicorn output.
  // Logs live in the app's private Application Support area.
  private func backendLogHandles(appStateRoot: URL) throws -> (stdout: FileHandle, stderr: FileHandle) {
    let fileManager = FileManager.default
    let logDirectory = appStateRoot.appendingPathComponent("logs", isDirectory: true)
    if fileManager.fileExists(atPath: logDirectory.path) {
      guard !isSymbolicLink(logDirectory) else {
        throw NSError(domain: "MyAgentBackendSupervisor", code: 10)
      }
      var isDirectory: ObjCBool = false
      guard fileManager.fileExists(atPath: logDirectory.path, isDirectory: &isDirectory),
            isDirectory.boolValue else {
        throw NSError(domain: "MyAgentBackendSupervisor", code: 11)
      }
    } else {
      try fileManager.createDirectory(
        at: logDirectory,
        withIntermediateDirectories: true,
        attributes: [.posixPermissions: 0o700]
      )
    }
    try fileManager.setAttributes([.posixPermissions: 0o700], ofItemAtPath: logDirectory.path)

    func openLog(_ name: String) throws -> FileHandle {
      let url = logDirectory.appendingPathComponent(name, isDirectory: false)
      if fileManager.fileExists(atPath: url.path) {
        guard !isSymbolicLink(url) else {
          throw NSError(domain: "MyAgentBackendSupervisor", code: 12)
        }
        var isDirectory: ObjCBool = false
        guard fileManager.fileExists(atPath: url.path, isDirectory: &isDirectory),
              !isDirectory.boolValue else {
          throw NSError(domain: "MyAgentBackendSupervisor", code: 13)
        }
      } else if !fileManager.createFile(
        atPath: url.path,
        contents: Data(),
        attributes: [.posixPermissions: 0o600]
      ) {
        throw NSError(domain: "MyAgentBackendSupervisor", code: 14)
      }
      try fileManager.setAttributes([.posixPermissions: 0o600], ofItemAtPath: url.path)
      let handle = try FileHandle(forWritingTo: url)
      try handle.seekToEnd()
      return handle
    }

    return (try openLog("backend.stdout.log"), try openLog("backend.stderr.log"))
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


#if DEBUG
enum DevelopmentBackendLocator {
  static func locate(
    startingAt roots: [URL],
    fileManager: FileManager = .default
  ) -> (backendRoot: URL, python: URL)? {
    var candidates = roots
    var visited = Set<String>()

    // Flutter/Xcode may launch the debug app with different working
    // directories. Walk ancestors rather than assuming a fixed build path.
    while !candidates.isEmpty {
      let standardized = candidates.removeFirst().standardizedFileURL
      guard visited.insert(standardized.path).inserted else { continue }

      let backendRoot = standardized.appendingPathComponent("backend", isDirectory: true)
      let mainModule = backendRoot.appendingPathComponent("main.py")
      let python = backendRoot.appendingPathComponent(".venv/bin/python")
      if fileManager.fileExists(atPath: mainModule.path),
         isRegularNonSymlinkFile(mainModule, fileManager: fileManager),
         isExecutablePython(python, fileManager: fileManager) {
        return (backendRoot, python)
      }

      let parent = standardized.deletingLastPathComponent()
      if parent.path != standardized.path {
        candidates.append(parent)
      }
    }
    return nil
  }

  // Python virtual environments commonly expose bin/python as a symlink
  // to the base interpreter. Accept that standard layout, but require the
  // resolved target to be a regular executable file before launching it.
  private static func isExecutablePython(
    _ url: URL,
    fileManager: FileManager
  ) -> Bool {
    guard fileManager.fileExists(atPath: url.path),
          fileManager.isExecutableFile(atPath: url.path) else {
      return false
    }
    let resolved = url.resolvingSymlinksInPath().standardizedFileURL
    do {
      let values = try resolved.resourceValues(forKeys: [.isRegularFileKey])
      return values.isRegularFile == true &&
        fileManager.isExecutableFile(atPath: resolved.path)
    } catch {
      return false
    }
  }

  private static func isRegularNonSymlinkFile(
    _ url: URL,
    fileManager: FileManager
  ) -> Bool {
    do {
      let values = try url.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey])
      return values.isRegularFile == true && values.isSymbolicLink != true
    } catch {
      return false
    }
  }
}
#endif
