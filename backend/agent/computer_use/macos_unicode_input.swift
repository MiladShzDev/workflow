import AppKit
import ApplicationServices
import Foundation

func fail(_ reason: String, code: Int32 = 2) -> Never {
    FileHandle.standardError.write(Data(reason.utf8))
    exit(code)
}

let input = FileHandle.standardInput.readDataToEndOfFile()
guard !input.isEmpty, input.count <= 32_768,
      let object = try? JSONSerialization.jsonObject(with: input),
      let payload = object as? [String: Any],
      Set(payload.keys) == Set([
          "target_application", "text", "expected_process_id",
          "expected_process_instance_id", "expected_window_id",
          "expected_element_id", "expected_role", "expected_label",
          "expected_ax_identifier"
      ]),
      let targetApplication = payload["target_application"] as? String,
      let text = payload["text"] as? String,
      let expectedProcessID = payload["expected_process_id"] as? Int,
      let expectedProcessInstanceID = payload["expected_process_instance_id"] as? String,
      let expectedWindowID = payload["expected_window_id"] as? String,
      let expectedElementID = payload["expected_element_id"] as? String,
      let expectedRole = payload["expected_role"] as? String,
      let expectedLabel = payload["expected_label"] as? String,
      let expectedAXIdentifier = payload["expected_ax_identifier"] as? String,
      expectedProcessID > 0,
      expectedProcessInstanceID.hasPrefix("\(expectedProcessID):"),
      !expectedWindowID.isEmpty,
      !expectedElementID.isEmpty,
      ["AXTextArea", "AXTextField"].contains(expectedRole),
      expectedLabel.count <= 1024,
      (expectedAXIdentifier.isEmpty
          ? expectedElementID.range(of: #"^window\.0(?:\.\d+){1,32}$"#, options: .regularExpression) != nil
          : expectedElementID == expectedAXIdentifier),
      !text.isEmpty,
      text.utf8.count <= 16_384 else {
    fail("invalid_or_oversized_unicode_input")
}

guard !targetApplication.isEmpty,
      targetApplication == targetApplication.trimmingCharacters(in: .whitespacesAndNewlines),
      targetApplication.count <= 256,
      targetApplication.unicodeScalars.allSatisfy({
          !CharacterSet.controlCharacters.contains($0)
      }) else {
    fail("invalid_target_application")
}

let units = Array(text.utf16)
guard units.count <= 8_192 else {
    fail("unicode_input_exceeds_limit")
}

guard CGPreflightPostEventAccess() else {
    fail("accessibility_event_permission_required", code: 3)
}

func escapeAppleScript(_ value: String) -> String {
    value
        .replacingOccurrences(of: "\\", with: "\\\\")
        .replacingOccurrences(of: "\"", with: "\\\"")
}

let escapedTarget = escapeAppleScript(targetApplication)
let resolverSource = """
tell application "System Events"
 set matchingProcesses to every application process whose name is "\(escapedTarget)"
 if (count of matchingProcesses) is not 1 then error "Target application process is missing or ambiguous"
 set targetProcess to item 1 of matchingProcesses
 if frontmost of targetProcess is not true then error "Target application is not frontmost"
 return unix id of targetProcess
end tell
"""

guard let resolver = NSAppleScript(source: resolverSource) else {
    fail("target_application_resolver_unavailable", code: 4)
}
var scriptError: NSDictionary?
let resolvedPID = resolver.executeAndReturnError(&scriptError)
guard scriptError == nil else {
    fail("target_application_resolution_failed", code: 4)
}
let targetPID = pid_t(resolvedPID.int32Value)
guard targetPID > 0,
      targetPID == pid_t(expectedProcessID),
      let application = NSRunningApplication(processIdentifier: targetPID),
      !application.isTerminated,
      NSWorkspace.shared.frontmostApplication?.processIdentifier == targetPID,
      let launchDate = application.launchDate else {
    fail("target_application_is_not_the_approved_process_instance", code: 4)
}
let actualProcessInstanceID = "\(targetPID):\(Int64(launchDate.timeIntervalSince1970 * 1000))"
guard actualProcessInstanceID == expectedProcessInstanceID else {
    fail("target_application_process_instance_changed", code: 4)
}

// A frontmost process is not necessarily ready to receive text. Require a
// focused, editable Accessibility element before posting any keyboard events.
guard AXIsProcessTrusted() else {
    fail("accessibility_permission_required", code: 3)
}
let appElement = AXUIElementCreateApplication(targetPID)
AXUIElementSetMessagingTimeout(appElement, 2.0)

func cleanAttribute(_ value: String, limit: Int) -> String {
    let filtered = value.unicodeScalars.filter {
        !CharacterSet.controlCharacters.contains($0) || $0 == "\n" || $0 == "\t"
    }
    return String(String.UnicodeScalarView(filtered)).prefix(limit).description
}

func stringAttribute(_ element: AXUIElement, _ attribute: String, limit: Int) -> String {
    var raw: CFTypeRef?
    guard AXUIElementCopyAttributeValue(element, attribute as CFString, &raw) == .success,
          let value = raw as? String else { return "" }
    return cleanAttribute(value, limit: limit)
}

var focusedWindowRaw: CFTypeRef?
guard AXUIElementCopyAttributeValue(
    appElement,
    kAXFocusedWindowAttribute as CFString,
    &focusedWindowRaw
) == .success,
      let focusedWindowRaw,
      CFGetTypeID(focusedWindowRaw) == AXUIElementGetTypeID() else {
    fail("target_application_has_no_focused_window", code: 8)
}
let focusedWindow = unsafeBitCast(focusedWindowRaw, to: AXUIElement.self)
let focusedWindowIdentifier = stringAttribute(focusedWindow, "AXIdentifier", limit: 256)
let focusedWindowTitle = stringAttribute(focusedWindow, kAXTitleAttribute as String, limit: 256)
let actualWindowID = focusedWindowIdentifier.isEmpty ? focusedWindowTitle : focusedWindowIdentifier
guard actualWindowID == expectedWindowID else {
    fail("target_application_focused_window_identity_changed", code: 8)
}

var focusedElementRaw: CFTypeRef?
guard AXUIElementCopyAttributeValue(
    appElement,
    kAXFocusedUIElementAttribute as CFString,
    &focusedElementRaw
) == .success,
      let focusedElementRaw,
      CFGetTypeID(focusedElementRaw) == AXUIElementGetTypeID() else {
    fail("target_application_has_no_focused_ui_element", code: 8)
}
let focusedElement = unsafeBitCast(focusedElementRaw, to: AXUIElement.self)
let focusedIdentifier = stringAttribute(focusedElement, "AXIdentifier", limit: 256)
let focusedRole = stringAttribute(focusedElement, kAXRoleAttribute as String, limit: 128)
let focusedDescription = stringAttribute(focusedElement, "AXDescription", limit: 1024)
let focusedTitle = stringAttribute(focusedElement, kAXTitleAttribute as String, limit: 1024)
let focusedLabel = focusedDescription.isEmpty ? focusedTitle : focusedDescription

var pathNodesVisited = 0
func pathToElement(
    _ node: AXUIElement,
    path: String,
    target: AXUIElement,
    depth: Int
) -> String? {
    pathNodesVisited += 1
    guard pathNodesVisited <= 1024, depth <= 32 else { return nil }
    if CFEqual(node, target) { return path }
    var rawChildren: CFTypeRef?
    guard AXUIElementCopyAttributeValue(node, "AXChildren" as CFString, &rawChildren) == .success,
          let children = rawChildren as? [AXUIElement] else { return nil }
    for (index, child) in children.enumerated() {
        if let match = pathToElement(
            child,
            path: "\(path).\(index)",
            target: target,
            depth: depth + 1
        ) {
            return match
        }
    }
    return nil
}

let identityMatches: Bool
if !expectedAXIdentifier.isEmpty {
    identityMatches = focusedIdentifier == expectedAXIdentifier
} else {
    identityMatches = pathToElement(
        focusedWindow,
        path: "window.0",
        target: focusedElement,
        depth: 0
    ) == expectedElementID
}
guard identityMatches,
      focusedRole == expectedRole,
      focusedLabel == expectedLabel,
      ["AXTextArea", "AXTextField"].contains(focusedRole) else {
    fail("target_application_focused_element_identity_changed", code: 8)
}
var valueIsSettable = DarwinBoolean(false)
guard AXUIElementIsAttributeSettable(
    focusedElement,
    kAXValueAttribute as CFString,
    &valueIsSettable
) == .success,
      valueIsSettable.boolValue else {
    fail("target_application_focused_element_is_not_editable", code: 8)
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

    chunk.withUnsafeBufferPointer { buffer in
        // A chunk is guaranteed non-empty by the boundary check above.
        keyDown.keyboardSetUnicodeString(
            stringLength: buffer.count,
            unicodeString: buffer.baseAddress!
        )
    }
    keyDown.postToPid(targetPID)

    guard let keyUp = CGEvent(
        keyboardEventSource: source,
        virtualKey: 0,
        keyDown: false
    ) else {
        fail("keyboard_event_creation_failed", code: 7)
    }
    keyUp.postToPid(targetPID)
    offset = end
}

print("\(targetPID):\(units.count)")
