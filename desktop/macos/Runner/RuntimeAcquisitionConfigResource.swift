import Foundation

enum RuntimeAcquisitionConfigResource {
  static let maximumSizeBytes = 64 * 1024

  /// Reads only a bounded regular bundle resource and returns strict UTF-8 JSON.
  /// Schema/trust validation remains the backend's responsibility.
  static func read(from url: URL?) -> String? {
    guard let url else {
      return nil
    }

    do {
      let values = try url.resourceValues(forKeys: [.isSymbolicLinkKey, .isRegularFileKey, .fileSizeKey])
      guard values.isSymbolicLink != true,
            values.isRegularFile == true,
            let fileSize = values.fileSize,
            fileSize >= 0,
            fileSize <= maximumSizeBytes else {
        return nil
      }

      // Bound the read itself, not only the metadata check, so a changed or
      // unexpectedly large resource cannot force an unbounded allocation.
      let handle = try FileHandle(forReadingFrom: url)
      defer { try? handle.close() }
      guard let data = try handle.read(upToCount: maximumSizeBytes + 1),
            data.count <= maximumSizeBytes,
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

  /// Reads a developer-supplied Debug trust config without changing Release
  /// bundle-resource behavior. The config must be outside the app bundle and
  /// use an isolated Development Trust Domain.
  static func readDebug(from url: URL?, outsideBundle bundleURL: URL?) -> String? {
    guard let url,
          let bundleURL,
          url.isFileURL,
          url.path.hasPrefix("/") else {
      return nil
    }

    let canonicalURL = url.resolvingSymlinksInPath().standardizedFileURL
    let canonicalBundleURL = bundleURL.resolvingSymlinksInPath().standardizedFileURL
    guard canonicalURL.path != canonicalBundleURL.path,
          !canonicalURL.path.hasPrefix(canonicalBundleURL.path + "/"),
          let text = read(from: url),
          let data = text.data(using: .utf8),
          let object = try? JSONSerialization.jsonObject(with: data, options: []),
          let document = object as? [String: Any],
          let trustStore = document["trust_store"] as? [String: Any],
          let trustDomain = trustStore["trust_domain"] as? String,
          trustDomain.hasPrefix("myagent-debug-") else {
      return nil
    }
    return text
  }
}
