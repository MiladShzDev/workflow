import ApplicationServices
import AppKit
import Foundation

func emit(_ object: [String: Any]) -> Never {
    guard let data = try? JSONSerialization.data(withJSONObject: object, options: [.sortedKeys]),
          let text = String(data: data, encoding: .utf8) else {
        FileHandle.standardError.write(Data("observer_json_encoding_failed".utf8))
        exit(2)
    }
    print(text)
    exit(0)
}

func clean(_ value: String, limit: Int) -> String {
    let filtered = value.unicodeScalars.filter {
        !CharacterSet.controlCharacters.contains($0) || $0 == "\n" || $0 == "\t"
    }
    return String(String.UnicodeScalarView(filtered)).prefix(limit).description
}

func stringAttribute(_ element: AXUIElement, _ name: String, _ limit: Int) -> String {
    var raw: CFTypeRef?
    guard AXUIElementCopyAttributeValue(element, name as CFString, &raw) == .success,
          let value = raw as? String else { return "" }
    return clean(value, limit: limit)
}

func boundsAttribute(_ element: AXUIElement) -> [String: Double]? {
    var rawPosition: CFTypeRef?
    var rawSize: CFTypeRef?
    guard AXUIElementCopyAttributeValue(element, "AXPosition" as CFString, &rawPosition) == .success,
          AXUIElementCopyAttributeValue(element, "AXSize" as CFString, &rawSize) == .success,
          let positionValue = rawPosition,
          let sizeValue = rawSize,
          CFGetTypeID(positionValue) == AXValueGetTypeID(),
          CFGetTypeID(sizeValue) == AXValueGetTypeID() else { return nil }
    let positionAX = unsafeBitCast(positionValue, to: AXValue.self)
    let sizeAX = unsafeBitCast(sizeValue, to: AXValue.self)
    var point = CGPoint.zero
    var size = CGSize.zero
    guard AXValueGetValue(positionAX, .cgPoint, &point),
          AXValueGetValue(sizeAX, .cgSize, &size),
          point.x.isFinite, point.y.isFinite,
          size.width.isFinite, size.height.isFinite,
          size.width > 0, size.height > 0,
          abs(point.x) <= 1_000_000, abs(point.y) <= 1_000_000,
          size.width <= 100_000, size.height <= 100_000 else { return nil }
    return [
        "x": Double(point.x),
        "y": Double(point.y),
        "width": Double(size.width),
        "height": Double(size.height)
    ]
}

func editableAttribute(_ element: AXUIElement, _ role: String, _ secure: Bool) -> Bool {
    guard !secure,
          ["AXTextField", "AXTextArea", "AXSearchField", "AXComboBox"].contains(role) else {
        return false
    }
    var settable = DarwinBoolean(false)
    guard AXUIElementIsAttributeSettable(element, "AXValue" as CFString, &settable) == .success else {
        return false
    }
    return settable.boolValue
}

func boolAttribute(_ element: AXUIElement, _ name: String) -> Bool? {
    var raw: CFTypeRef?
    guard AXUIElementCopyAttributeValue(element, name as CFString, &raw) == .success,
          let value = raw as? NSNumber else { return nil }
    return value.boolValue
}

func result(
    _ status: String,
    _ applicationID: String,
    _ windowID: String?,
    _ text: String = "",
    _ elements: [[String: Any]] = []
) -> [String: Any] {
    let processMatches = NSRunningApplication.runningApplications(withBundleIdentifier: applicationID)
    let process = processMatches.count == 1 ? processMatches.first : nil
    let processID: Any
    let processInstanceID: Any
    if let process, let launchDate = process.launchDate {
        processID = Int(process.processIdentifier)
        processInstanceID = "\(process.processIdentifier):\(Int64(launchDate.timeIntervalSince1970 * 1000))"
    } else {
        processID = NSNull()
        processInstanceID = NSNull()
    }
    return [
        "schema_version": 1,
        "status": status,
        "application_id": applicationID,
        "window_id": windowID as Any? ?? NSNull(),
        "observed_at": ISO8601DateFormatter().string(from: Date()),
        "process_id": processID,
        "process_instance_id": processInstanceID,
        "text": text,
        "elements": elements
    ]
}

let input = FileHandle.standardInput.readDataToEndOfFile()
guard input.count <= 4096,
      let object = try? JSONSerialization.jsonObject(with: input) as? [String: Any],
      Set(object.keys) == Set(["application_id", "window_id", "timeout_seconds", "max_text_chars", "max_elements"]),
      let applicationID = object["application_id"] as? String,
      !applicationID.isEmpty,
      applicationID == applicationID.trimmingCharacters(in: .whitespacesAndNewlines),
      let timeout = object["timeout_seconds"] as? Int,
      (1...30).contains(timeout),
      let maxText = object["max_text_chars"] as? Int,
      (1...16384).contains(maxText),
      let maxElements = object["max_elements"] as? Int,
      (0...256).contains(maxElements) else {
    FileHandle.standardError.write(Data("invalid_accessibility_observation_request".utf8))
    exit(2)
}
let requestedWindow = object["window_id"] as? String
if let requestedWindow, requestedWindow.isEmpty || requestedWindow.count > 256 {
    FileHandle.standardError.write(Data("invalid_window_identifier".utf8))
    exit(2)
}

guard AXIsProcessTrusted() else {
    emit(result("unavailable", applicationID, requestedWindow))
}
let matches = NSRunningApplication.runningApplications(withBundleIdentifier: applicationID)
guard matches.count == 1, let runningApp = matches.first, !runningApp.isTerminated else {
    emit(result("unavailable", applicationID, requestedWindow))
}
let appElement = AXUIElementCreateApplication(runningApp.processIdentifier)
AXUIElementSetMessagingTimeout(appElement, Float(timeout))

var rawWindows: CFTypeRef?
guard AXUIElementCopyAttributeValue(appElement, "AXWindows" as CFString, &rawWindows) == .success,
      let windows = rawWindows as? [AXUIElement], !windows.isEmpty else {
    emit(result("unsupported", applicationID, requestedWindow))
}

guard NSWorkspace.shared.frontmostApplication?.processIdentifier == runningApp.processIdentifier else {
    emit(result("unavailable", applicationID, requestedWindow))
}

var rawFocusedWindow: CFTypeRef?
guard AXUIElementCopyAttributeValue(
    appElement,
    kAXFocusedWindowAttribute as CFString,
    &rawFocusedWindow
) == .success,
      let focusedWindowRaw = rawFocusedWindow,
      CFGetTypeID(focusedWindowRaw) == AXUIElementGetTypeID() else {
    emit(result("unsupported", applicationID, requestedWindow))
}
let focusedWindow = unsafeBitCast(focusedWindowRaw, to: AXUIElement.self)
guard windows.contains(where: { CFEqual($0, focusedWindow) }) else {
    emit(result("unsupported", applicationID, requestedWindow))
}

let focusedIdentifier = stringAttribute(focusedWindow, "AXIdentifier", 256)
let focusedTitle = stringAttribute(focusedWindow, kAXTitleAttribute as String, 256)
let focusedStableID = focusedIdentifier.isEmpty ? focusedTitle : focusedIdentifier
guard !focusedStableID.isEmpty else {
    emit(result("unsupported", applicationID, requestedWindow))
}
let stableIDMatches = windows.filter {
    stringAttribute($0, "AXIdentifier", 256) == focusedStableID
        || stringAttribute($0, kAXTitleAttribute as String, 256) == focusedStableID
}
guard stableIDMatches.count == 1, CFEqual(stableIDMatches[0], focusedWindow) else {
    emit(result("unsupported", applicationID, requestedWindow))
}

if let requestedWindow {
    let requestedMatches = windows.filter {
        stringAttribute($0, "AXIdentifier", 256) == requestedWindow
            || stringAttribute($0, kAXTitleAttribute as String, 256) == requestedWindow
    }
    guard requestedMatches.count == 1, CFEqual(requestedMatches[0], focusedWindow) else {
        emit(result("unsupported", applicationID, requestedWindow))
    }
}

let selected = [focusedWindow]
let selectedID = requestedWindow ?? focusedStableID

let deadline = DispatchTime.now() + .seconds(timeout)
var elements: [[String: Any]] = []
var textParts: [String] = []
var textLength = 0
var visited = 0
var truncated = false

func appendText(_ candidate: String) {
    guard !candidate.isEmpty, textLength < maxText else { return }
    let remaining = maxText - textLength
    let bounded = String(candidate.prefix(remaining))
    if !bounded.isEmpty {
        textParts.append(bounded)
        textLength += bounded.count
    }
    if bounded.count < candidate.count { truncated = true }
}

func walk(_ node: AXUIElement, _ path: String, _ depth: Int) {
    if visited >= 1024 || elements.count >= maxElements || DispatchTime.now() >= deadline || depth > 32 {
        truncated = true
        return
    }
    visited += 1
    let role = stringAttribute(node, "AXRole", 128)
    let title = stringAttribute(node, kAXTitleAttribute as String, 1024)
    let label = stringAttribute(node, "AXDescription", 1024)
    let identifier = stringAttribute(node, "AXIdentifier", 256)
    let secure = role == "AXSecureTextField"
    let value = secure ? "" : stringAttribute(node, "AXValue", 4096)
    let enabled = boolAttribute(node, "AXEnabled")
    let focused = boolAttribute(node, "AXFocused")
    let editable = editableAttribute(node, role, secure)
    let bounds = boundsAttribute(node)
    let elementID = identifier.isEmpty ? path : identifier
    if !role.isEmpty || !title.isEmpty || !label.isEmpty || !value.isEmpty {
        elements.append([
            "element_id": clean(elementID, limit: 256),
            "fallback_element_id": clean(path, limit: 256),
            "ax_identifier": identifier.isEmpty ? NSNull() : identifier as Any,
            "identity_stable": false,
            "role": role.isEmpty ? "unknown" : role,
            "label": label.isEmpty ? title : label,
            "value": value,
            "enabled": enabled as Any? ?? NSNull(),
            "focused": focused as Any? ?? NSNull(),
            "editable": editable,
            "bounds": bounds as Any? ?? NSNull()
        ])
        appendText(label)
        appendText(title)
        appendText(value)
    }

    var rawChildren: CFTypeRef?
    guard AXUIElementCopyAttributeValue(node, "AXChildren" as CFString, &rawChildren) == .success,
          let children = rawChildren as? [AXUIElement] else { return }
    for (index, child) in children.enumerated() {
        if elements.count >= maxElements || DispatchTime.now() >= deadline {
            truncated = true
            break
        }
        walk(child, "\(path).\(index)", depth + 1)
    }
}

for (index, window) in selected.enumerated() {
    walk(window, "window.\(index)", 0)
    if elements.count >= maxElements || DispatchTime.now() >= deadline { truncated = true; break }
}
guard !elements.isEmpty else {
    emit(result("unsupported", applicationID, selectedID))
}

// Prefer a unique AXIdentifier. When an editable text control has no
// AXIdentifier, retain its focused-window tree path as a restricted TYPE_TEXT
// fallback; Backend admission and the Unicode helper revalidate that exact path,
// role, label, window and process immediately before input. CLICK never uses it.
// Duplicate AX identifiers remain ambiguous and cannot be bound.
var identifierCounts: [String: Int] = [:]
for element in elements {
    if let identifier = element["ax_identifier"] as? String, !identifier.isEmpty {
        identifierCounts[identifier, default: 0] += 1
    }
}
for index in elements.indices {
    guard let identifier = elements[index]["ax_identifier"] as? String,
          !identifier.isEmpty,
          identifierCounts[identifier] == 1 else {
        elements[index]["identity_stable"] = false
        if let fallback = elements[index]["fallback_element_id"] as? String {
            elements[index]["element_id"] = fallback
        }
        elements[index].removeValue(forKey: "fallback_element_id")
        continue
    }
    elements[index]["element_id"] = identifier
    elements[index]["identity_stable"] = true
    elements[index].removeValue(forKey: "fallback_element_id")
}

var rawFocusedWindowAfter: CFTypeRef?
guard NSWorkspace.shared.frontmostApplication?.processIdentifier == runningApp.processIdentifier,
      AXUIElementCopyAttributeValue(
        appElement,
        kAXFocusedWindowAttribute as CFString,
        &rawFocusedWindowAfter
      ) == .success,
      let focusedWindowAfterRaw = rawFocusedWindowAfter,
      CFGetTypeID(focusedWindowAfterRaw) == AXUIElementGetTypeID(),
      CFEqual(unsafeBitCast(focusedWindowAfterRaw, to: AXUIElement.self), focusedWindow) else {
    emit(result("unavailable", applicationID, selectedID))
}

emit(result(
    truncated ? "truncated" : "complete",
    applicationID,
    selectedID,
    textParts.joined(separator: "\n"),
    elements
))
