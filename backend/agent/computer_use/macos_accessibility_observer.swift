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

func valueAttribute(_ element: AXUIElement, _ role: String, _ limit: Int) -> String {
    var raw: CFTypeRef?
    guard AXUIElementCopyAttributeValue(element, kAXValueAttribute as CFString, &raw) == .success,
          let value = raw else { return "" }
    if role == "AXCheckBox", let number = value as? NSNumber {
        return number.boolValue ? "true" : "false"
    }
    guard let text = value as? String else { return "" }
    return clean(text, limit: limit)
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

func emitDiscovery(
    _ status: String,
    _ applications: [[String: Any]],
    _ reasons: Set<String> = [],
    backgroundApplications: [[String: Any]] = [],
    helperProcesses: [[String: Any]] = []
) -> Never {
    var boundedApplications = applications
    var finalStatus = status
    var finalReasons = reasons
    while true {
        let object: [String: Any] = [
            "schema_version": 3,
            "status": finalStatus,
            "observed_at": ISO8601DateFormatter().string(from: Date()),
            "applications": boundedApplications,
            "background_applications": backgroundApplications,
            "helper_processes": helperProcesses,
            "truncation_reasons": finalReasons.sorted()
        ]
        if let data = try? JSONSerialization.data(
            withJSONObject: object, options: [.sortedKeys]
        ), data.count <= 60 * 1024 {
            emit(object)
        }
        finalStatus = "truncated"
        finalReasons.insert("response_size_limit")
        if let lastIndex = boundedApplications.indices.last,
           var titles = boundedApplications[lastIndex]["windows"] as? [String],
           !titles.isEmpty {
            titles.removeLast()
            boundedApplications[lastIndex]["windows"] = titles
        } else if !helperProcesses.isEmpty {
            var remainingHelpers = helperProcesses
            remainingHelpers.removeLast()
            emitDiscovery(finalStatus, boundedApplications, finalReasons,
                          backgroundApplications: backgroundApplications,
                          helperProcesses: remainingHelpers)
        } else if !backgroundApplications.isEmpty {
            var remainingBackground = backgroundApplications
            remainingBackground.removeLast()
            emitDiscovery(finalStatus, boundedApplications, finalReasons,
                          backgroundApplications: remainingBackground,
                          helperProcesses: helperProcesses)
        } else if !boundedApplications.isEmpty {
            boundedApplications.removeLast()
        } else {
            emit([
                "schema_version": 3,
                "status": "truncated",
                "observed_at": ISO8601DateFormatter().string(from: Date()),
                "applications": [],
                "background_applications": backgroundApplications,
                "helper_processes": helperProcesses,
                "truncation_reasons": finalReasons.sorted()
            ])
        }
    }
}

func remainingSeconds(until deadline: DispatchTime) -> Float {
    let now = DispatchTime.now().uptimeNanoseconds
    let end = deadline.uptimeNanoseconds
    guard end > now else { return 0 }
    return Float(end - now) / 1_000_000_000
}

let input = FileHandle.standardInput.readDataToEndOfFile()

func emitTaskPostcondition(
    _ status: String,
    _ applicationID: String,
    _ condition: String,
    observed: Any = NSNull(),
    processID: Any = NSNull(),
    processInstanceID: Any = NSNull()
) -> Never {
    emit([
        "schema_version": 1,
        "status": status,
        "application_id": applicationID,
        "condition": condition,
        "observed": observed,
        "pid": processID,
        "process_instance_id": processInstanceID,
        "observed_at": ISO8601DateFormatter().string(from: Date()),
        "source_adapter_id": "macos.accessibility",
        "capability_id": "ui.accessibility",
        "capability_operation": "verify_application_state"
    ])
}

if input.count <= 4096,
   let request = try? JSONSerialization.jsonObject(with: input) as? [String: Any],
   request["scope"] as? String == "task_postcondition" {
    guard Set(request.keys) == Set(["scope", "application_id", "condition", "timeout_seconds"]),
          let applicationID = request["application_id"] as? String,
          !applicationID.isEmpty,
          applicationID == applicationID.trimmingCharacters(in: .whitespacesAndNewlines),
          applicationID.count <= 256,
          !applicationID.contains("/"),
          !applicationID.contains("\\"),
          !applicationID.unicodeScalars.contains(where: {
              CharacterSet.controlCharacters.contains($0)
          }),
          let condition = request["condition"] as? String,
          ["application_running", "application_focused"].contains(condition),
          let timeout = request["timeout_seconds"] as? Int,
          (1...30).contains(timeout) else {
        FileHandle.standardError.write(Data("invalid_task_postcondition_request".utf8))
        exit(2)
    }

    guard AXIsProcessTrusted() else {
        emitTaskPostcondition("unavailable", applicationID, condition)
    }
    let matches = NSRunningApplication.runningApplications(withBundleIdentifier: applicationID)
    guard matches.count == 1,
          let application = matches.first,
          !application.isTerminated,
          application.processIdentifier > 0,
          let launchDate = application.launchDate else {
        emitTaskPostcondition("unavailable", applicationID, condition)
    }

    let processID = Int(application.processIdentifier)
    let processInstanceID = "\(processID):\(Int64(launchDate.timeIntervalSince1970 * 1000))"
    let appElement = AXUIElementCreateApplication(application.processIdentifier)
    AXUIElementSetMessagingTimeout(appElement, Float(timeout))
    var accessibilityProcessID: pid_t = 0
    guard AXUIElementGetPid(appElement, &accessibilityProcessID) == .success,
          accessibilityProcessID == application.processIdentifier else {
        emitTaskPostcondition("unavailable", applicationID, condition)
    }
    var rawRole: CFTypeRef?
    guard AXUIElementCopyAttributeValue(
        appElement, kAXRoleAttribute as CFString, &rawRole
    ) == .success,
          rawRole as? String == "AXApplication" else {
        emitTaskPostcondition("unavailable", applicationID, condition)
    }

    let observed: Bool
    if condition == "application_running" {
        observed = true
    } else {
        let isFrontmost = NSWorkspace.shared.frontmostApplication?.processIdentifier
            == application.processIdentifier
        if isFrontmost {
            var rawFocusedWindow: CFTypeRef?
            guard AXUIElementCopyAttributeValue(
                appElement, kAXFocusedWindowAttribute as CFString, &rawFocusedWindow
            ) == .success,
                  let focusedWindow = rawFocusedWindow,
                  CFGetTypeID(focusedWindow) == AXUIElementGetTypeID() else {
                emitTaskPostcondition("unavailable", applicationID, condition)
            }
            let focusedWindowElement = unsafeBitCast(
                focusedWindow, to: AXUIElement.self
            )
            var focusedWindowProcessID: pid_t = 0
            guard AXUIElementGetPid(
                focusedWindowElement, &focusedWindowProcessID
            ) == .success,
                  focusedWindowProcessID == application.processIdentifier else {
                emitTaskPostcondition("unavailable", applicationID, condition)
            }
        }
        observed = isFrontmost
    }

    let currentMatches = NSRunningApplication.runningApplications(
        withBundleIdentifier: applicationID
    )
    guard currentMatches.count == 1,
          let current = currentMatches.first,
          !current.isTerminated,
          current.processIdentifier == application.processIdentifier,
          current.launchDate == launchDate else {
        emitTaskPostcondition("unavailable", applicationID, condition)
    }
    emitTaskPostcondition(
        "complete", applicationID, condition,
        observed: observed,
        processID: processID,
        processInstanceID: processInstanceID
    )
}
if input.count <= 4096,
   let request = try? JSONSerialization.jsonObject(with: input) as? [String: Any],
   request["scope"] as? String == "running_applications" {
    guard Set(request.keys) == Set(["scope", "timeout_seconds", "max_applications", "max_windows"]),
          let timeout = request["timeout_seconds"] as? Int,
          (1...30).contains(timeout),
          let maxApplications = request["max_applications"] as? Int,
          (1...100).contains(maxApplications),
          let maxWindows = request["max_windows"] as? Int,
          (1...100).contains(maxWindows) else {
        FileHandle.standardError.write(Data("invalid_running_application_discovery_request".utf8))
        exit(2)
    }
    guard AXIsProcessTrusted() else {
        emitDiscovery("unavailable", [], [])
    }

    let deadline = DispatchTime.now() + .seconds(timeout)
    let running = NSWorkspace.shared.runningApplications.filter { !$0.isTerminated }
    var applications: [[String: Any]] = []
    var backgroundApplications: [[String: Any]] = []
    var helperProcesses: [[String: Any]] = []
    var applicationIndexes: [String: Int] = [:]
    var backgroundIndexes = Set<String>()
    var helperIndexes = Set<String>()
    var totalWindows = 0
    var truncationReasons = Set<String>()

    func identityKey(_ bundleID: String?, _ name: String) -> String {
        if let bundleID, !bundleID.isEmpty { return "bundle:" + bundleID.lowercased() }
        return "name:" + name.lowercased()
    }
    func appendProcess(_ target: inout [[String: Any]], _ indexes: inout Set<String>,
                       _ bundleID: String?, _ name: String) {
        let key = identityKey(bundleID, name)
        guard indexes.insert(key).inserted else { return }
        if target.count < 100 {
            target.append(["application_id": bundleID as Any? ?? NSNull(), "name": name])
        } else {
            truncationReasons.insert("process_category_limit_reached")
        }
    }

    for app in running {
        if remainingSeconds(until: deadline) <= 0 {
            truncationReasons.insert("time_budget_exhausted")
            break
        }
        let rawBundleID = app.bundleIdentifier?.trimmingCharacters(in: .whitespacesAndNewlines)
        let bundleID = rawBundleID.flatMap { $0.isEmpty ? nil : $0 }
        let rawName = app.localizedName ?? bundleID ?? "Unknown process"
        let safeName = clean(rawName, limit: 256)
            .replacingOccurrences(of: "\\n", with: " ")
            .replacingOccurrences(of: "\\t", with: " ")
        let name = safeName.isEmpty ? "Unknown process" : safeName
        let lowerName = name.lowercased()
        let lowerBundleID = (bundleID ?? "").lowercased()
        let helperIdentity = lowerBundleID.hasPrefix("com.apple.webkit.") || lowerName.contains(".snapshot")
        if helperIdentity || app.activationPolicy == .prohibited {
            appendProcess(&helperProcesses, &helperIndexes, bundleID, name)
            continue
        }
        if app.activationPolicy == .accessory {
            appendProcess(&backgroundApplications, &backgroundIndexes, bundleID, name)
            continue
        }

        let key = identityKey(bundleID, name)
        if applicationIndexes[key] == nil && applications.count >= maxApplications {
            truncationReasons.insert("application_limit_reached")
            break
        }
        if app.processIdentifier <= 0 || bundleID == nil {
            truncationReasons.insert("application_identity_unavailable")
            if applicationIndexes[key] == nil {
                applicationIndexes[key] = applications.count
                applications.append(["application_id": bundleID as Any? ?? NSNull(),
                                      "name": name, "windows": [],
                                      "accessibility_status": "identity_unavailable"])
            }
            continue
        }

        var titles: [String] = []
        var accessibilityStatus = "available"
        if app.isHidden {
            accessibilityStatus = "hidden"
        } else {
            let appElement = AXUIElementCreateApplication(app.processIdentifier)
            let appBudget = remainingSeconds(until: deadline)
            guard appBudget > 0 else {
                truncationReasons.insert("time_budget_exhausted")
                break
            }
            AXUIElementSetMessagingTimeout(appElement, min(Float(timeout), appBudget))
            var rawWindows: CFTypeRef?
            let windowStatus = AXUIElementCopyAttributeValue(appElement, "AXWindows" as CFString, &rawWindows)
            if remainingSeconds(until: deadline) <= 0 {
                truncationReasons.insert("time_budget_exhausted")
                break
            }
            if windowStatus == .success, let windows = rawWindows as? [AXUIElement] {
                for window in windows {
                    if remainingSeconds(until: deadline) <= 0 {
                        truncationReasons.insert("time_budget_exhausted")
                        break
                    }
                    if totalWindows >= maxWindows {
                        truncationReasons.insert("window_limit_reached")
                        break
                    }
                    let queryBudget = remainingSeconds(until: deadline)
                    guard queryBudget > 0 else {
                        truncationReasons.insert("time_budget_exhausted")
                        break
                    }
                    AXUIElementSetMessagingTimeout(window, min(Float(timeout), queryBudget))
                    let minimized = boolAttribute(window, "AXMinimized") == true
                    if remainingSeconds(until: deadline) <= 0 {
                        truncationReasons.insert("time_budget_exhausted")
                        break
                    }
                    let visibleBudget = remainingSeconds(until: deadline)
                    guard visibleBudget > 0 else {
                        truncationReasons.insert("time_budget_exhausted")
                        break
                    }
                    AXUIElementSetMessagingTimeout(window, min(Float(timeout), visibleBudget))
                    let visible = boolAttribute(window, "AXVisible") != false
                    if remainingSeconds(until: deadline) <= 0 {
                        truncationReasons.insert("time_budget_exhausted")
                        break
                    }
                    if minimized || !visible { continue }
                    let titleBudget = remainingSeconds(until: deadline)
                    guard titleBudget > 0 else {
                        truncationReasons.insert("time_budget_exhausted")
                        break
                    }
                    AXUIElementSetMessagingTimeout(window, min(Float(timeout), titleBudget))
                    let title = stringAttribute(window, kAXTitleAttribute as String, 256)
                        .replacingOccurrences(of: "\\n", with: " ")
                        .replacingOccurrences(of: "\\t", with: " ")
                    if remainingSeconds(until: deadline) <= 0 {
                        truncationReasons.insert("time_budget_exhausted")
                        break
                    }
                    if !title.isEmpty {
                        titles.append(title)
                        totalWindows += 1
                    }
                }
            } else if windowStatus == .noValue {
                accessibilityStatus = "no_windows"
            } else {
                accessibilityStatus = "windows_unavailable"
                truncationReasons.insert("accessibility_windows_unavailable")
            }
        }

        let index: Int
        if let existing = applicationIndexes[key] { index = existing }
        else {
            index = applications.count
            applicationIndexes[key] = index
            applications.append(["application_id": clean(bundleID ?? "", limit: 256), "name": name,
                                  "windows": [], "accessibility_status": accessibilityStatus])
        }
        var record = applications[index]
        var merged = record["windows"] as? [String] ?? []
        merged.append(contentsOf: titles)
        record["windows"] = Array(Set(merged)).sorted {
            $0.localizedCaseInsensitiveCompare($1) == .orderedAscending
        }
        let oldStatus = record["accessibility_status"] as? String ?? "available"
        if accessibilityStatus == "available" {
            record["accessibility_status"] = "available"
        } else if oldStatus == "available" {
            record["accessibility_status"] = accessibilityStatus
        }
        applications[index] = record
    }

    applications.sort {
        let left = ($0["name"] as? String ?? "").localizedLowercase
        let right = ($1["name"] as? String ?? "").localizedLowercase
        if left != right { return left < right }
        return ($0["application_id"] as? String ?? "") < ($1["application_id"] as? String ?? "")
    }
    backgroundApplications.sort { ($0["name"] as? String ?? "").localizedLowercase < ($1["name"] as? String ?? "").localizedLowercase }
    helperProcesses.sort { ($0["name"] as? String ?? "").localizedLowercase < ($1["name"] as? String ?? "").localizedLowercase }
    let finalStatus = truncationReasons.isEmpty ? "complete" : "truncated"
    emitDiscovery(finalStatus, applications, truncationReasons,
                  backgroundApplications: backgroundApplications, helperProcesses: helperProcesses)
}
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

// Read the target application's own focused window even while MyAgent is
// foreground for an approval interaction. This helper never activates the
// target app; process and focused-window identity are revalidated after traversal.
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
    let value = secure ? "" : valueAttribute(node, role, 4096)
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
    let childrenStatus = AXUIElementCopyAttributeValue(
        node,
        "AXChildren" as CFString,
        &rawChildren
    )
    if childrenStatus == .noValue {
        // A leaf with no AXChildren is normal and does not make traversal partial.
        return
    }
    guard childrenStatus == .success,
          let children = rawChildren as? [AXUIElement] else {
        // Do not silently treat AX errors or malformed child values as leaves:
        // that would incorrectly report a partially traversed UI tree as complete.
        truncated = true
        return
    }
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
guard AXUIElementCopyAttributeValue(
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
