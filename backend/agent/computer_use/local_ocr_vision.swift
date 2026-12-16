import Foundation
import ImageIO
import Vision

func fail(_ code: String) -> Never {
    FileHandle.standardError.write(Data(code.utf8))
    exit(2)
}

guard CommandLine.arguments.count == 2 else { fail("local_ocr_invalid_arguments") }
let imageURL = URL(fileURLWithPath: CommandLine.arguments[1], isDirectory: false)
guard let values = try? imageURL.resourceValues(forKeys: [.isRegularFileKey, .isSymbolicLinkKey, .fileSizeKey]),
      values.isRegularFile == true,
      values.isSymbolicLink != true,
      let fileSize = values.fileSize,
      fileSize > 0,
      fileSize <= 4 * 1024 * 1024,
      let source = CGImageSourceCreateWithURL(imageURL as CFURL, nil),
      CGImageSourceGetCount(source) == 1,
      let image = CGImageSourceCreateImageAtIndex(source, 0, nil),
      image.width > 0,
      image.height > 0,
      image.width <= 4096,
      image.height <= 4096,
      image.width * image.height <= 4_194_304 else {
    fail("local_ocr_image_invalid")
}

let request = VNRecognizeTextRequest()
request.recognitionLevel = .accurate
request.usesLanguageCorrection = false
request.automaticallyDetectsLanguage = true
request.minimumTextHeight = 0.008
do {
    try VNImageRequestHandler(cgImage: image).perform([request])
} catch {
    fail("local_ocr_vision_failed")
}

let observations = request.results ?? []
let limited = observations.count > 256
let lines: [[String: Any]] = observations.prefix(256).compactMap { observation in
    guard let candidate = observation.topCandidates(1).first else { return nil }
    let box = observation.boundingBox
    guard box.origin.x.isFinite,
          box.origin.y.isFinite,
          box.size.width.isFinite,
          box.size.height.isFinite,
          box.origin.x >= 0,
          box.origin.y >= 0,
          box.size.width > 0,
          box.size.height > 0,
          box.maxX <= 1.000001,
          box.maxY <= 1.000001 else { return nil }
    let text = String(candidate.string.prefix(256))
    return [
        "text": text,
        "confidence": Double(candidate.confidence),
        "bounding_box": [
            "x": Double(box.origin.x),
            "y": Double(box.origin.y),
            "width": Double(box.size.width),
            "height": Double(box.size.height)
        ]
    ]
}
let result: [String: Any] = [
    "schema_version": 1,
    "status": limited ? "truncated" : "complete",
    "lines": lines,
    "truncated": limited
]
guard let data = try? JSONSerialization.data(withJSONObject: result, options: [.sortedKeys]),
      data.count <= 256 * 1024 else {
    fail("local_ocr_result_encoding_failed")
}
FileHandle.standardOutput.write(data)
