import AppKit
import ApplicationServices
import Foundation

func fail(_ reason: String, code: Int32 = 2) -> Never {
    FileHandle.standardError.write(Data(reason.utf8))
    exit(code)
}

guard CommandLine.arguments.count == 2,
      let rawPID = Int32(CommandLine.arguments[1]),
      rawPID > 0 else {
    fail("invalid_target_process")
}

let targetPID = pid_t(rawPID)
let input = FileHandle.standardInput.readDataToEndOfFile()
guard !input.isEmpty, input.count <= 16_384,
      let text = String(data: input, encoding: .utf8),
      !text.isEmpty else {
    fail("invalid_or_oversized_utf8_input")
}

let units = Array(text.utf16)
guard units.count <= 8_192 else {
    fail("unicode_input_exceeds_limit")
}

guard CGPreflightPostEventAccess() else {
    fail("accessibility_event_permission_required", code: 3)
}

guard let application = NSRunningApplication(processIdentifier: targetPID),
      !application.isTerminated,
      NSWorkspace.shared.frontmostApplication?.processIdentifier == targetPID else {
    fail("target_application_is_not_frontmost", code: 4)
}

guard let source = CGEventSource(stateID: .combinedSessionState) else {
    fail("keyboard_event_source_unavailable", code: 5)
}

var offset = 0
while offset < units.count {
    var end = min(offset + 20, units.count)
    if end < units.count {
        let last = units[end - 1]
        if last >= 0xD800 && last <= 0xDBFF {
            end -= 1
        }
    }
    guard end > offset else {
        fail("invalid_unicode_chunk_boundary", code: 6)
    }

    let chunk = Array(units[offset..<end])
    guard let keyDown = CGEvent(
        keyboardEventSource: source,
        virtualKey: 0,
        keyDown: true
    ) else {
        fail("keyboard_event_creation_failed", code: 7)
    }

    var mutableChunk = chunk
    mutableChunk.withUnsafeBufferPointer { buffer in
        CGEventKeyboardSetUnicodeString(
            keyDown,
            UInt32(buffer.count),
            buffer.baseAddress
        )
    }
    CGEventPostToPid(targetPID, keyDown)

    guard let keyUp = CGEvent(
        keyboardEventSource: source,
        virtualKey: 0,
        keyDown: false
    ) else {
        fail("keyboard_event_creation_failed", code: 7)
    }
    CGEventPostToPid(targetPID, keyUp)
    offset = end
}

print("\(rawPID):\(units.count)")
