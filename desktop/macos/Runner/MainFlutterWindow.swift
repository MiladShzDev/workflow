import Cocoa
import FlutterMacOS

class MainFlutterWindow: NSWindow {
  private let minimumWindowSize = NSSize(width: 1180, height: 720)

  override func awakeFromNib() {
    // Must run before the Flutter engine starts (see AppDelegate).
    AppDelegate.isolateOfflineRuntimeRelayStdoutIfNeeded()
    let flutterViewController = FlutterViewController()
    var windowFrame = self.frame

    self.minSize = minimumWindowSize
    windowFrame.size.width = max(windowFrame.size.width, minimumWindowSize.width)
    windowFrame.size.height = max(windowFrame.size.height, minimumWindowSize.height)

    self.contentViewController = flutterViewController
    self.setFrame(windowFrame, display: true)

    RegisterGeneratedPlugins(registry: flutterViewController)

    guard let appDelegate = NSApplication.shared.delegate as? AppDelegate else {
      assertionFailure("AppDelegate is unavailable; backend channel was not registered.")
      super.awakeFromNib()
      return
    }
    appDelegate.registerBackendChannel(
      binaryMessenger: flutterViewController.engine.binaryMessenger
    )

    super.awakeFromNib()
  }
}
