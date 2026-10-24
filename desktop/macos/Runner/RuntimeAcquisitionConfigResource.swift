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

      let data = try Data(contentsOf: url, options: [.mappedIfSafe])
      guard data.count <= maximumSizeBytes,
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
}
