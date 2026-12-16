import Foundation

enum RuntimeExtensionTrustConfigResource {
  static let maximumSizeBytes = 64 * 1024
  private static let debugDomainPrefix = "runtime-extension-myagent-debug-"

  /// Reads the immutable Release bundle resource. Development trust is never accepted.
  static func read(from url: URL?) -> String? {
    guard let text = readBoundedJson(from: url),
          let document = parseDocument(text),
          let trustStore = document["trust_store"] as? [String: Any],
          let domain = trustStore["trust_domain"] as? String,
          domain.hasPrefix("runtime-extension-"),
          !domain.hasPrefix(debugDomainPrefix) else {
      return nil
    }
    return text
  }

  /// Reads only an explicitly selected external Debug config in its isolated trust domain.
  static func readDebug(from url: URL?, outsideBundle bundleURL: URL?) -> String? {
    guard let url, let bundleURL, url.isFileURL, url.path.hasPrefix("/"),
          !url.path.contains("\0") else {
      return nil
    }
    let canonicalURL = url.resolvingSymlinksInPath().standardizedFileURL
    let canonicalBundleURL = bundleURL.resolvingSymlinksInPath().standardizedFileURL
    guard canonicalURL.path != canonicalBundleURL.path,
          !canonicalURL.path.hasPrefix(canonicalBundleURL.path + "/"),
          let text = readBoundedJson(from: url),
          let document = parseDocument(text),
          let trustStore = document["trust_store"] as? [String: Any],
          let domain = trustStore["trust_domain"] as? String,
          domain.hasPrefix(debugDomainPrefix) else {
      return nil
    }
    return text
  }

  private static func parseDocument(_ text: String) -> [String: Any]? {
    guard let data = text.data(using: .utf8),
          let document = try? JSONSerialization.jsonObject(with: data, options: []) as? [String: Any],
          Set(document.keys) == Set([
            "schema_version", "trust_store", "publisher_by_key_id", "revoked_extension_ids"
          ]),
          document["schema_version"] as? Int == 1 else {
      return nil
    }
    return document
  }

  private static func readBoundedJson(from url: URL?) -> String? {
    guard let url, !url.path.contains("\0") else { return nil }
    do {
      let values = try url.resourceValues(forKeys: [
        .isSymbolicLinkKey, .isRegularFileKey, .fileSizeKey
      ])
      guard values.isSymbolicLink != true,
            values.isRegularFile == true,
            let size = values.fileSize,
            size > 0,
            size <= maximumSizeBytes else {
        return nil
      }
      let handle = try FileHandle(forReadingFrom: url)
      defer { try? handle.close() }
      guard let data = try handle.read(upToCount: maximumSizeBytes + 1),
            !data.isEmpty,
            data.count <= maximumSizeBytes,
            let text = String(data: data, encoding: .utf8) else {
        return nil
      }
      return text
    } catch {
      return nil
    }
  }
}
