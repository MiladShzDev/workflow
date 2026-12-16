import AppKit
import ApplicationServices
import CoreGraphics
import Foundation

func emit(_ status: String, _ code: String, processID: Int = 0, eventCount: Int = 0, axTarget: [String: Any]? = nil) -> Never {
    var payload: [String: Any] = [
        "status": status,
        "code": code,
        "process_id": processID,
        "event_count": eventCount
    ]
    if let axTarget { payload["ax_target"] = axTarget }
    if let data = try? JSONSerialization.data(withJSONObject: payload, options: [.sortedKeys]) {
        FileHandle.standardOutput.write(data)
        FileHandle.standardOutput.write(Data([0x0a]))
    }
    exit(0)
}

func reject(_ code: String) -> Never {
    emit("rejected", code)
}

func safeString(_ object: [String: Any], _ key: String, limit: Int) -> String? {
    guard let value = object[key] as? String,
          !value.isEmpty,
          value == value.trimmingCharacters(in: .whitespacesAndNewlines),
          value.count <= limit,
          value.unicodeScalars.allSatisfy({ !CharacterSet.controlCharacters.contains($0) }) else {
        return nil
    }
    return value
}

func strictInt(_ value: Any?) -> Int? {
    guard let number = value as? NSNumber,
          CFGetTypeID(number as CFTypeRef) != CFBooleanGetTypeID() else { return nil }
    let numberType = String(cString: number.objCType)
    guard ["c", "s", "i", "l", "q", "C", "S", "I", "L", "Q"].contains(numberType) else {
        return nil
    }
    let numericValue = number.doubleValue
    guard numericValue.isFinite, numericValue.rounded(.towardZero) == numericValue,
          numericValue >= Double(Int.min), numericValue < Double(Int.max) else { return nil }
    return Int(numericValue)
}

func finiteNumber(_ value: Any?) -> Double? {
    guard let number = value as? NSNumber,
          CFGetTypeID(number as CFTypeRef) != CFBooleanGetTypeID() else { return nil }
    let result = number.doubleValue
    return result.isFinite ? result : nil
}

func stringAttribute(_ element: AXUIElement, _ name: String, limit: Int = 1024) -> String {
    var raw: CFTypeRef?
    guard AXUIElementCopyAttributeValue(element, name as CFString, &raw) == .success,
          let value = raw as? String else { return "" }
    let filtered = value.unicodeScalars.filter {
        !CharacterSet.controlCharacters.contains($0) || $0 == "\n" || $0 == "\t"
    }
    return String(String.UnicodeScalarView(filtered)).prefix(limit).description
}

func boolAttribute(_ element: AXUIElement, _ name: String) -> Bool? {
    var raw: CFTypeRef?
    guard AXUIElementCopyAttributeValue(element, name as CFString, &raw) == .success,
          let value = raw as? NSNumber else { return nil }
    return value.boolValue
}

func boundsAttribute(_ element: AXUIElement) -> CGRect? {
    var rawPosition: CFTypeRef?
    var rawSize: CFTypeRef?
    guard AXUIElementCopyAttributeValue(element, kAXPositionAttribute as CFString, &rawPosition) == .success,
          AXUIElementCopyAttributeValue(element, kAXSizeAttribute as CFString, &rawSize) == .success,
          let position = rawPosition, let size = rawSize,
          CFGetTypeID(position) == AXValueGetTypeID(),
          CFGetTypeID(size) == AXValueGetTypeID() else { return nil }
    let positionValue = unsafeBitCast(position, to: AXValue.self)
    let sizeValue = unsafeBitCast(size, to: AXValue.self)
    var point = CGPoint.zero
    var dimensions = CGSize.zero
    guard AXValueGetValue(positionValue, .cgPoint, &point),
          AXValueGetValue(sizeValue, .cgSize, &dimensions),
          point.x.isFinite, point.y.isFinite,
          dimensions.width.isFinite, dimensions.height.isFinite,
          dimensions.width > 0, dimensions.height > 0,
          abs(point.x) <= 1_000_000, abs(point.y) <= 1_000_000,
          dimensions.width <= 100_000, dimensions.height <= 100_000 else { return nil }
    return CGRect(origin: point, size: dimensions)
}

func containsSensitiveMarker(_ value: String) -> Bool {
    let pattern = #"(?i)(password|passcode|passwd|pin|otp|verification code|api key|access token|secret|credential|recovery|private key|credit card|cvv|cvc|iban|bank account|رمز عبور|گذرواژه|رمز یکبار مصرف|کد تایید|کد تأیید|توکن|کلید خصوصی|اطلاعات بانکی|شماره کارت)"#
    return value.range(of: pattern, options: .regularExpression) != nil
}

func approximatelyEqual(_ left: CGRect, _ right: CGRect) -> Bool {
    abs(left.origin.x - right.origin.x) <= 0.5
        && abs(left.origin.y - right.origin.y) <= 0.5
        && abs(left.width - right.width) <= 0.5
        && abs(left.height - right.height) <= 0.5
}

func resolveSemanticTarget(_ object: [String: Any]) -> (pid_t, CGPoint)? {
    guard let applicationID = safeString(object, "application_id", limit: 255),
          applicationID.range(of: "^[A-Za-z0-9.-]{1,255}$", options: .regularExpression) != nil,
          let expectedPID = strictInt(object["process_id"]), expectedPID > 0,
          expectedPID <= Int(Int32.max),
          let instanceID = safeString(object, "process_instance_id", limit: 64),
          instanceID.hasPrefix("\(expectedPID):"),
          let expectedWindow = safeString(object, "window_id", limit: 256),
          safeString(object, "element_id", limit: 256) != nil,
          let role = safeString(object, "role", limit: 128),
          let label = object["label"] as? String, label.count <= 1024,
          let axIdentifier = safeString(object, "ax_identifier", limit: 256),
          let expectedBounds = object["bounds"] as? [String: Any],
          let x = finiteNumber(expectedBounds["x"]),
          let y = finiteNumber(expectedBounds["y"]),
          let width = finiteNumber(expectedBounds["width"]),
          let height = finiteNumber(expectedBounds["height"]),
          width > 0, height > 0 else { return nil }

    let applications = NSRunningApplication.runningApplications(withBundleIdentifier: applicationID)
    guard applications.count == 1, let app = applications.first,
          !app.isTerminated, Int(app.processIdentifier) == expectedPID,
          let launchDate = app.launchDate,
          NSWorkspace.shared.frontmostApplication?.processIdentifier == app.processIdentifier else {
        return nil
    }
    let actualInstance = "\(app.processIdentifier):\(Int64(launchDate.timeIntervalSince1970 * 1000))"
    guard actualInstance == instanceID else { return nil }

    let appElement = AXUIElementCreateApplication(app.processIdentifier)
    AXUIElementSetMessagingTimeout(appElement, 0.25)
    var rawWindows: CFTypeRef?
    guard AXUIElementCopyAttributeValue(appElement, kAXWindowsAttribute as CFString, &rawWindows) == .success,
          let windows = rawWindows as? [AXUIElement], !windows.isEmpty else { return nil }
    let matchingWindows = windows.filter {
        stringAttribute($0, "AXIdentifier", limit: 256) == expectedWindow
            || stringAttribute($0, kAXTitleAttribute as String, limit: 256) == expectedWindow
    }
    guard matchingWindows.count == 1, let window = matchingWindows.first else { return nil }
    AXUIElementSetMessagingTimeout(window, 0.25)
    guard let windowBounds = boundsAttribute(window) else { return nil }
    var rawFocusedWindow: CFTypeRef?
    guard AXUIElementCopyAttributeValue(
        appElement, kAXFocusedWindowAttribute as CFString, &rawFocusedWindow
    ) == .success,
          let focusedWindow = rawFocusedWindow,
          CFGetTypeID(focusedWindow) == AXUIElementGetTypeID(),
          CFEqual(unsafeBitCast(focusedWindow, to: AXUIElement.self), window) else { return nil }

    let traversalDeadline = DispatchTime.now() + .seconds(8)
    var visited = 0
    var exceeded = false
    var matches: [AXUIElement] = []
    func walk(_ node: AXUIElement, _ depth: Int) {
        visited += 1
        AXUIElementSetMessagingTimeout(node, 0.05)
        if visited > 128 || depth > 24 || DispatchTime.now() >= traversalDeadline {
            exceeded = true
            return
        }
        if stringAttribute(node, "AXIdentifier", limit: 256) == axIdentifier {
            matches.append(node)
            if matches.count > 1 { return }
        }
        var rawChildren: CFTypeRef?
        guard AXUIElementCopyAttributeValue(node, kAXChildrenAttribute as CFString, &rawChildren) == .success,
              let children = rawChildren as? [AXUIElement] else { return }
        for child in children {
            if visited >= 128 || DispatchTime.now() >= traversalDeadline {
                exceeded = true
                break
            }
            if matches.count > 1 { break }
            walk(child, depth + 1)
        }
    }
    walk(window, 0)
    guard !exceeded, matches.count == 1, let element = matches.first,
          stringAttribute(element, kAXRoleAttribute as String, limit: 128) == role else { return nil }
    let mode = object["mode"] as? String ?? ""
    let description = stringAttribute(element, kAXDescriptionAttribute as String, limit: 1024)
    let title = stringAttribute(element, kAXTitleAttribute as String, limit: 1024)
    let actualLabel = description.isEmpty ? title : description
    if mode == "semantic_click" {
        guard role == "AXCheckBox",
              let expectedValue = object["expected_value"] as? String,
              expectedValue == "true" || expectedValue == "false" else { return nil }
        var rawCheckboxValue: CFTypeRef?
        guard AXUIElementCopyAttributeValue(
            element, kAXValueAttribute as CFString, &rawCheckboxValue
        ) == .success,
              let checkboxValue = rawCheckboxValue as? NSNumber,
              expectedValue == (checkboxValue.boolValue ? "true" : "false") else { return nil }
    } else if mode == "semantic_key" || mode == "semantic_type_text" {
        var rawFocused: CFTypeRef?
        guard AXUIElementCopyAttributeValue(
            element, kAXFocusedAttribute as CFString, &rawFocused
        ) == .success,
              let focused = rawFocused as? NSNumber, focused.boolValue else { return nil }
        if mode == "semantic_type_text" {
            guard ["AXTextField", "AXTextArea"].contains(role) else { return nil }
            let subrole = stringAttribute(element, "AXSubrole", limit: 128)
            let placeholder = stringAttribute(element, "AXPlaceholderValue", limit: 512)
            guard subrole != "AXSecureTextField", !actualLabel.isEmpty,
                  !containsSensitiveMarker(actualLabel),
                  !containsSensitiveMarker(placeholder),
                  !containsSensitiveMarker(axIdentifier) else { return nil }
            var settable = DarwinBoolean(false)
            guard AXUIElementIsAttributeSettable(element, kAXValueAttribute as CFString, &settable) == .success,
                  settable.boolValue else { return nil }
        }
    } else {
        return nil
    }
    guard actualLabel == label else { return nil }
    var rawEnabled: CFTypeRef?
    guard AXUIElementCopyAttributeValue(element, kAXEnabledAttribute as CFString, &rawEnabled) == .success,
          let enabled = rawEnabled as? NSNumber, enabled.boolValue,
          let liveBounds = boundsAttribute(element) else { return nil }
    let suppliedBounds = CGRect(x: x, y: y, width: width, height: height)
    guard approximatelyEqual(liveBounds, suppliedBounds),
          windowBounds.contains(liveBounds),
          liveBounds.width > 0, liveBounds.height > 0 else { return nil }
    let point = CGPoint(x: liveBounds.midX, y: liveBounds.midY)
    guard let windowNumber = uniqueNativeWindowNumber(
        ownerPID: app.processIdentifier, expectedFrame: windowBounds
    ), topmostWindowNumber(at: point) == windowNumber else { return nil }
    return (app.processIdentifier, point)
}

func resolveVisualTarget(_ object: [String: Any]) -> (pid_t, CGPoint)? {
    guard let applicationID = safeString(object, "application_id", limit: 255),
          applicationID.range(of: "^[A-Za-z0-9.-]{1,255}$", options: .regularExpression) != nil,
          let expectedPID = strictInt(object["process_id"]), expectedPID > 0, expectedPID <= Int(Int32.max),
          let instanceID = safeString(object, "process_instance_id", limit: 64),
          instanceID.hasPrefix("\(expectedPID):"),
          let windowID = strictInt(object["window_id"]), windowID > 0, windowID <= Int(UInt32.max),
          let imageWidth = strictInt(object["image_width"]),
          let imageHeight = strictInt(object["image_height"]),
          let rawCaptureFrame = object["window_frame"] as? [String: Any],
          Set(rawCaptureFrame.keys) == Set(["x", "y", "width", "height"]),
          let captureX = finiteNumber(rawCaptureFrame["x"]),
          let captureY = finiteNumber(rawCaptureFrame["y"]),
          let captureWidth = finiteNumber(rawCaptureFrame["width"]),
          let captureHeight = finiteNumber(rawCaptureFrame["height"]),
          captureWidth > 0, captureHeight > 0,
          abs(captureX) <= 100_000, abs(captureY) <= 100_000,
          captureWidth <= 100_000, captureHeight <= 100_000,
          object["coordinate_space_version"] as? String == "macos-cg-global-top-left.v1",
          let rawDisplayOrigin = object["display_origin"] as? [String: Any],
          Set(rawDisplayOrigin.keys) == Set(["x", "y"]),
          let displayOriginX = finiteNumber(rawDisplayOrigin["x"]),
          let displayOriginY = finiteNumber(rawDisplayOrigin["y"]),
          abs(displayOriginX - captureX) <= 0.000001,
          abs(displayOriginY - captureY) <= 0.000001,
          let backingScaleX = finiteNumber(object["backing_scale_x"]),
          let backingScaleY = finiteNumber(object["backing_scale_y"]),
          backingScaleX >= 0.05, backingScaleX <= 16,
          backingScaleY >= 0.05, backingScaleY <= 16,
          abs(backingScaleX - Double(imageWidth) / captureWidth) <= 0.001,
          abs(backingScaleY - Double(imageHeight) / captureHeight) <= 0.001,
          let normalizedX = finiteNumber(object["normalized_x"]),
          let normalizedY = finiteNumber(object["normalized_y"]),
          normalizedX > 0, normalizedX < 1,
          normalizedY > 0, normalizedY < 1,
          (1...4096).contains(imageWidth), (1...4096).contains(imageHeight),
          imageWidth * imageHeight <= 4_194_304,
          let xPixel = strictInt(object["x_pixel"]),
          let yPixel = strictInt(object["y_pixel"]),
          xPixel >= 0, yPixel >= 0,
          xPixel < imageWidth, yPixel < imageHeight,
          abs(normalizedX - (Double(xPixel) + 0.5) / Double(imageWidth)) <= 0.000000001,
          abs(normalizedY - (Double(yPixel) + 0.5) / Double(imageHeight)) <= 0.000000001 else { return nil }

    guard let entries = CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID) as? [[String: Any]] else {
        return nil
    }
    let windows = entries.filter {
        strictInt($0[kCGWindowNumber as String]) == windowID
            && strictInt($0[kCGWindowLayer as String]) == 0
            && (finiteNumber($0[kCGWindowAlpha as String]) ?? 0) > 0.5
    }
    guard windows.count == 1, let info = windows.first,
          let pidValue = strictInt(info[kCGWindowOwnerPID as String]), pidValue > 0,
          let rawBounds = info[kCGWindowBounds as String] as? NSDictionary,
          let frame = CGRect(dictionaryRepresentation: rawBounds as CFDictionary),
          frame.width.isFinite, frame.height.isFinite,
          frame.width > 0, frame.height > 0,
          frame.width <= 100_000, frame.height <= 100_000,
          approximatelyEqual(frame, CGRect(x: captureX, y: captureY, width: captureWidth, height: captureHeight))
    else { return nil }
    let pid = pid_t(pidValue)
    guard let app = NSRunningApplication(processIdentifier: pid),
          !app.isTerminated, app.bundleIdentifier == applicationID,
          Int(pid) == expectedPID,
          let launchDate = app.launchDate,
          "\(pid):\(Int64(launchDate.timeIntervalSince1970 * 1000))" == instanceID,
          NSWorkspace.shared.frontmostApplication?.processIdentifier == pid else { return nil }

    let captureFrame = CGRect(x: captureX, y: captureY, width: captureWidth, height: captureHeight)
    // Capture frame and display origin use Quartz global top-left points.
    // Normalize pixel centers first, then project through the captured origin/frame.
    // The live frame and topmost-window checks below reject geometry drift.
    let point = CGPoint(
        x: CGFloat(displayOriginX) + CGFloat(normalizedX) * captureFrame.width,
        y: CGFloat(displayOriginY) + CGFloat(normalizedY) * captureFrame.height
    )
    guard point.x.isFinite, point.y.isFinite, captureFrame.contains(point),
          topmostWindowNumber(at: point) == CGWindowID(windowID) else { return nil }
    return (pid, point)
}

func visualCheckboxAXTarget(
    processID: pid_t,
    point: CGPoint,
    expectedWindowID: String,
    expectedIdentifier: String,
    expectedLabel: String,
    expectedRole: String
) -> [String: Any]? {
    let application = AXUIElementCreateApplication(processID)
    AXUIElementSetMessagingTimeout(application, 2.0)
    var rawElement: AXUIElement?
    guard AXUIElementCopyElementAtPosition(
        application, Float(point.x), Float(point.y), &rawElement
    ) == .success, let element = rawElement else { return nil }

    let role = stringAttribute(element, kAXRoleAttribute as String, limit: 128)
    let identifier = stringAttribute(element, "AXIdentifier", limit: 256)
    let title = stringAttribute(element, kAXTitleAttribute as String, limit: 256)
    let description = stringAttribute(element, "AXDescription", limit: 256)
    let label = description.isEmpty ? title : description
    guard role == expectedRole, role == "AXCheckBox",
          identifier == expectedIdentifier, !identifier.isEmpty,
          label == expectedLabel, !label.isEmpty,
          boolAttribute(element, "AXEnabled") == true else { return nil }
    var rawValue: CFTypeRef?
    guard AXUIElementCopyAttributeValue(
        element, kAXValueAttribute as CFString, &rawValue
    ) == .success, let number = rawValue as? NSNumber else { return nil }
    let value = number.boolValue ? "true" : "false"

    var current: AXUIElement? = element
    var window: AXUIElement?
    for _ in 0..<32 {
        guard let node = current else { return nil }
        if stringAttribute(node, kAXRoleAttribute as String, limit: 128) == "AXWindow" {
            window = node
            break
        }
        var rawParent: CFTypeRef?
        guard AXUIElementCopyAttributeValue(
            node, kAXParentAttribute as CFString, &rawParent
        ) == .success, let parent = rawParent,
           CFGetTypeID(parent) == AXUIElementGetTypeID() else { return nil }
        current = unsafeBitCast(parent, to: AXUIElement.self)
    }
    guard let window else { return nil }
    var rawFocusedWindow: CFTypeRef?
    guard AXUIElementCopyAttributeValue(
        application, kAXFocusedWindowAttribute as CFString, &rawFocusedWindow
    ) == .success, let focusedWindow = rawFocusedWindow,
       CFGetTypeID(focusedWindow) == AXUIElementGetTypeID(),
       CFEqual(unsafeBitCast(focusedWindow, to: AXUIElement.self), window) else { return nil }
    let windowIdentifier = stringAttribute(window, "AXIdentifier", limit: 256)
    let windowTitle = stringAttribute(window, kAXTitleAttribute as String, limit: 256)
    let actualWindowID = windowIdentifier.isEmpty ? windowTitle : windowIdentifier
    guard !actualWindowID.isEmpty, actualWindowID == expectedWindowID else { return nil }

    var stack: [AXUIElement] = [window]
    var visited = 0
    var identifierCount = 0
    while !stack.isEmpty && visited < 1024 {
        let node = stack.removeLast()
        visited += 1
        if stringAttribute(node, "AXIdentifier", limit: 256) == identifier {
            identifierCount += 1
            if identifierCount > 1 { return nil }
        }
        var rawChildren: CFTypeRef?
        if AXUIElementCopyAttributeValue(
            node, kAXChildrenAttribute as CFString, &rawChildren
        ) == .success, let children = rawChildren as? [AXUIElement] {
            stack.append(contentsOf: children)
        }
    }
    guard stack.isEmpty, identifierCount == 1 else { return nil }
    return [
        "ax_identifier": identifier,
        "role": role,
        "label": label,
        "value": value,
        "ax_window_id": actualWindowID
    ]
}

func uniqueNativeWindowNumber(ownerPID: pid_t, expectedFrame: CGRect) -> CGWindowID? {
    guard let entries = CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID) as? [[String: Any]] else {
        return nil
    }
    var matches: [CGWindowID] = []
    for entry in entries {
        guard strictInt(entry[kCGWindowOwnerPID as String]) == Int(ownerPID),
              strictInt(entry[kCGWindowLayer as String]) == 0,
              (finiteNumber(entry[kCGWindowAlpha as String]) ?? 0) > 0.5,
              let raw = entry[kCGWindowBounds as String] as? NSDictionary,
              let frame = CGRect(dictionaryRepresentation: raw as CFDictionary),
              approximatelyEqual(frame, expectedFrame),
              let number = strictInt(entry[kCGWindowNumber as String]),
              number > 0, number <= Int(UInt32.max) else { continue }
        matches.append(CGWindowID(number))
    }
    return matches.count == 1 ? matches[0] : nil
}

func topmostWindowNumber(at point: CGPoint) -> CGWindowID? {
    guard let entries = CGWindowListCopyWindowInfo(.optionOnScreenOnly, kCGNullWindowID) as? [[String: Any]] else {
        return nil
    }
    for entry in entries {
        guard strictInt(entry[kCGWindowLayer as String]) == 0,
              (finiteNumber(entry[kCGWindowAlpha as String]) ?? 0) > 0.5,
              let raw = entry[kCGWindowBounds as String] as? NSDictionary,
              let frame = CGRect(dictionaryRepresentation: raw as CFDictionary),
              frame.contains(point),
              let number = strictInt(entry[kCGWindowNumber as String]),
              number > 0, number <= Int(UInt32.max) else { continue }
        return CGWindowID(number)
    }
    return nil
}

func postClick(_ point: CGPoint, to pid: pid_t, deadlineEpoch: Double) -> Bool {
    guard let source = CGEventSource(stateID: .hidSystemState),
          let down = CGEvent(mouseEventSource: source, mouseType: .leftMouseDown,
                             mouseCursorPosition: point, mouseButton: .left),
          let up = CGEvent(mouseEventSource: source, mouseType: .leftMouseUp,
                           mouseCursorPosition: point, mouseButton: .left) else { return false }
    down.setIntegerValueField(.mouseEventClickState, value: 1)
    up.setIntegerValueField(.mouseEventClickState, value: 1)
    guard Date().timeIntervalSince1970 < deadlineEpoch else { return false }
    down.postToPid(pid)
    up.postToPid(pid)
    return true
}

let keyCodes: [String: CGKeyCode] = ["tab": 48]

func postKey(_ key: String, to pid: pid_t, deadlineEpoch: Double) -> Bool {
    guard let code = keyCodes[key],
          let source = CGEventSource(stateID: .hidSystemState),
          let down = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: true),
          let up = CGEvent(keyboardEventSource: source, virtualKey: code, keyDown: false) else {
        return false
    }
    guard Date().timeIntervalSince1970 < deadlineEpoch else { return false }
    down.postToPid(pid)
    up.postToPid(pid)
    return true
}

let input = FileHandle.standardInput.readDataToEndOfFile()
guard !input.isEmpty, input.count <= 16_384,
      let object = try? JSONSerialization.jsonObject(with: input) as? [String: Any],
      let mode = object["mode"] as? String else {
    reject("invalid_request")
}
guard let deadlineEpoch = finiteNumber(object["operation_deadline_epoch"]),
      deadlineEpoch > 0 else {
    reject("operation_deadline_invalid")
}
guard Date().timeIntervalSince1970 < deadlineEpoch else {
    reject("operation_deadline_expired_before_dispatch")
}
guard CGPreflightPostEventAccess() else {
    reject("post_event_permission_required")
}

switch mode {
case "semantic_click", "semantic_key", "semantic_type_text":
    let baseKeys: Set<String> = [
        "mode", "application_id", "process_id", "process_instance_id",
        "window_id", "element_id", "role", "label", "ax_identifier", "bounds",
        "operation_deadline_epoch"
    ]
    let expectedKeys: Set<String>
    switch mode {
    case "semantic_click": expectedKeys = baseKeys.union(["expected_value"])
    case "semantic_key": expectedKeys = baseKeys.union(["key"])
    case "semantic_type_text": expectedKeys = baseKeys.union(["text"])
    default: reject("unsupported_operation")
    }
    guard Set(object.keys) == expectedKeys else { reject("invalid_request_fields") }
    guard AXIsProcessTrusted() else { reject("accessibility_permission_required") }
    guard let (pid, point) = resolveSemanticTarget(object) else {
        reject("semantic_target_revalidation_failed")
    }
    if mode == "semantic_click" {
        guard postClick(point, to: pid, deadlineEpoch: deadlineEpoch) else {
            reject(Date().timeIntervalSince1970 >= deadlineEpoch
                ? "operation_deadline_expired_before_dispatch" : "event_creation_failed")
        }
        emit("dispatched_unverified", "mouse_click_posted", processID: Int(pid), eventCount: 2)
    } else if mode == "semantic_key" {
        guard let key = object["key"] as? String, keyCodes[key] != nil else {
            reject("key_not_allowed")
        }
        guard postKey(key, to: pid, deadlineEpoch: deadlineEpoch) else {
            reject(Date().timeIntervalSince1970 >= deadlineEpoch
                ? "operation_deadline_expired_before_dispatch" : "event_creation_failed")
        }
        emit("dispatched_unverified", "key_pair_posted", processID: Int(pid), eventCount: 2)
    } else {
        guard let text = object["text"] as? String, !text.isEmpty, text.count <= 20,
              text.unicodeScalars.allSatisfy({ !CharacterSet.controlCharacters.contains($0) }),
              (text.data(using: .utf8)?.count ?? 41) <= 40,
              !containsSensitiveMarker(text) else { reject("text_input_rejected_by_safety_policy") }
        let units = Array(text.utf16)
        guard !units.isEmpty, units.count <= 20,
              !(units.count == 20 && units.last.map { $0 >= 0xD800 && $0 <= 0xDBFF } == true),
              let source = CGEventSource(stateID: .hidSystemState),
              let down = CGEvent(keyboardEventSource: source, virtualKey: 0, keyDown: true),
              let up = CGEvent(keyboardEventSource: source, virtualKey: 0, keyDown: false) else {
            reject("text_input_event_creation_failed")
        }
        units.withUnsafeBufferPointer { buffer in
            down.keyboardSetUnicodeString(stringLength: buffer.count, unicodeString: buffer.baseAddress!)
        }
        guard Date().timeIntervalSince1970 < deadlineEpoch else {
            reject("operation_deadline_expired_before_dispatch")
        }
        down.postToPid(pid)
        up.postToPid(pid)
        emit("dispatched_unverified", "unicode_text_posted", processID: Int(pid), eventCount: 2)
    }
case "visual_click":
    let expectedKeys: Set<String> = [
        "mode", "application_id", "window_id", "image_width", "image_height", "window_frame",
        "coordinate_space_version", "display_origin", "backing_scale_x", "backing_scale_y",
        "normalized_x", "normalized_y", "x_pixel", "y_pixel",
        "ax_window_id", "process_id", "process_instance_id", "expected_ax_identifier",
        "expected_ax_label", "expected_ax_role", "operation_deadline_epoch"
    ]
    guard Set(object.keys) == expectedKeys else { reject("invalid_request_fields") }
    guard AXIsProcessTrusted() else {
        reject("accessibility_permission_required")
    }
    guard let axWindowID = safeString(object, "ax_window_id", limit: 256),
          let expectedIdentifier = safeString(object, "expected_ax_identifier", limit: 256),
          let expectedLabel = safeString(object, "expected_ax_label", limit: 256),
          let expectedRole = safeString(object, "expected_ax_role", limit: 128),
          expectedRole == "AXCheckBox",
          let (pid, point) = resolveVisualTarget(object),
          let axTarget = visualCheckboxAXTarget(
              processID: pid, point: point, expectedWindowID: axWindowID,
              expectedIdentifier: expectedIdentifier, expectedLabel: expectedLabel,
              expectedRole: expectedRole
          ) else {
        reject("visual_target_ax_mapping_failed")
    }
    guard postClick(point, to: pid, deadlineEpoch: deadlineEpoch) else {
        reject(Date().timeIntervalSince1970 >= deadlineEpoch
            ? "operation_deadline_expired_before_dispatch" : "event_creation_failed")
    }
    emit("dispatched_unverified", "mouse_click_posted", processID: Int(pid), eventCount: 2, axTarget: axTarget)
default:
    reject("unsupported_operation")
}
