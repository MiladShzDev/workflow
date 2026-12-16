import AppKit
import ApplicationServices
import Darwin
import Foundation

func executablePath(for pid: pid_t) -> String? {
    // proc_pidpath's size macro is a C macro unavailable to Swift; 4 KiB
    // safely exceeds the macOS PROC_PIDPATHINFO_MAXSIZE bound.
    var buffer = [CChar](repeating: 0, count: 4_096)
    let length = buffer.withUnsafeMutableBufferPointer { pointer -> Int32 in
        guard let baseAddress = pointer.baseAddress else { return 0 }
        return proc_pidpath(pid, baseAddress, UInt32(pointer.count))
    }
    guard length > 0 else { return nil }
    return String(cString: buffer)
}

let arguments = Array(CommandLine.arguments.dropFirst())
let requestPrompt = arguments == ["--request-accessibility"]
guard arguments.isEmpty || requestPrompt else {
    FileHandle.standardError.write(Data("unsupported_argument".utf8))
    exit(2)
}

let trusted: Bool
if requestPrompt {
    let options = [
        kAXTrustedCheckOptionPrompt.takeUnretainedValue() as String: true
    ] as CFDictionary
    trusted = AXIsProcessTrustedWithOptions(options)
} else {
    trusted = AXIsProcessTrusted()
}

let pid = getpid()
let parentPID = getppid()
let parentApplication = NSRunningApplication(processIdentifier: parentPID)
let payload: [String: Any] = [
    "schema_version": 1,
    "pid": Int(pid),
    "parent_pid": Int(parentPID),
    "process_path": executablePath(for: pid) as Any? ?? NSNull(),
    "parent_process_path": executablePath(for: parentPID) as Any? ?? NSNull(),
    "parent_bundle_identifier": parentApplication?.bundleIdentifier as Any? ?? NSNull(),
    "helper_script_path": CommandLine.arguments.first ?? "",
    "accessibility_trusted": trusted,
    "prompt_requested": requestPrompt,
    "automation_status": "not_checked"
]

guard let data = try? JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys]),
      let output = String(data: data, encoding: .utf8) else {
    FileHandle.standardError.write(Data("preflight_result_encoding_failed".utf8))
    exit(3)
}
print(output)
