import 'dart:convert';

import 'package:flutter/foundation.dart';
import 'package:webview_flutter/webview_flutter.dart';

/// One image found inside a Provider's rendered answer.
class ProviderResponseImage {
  const ProviderResponseImage({
    required this.src,
    required this.width,
    required this.height,
    required this.before,
    this.assetId,
  });

  final String src;
  final int width;
  final int height;

  /// Visible text immediately preceding the image in the Provider page.
  final String before;

  /// Opaque local Backend ID once the image was downloaded and stored.
  final String? assetId;

  ProviderResponseImage withAssetId(String? id) => ProviderResponseImage(
        src: src,
        width: width,
        height: height,
        before: before,
        assetId: id,
      );
}

/// Reads images from the completed Provider answer, downloads them inside the
/// Provider WebView (so login-protected URLs work), stores them locally through
/// the Backend and re-inserts opaque `[MYAGENT_ANSWER_IMAGE:id:w:h]` markers
/// into the response text at their original position and rendered size.
/// Provider URLs never enter the response text.
class ProviderResponseImages {
  ProviderResponseImages._();

  static const int maxImages = 12;
  static const int minDimension = 48;
  static const int maxDimension = 2000;
  static const int maxUrlLength = 2048;
  static const Duration javascriptTimeout = Duration(seconds: 5);

  static Future<List<ProviderResponseImage>> collect({
    required WebViewController controller,
    required String requestId,
    required int? generation,
  }) async {
    final script = r'''
(() => {
  const requestId = __REQUEST_ID__;
  const generation = __GENERATION__;
  const probe = window.__myagentDomCompletionProbe;
  if (!probe || probe.capture_request_id !== requestId ||
      (generation > 0 && probe.fresh_thread_generation !== generation) ||
      !probe.node || !probe.node.isConnected) {
    return JSON.stringify([]);
  }
  const node = probe.node;
  const images = [];
  for (const img of Array.from(node.querySelectorAll('img'))) {
    if (images.length >= __MAX__) break;
    const src = String(img.currentSrc || img.src || '');
    if (!/^https:\/\//i.test(src) || src.length > __MAX_URL__) continue;
    const rect = img.getBoundingClientRect();
    const style = getComputedStyle(img);
    const width = Math.round(rect.width), height = Math.round(rect.height);
    if (style.display === 'none' || style.visibility === 'hidden' ||
        width < __MIN__ || height < __MIN__) continue;
    let before = '';
    try {
      const range = document.createRange();
      range.setStart(node, 0);
      range.setEndBefore(img);
      before = String(range.toString() || '').replace(/\s+/g, ' ').trim().slice(-60);
    } catch (_) {}
    images.push({src, width, height, before});
  }
  return JSON.stringify(images);
})();
'''
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__GENERATION__', (generation ?? 0).toString())
        .replaceAll('__MAX__', maxImages.toString())
        .replaceAll('__MAX_URL__', maxUrlLength.toString())
        .replaceAll('__MIN__', minDimension.toString());
    try {
      final raw = await controller
          .runJavaScriptReturningResult(script)
          .timeout(javascriptTimeout);
      return parse(raw);
    } catch (error) {
      debugPrint('PROVIDER RESPONSE IMAGES UNAVAILABLE type=${error.runtimeType}');
      return const <ProviderResponseImage>[];
    }
  }

  @visibleForTesting
  static List<ProviderResponseImage> parse(Object? raw) {
    Object? decoded = raw;
    try {
      if (decoded is String) {
        decoded = jsonDecode(decoded);
        if (decoded is String) decoded = jsonDecode(decoded);
      }
    } catch (_) {
      return const <ProviderResponseImage>[];
    }
    if (decoded is! List) return const <ProviderResponseImage>[];
    final images = <ProviderResponseImage>[];
    for (final item in decoded) {
      if (item is! Map || images.length >= maxImages) continue;
      final src = item['src'];
      final width = item['width'];
      final height = item['height'];
      final before = item['before'];
      if (src is! String || !isSafeImageUrl(src)) continue;
      if (width is! num || height is! num) continue;
      final w = width.round(), h = height.round();
      if (w < minDimension || h < minDimension) continue;
      images.add(ProviderResponseImage(
        src: src,
        width: w > maxDimension ? maxDimension : w,
        height: h > maxDimension ? maxDimension : h,
        before: before is String ? before : '',
      ));
    }
    return List.unmodifiable(images);
  }

  @visibleForTesting
  static bool isSafeImageUrl(String value) {
    if (value.length > maxUrlLength) return false;
    final uri = Uri.tryParse(value);
    return uri != null &&
        uri.scheme == 'https' &&
        uri.host.isNotEmpty &&
        uri.userInfo.isEmpty;
  }

  static final RegExp _asyncImageTag = RegExp(
    r'<AsyncImage(?:Group)?\b[^>]*/\s*>',
    caseSensitive: false,
  );

  /// Inserts [images] into [response]. Only images with an [assetId] produce a
  /// marker; the others are dropped but still consume their ChatGPT
  /// `<AsyncImage .../>` placeholder so later images stay aligned. Placeholders
  /// are replaced one-to-one in order; otherwise each image is placed after the
  /// text that preceded it on the Provider page, or appended at the end when
  /// that text cannot be located.
  @visibleForTesting
  static String embed(String response, List<ProviderResponseImage> images) {
    if (images.isEmpty) return response;
    var remaining = List<ProviderResponseImage>.of(images);
    var result = response;

    if (_asyncImageTag.hasMatch(result)) {
      var next = 0;
      result = result.replaceAllMapped(_asyncImageTag, (match) {
        if (next >= remaining.length) return '';
        final image = remaining[next++];
        return image.assetId == null ? '' : _imageTag(image);
      });
      remaining = remaining.sublist(next);
      if (remaining.isEmpty) return result;
    }

    final insertions = <int, List<String>>{};
    final trailing = <String>[];
    for (final image in remaining) {
      if (image.assetId == null) continue;
      final index = _locateInsertionIndex(result, image.before);
      if (index == null) {
        trailing.add(_imageTag(image));
      } else {
        insertions.putIfAbsent(index, () => <String>[]).add(_imageTag(image));
      }
    }
    final indexes = insertions.keys.toList()..sort((a, b) => b.compareTo(a));
    for (final index in indexes) {
      final block = '\n\n${insertions[index]!.join('\n\n')}\n\n';
      result = result.substring(0, index) + block + result.substring(index);
    }
    if (trailing.isNotEmpty) {
      result = '$result\n\n${trailing.join('\n\n')}';
    }
    return result;
  }

  static int? _locateInsertionIndex(String response, String before) {
    final snippet = before.trim();
    if (snippet.isEmpty) return null;
    // Try progressively shorter tails: Markdown punctuation can differ from
    // the rendered text, so a shorter tail is more likely to match.
    for (final length in const [60, 32, 16]) {
      final tail = snippet.length > length
          ? snippet.substring(snippet.length - length)
          : snippet;
      final pattern = tail
          .split(RegExp(r'\s+'))
          .where((part) => part.isNotEmpty)
          .map(RegExp.escape)
          .join(r'\s+');
      if (pattern.isEmpty) continue;
      final matches = RegExp(pattern).allMatches(response).toList();
      if (matches.isEmpty) continue;
      // Place after the end of the line that contains the matched text.
      final end = matches.last.end;
      final lineEnd = response.indexOf('\n', end);
      return lineEnd == -1 ? response.length : lineEnd;
    }
    return null;
  }

  static String _imageTag(ProviderResponseImage image) =>
      '[MYAGENT_ANSWER_IMAGE:${image.assetId}:${image.width}:${image.height}]';

  // ---------------------------------------------------------------------
  // WebView download
  // ---------------------------------------------------------------------

  static const Duration downloadTimeout = Duration(seconds: 30);
  static const Duration pollInterval = Duration(milliseconds: 250);
  static const int chunkSize = 512 * 1024;
  static const int maxImageBytes = 4 * 1024 * 1024;
  static const int maxTotalBytes = 16 * 1024 * 1024;

  /// Downloads every image inside the Provider WebView and returns one entry
  /// per input (same order): `{media_type, image_base64}` or null on failure.
  static Future<List<Map<String, String>?>> downloadInWebView({
    required WebViewController controller,
    required String requestId,
    required List<ProviderResponseImage> images,
  }) async {
    final results = List<Map<String, String>?>.filled(images.length, null);
    if (images.isEmpty) return results;
    final startScript = r'''
(() => {
  const requestId = __REQUEST_ID__;
  const sources = __SOURCES__;
  const maxBytes = __MAX_BYTES__;
  const maxTotal = __MAX_TOTAL__;
  const supported = ['image/jpeg', 'image/png', 'image/webp'];
  const state = {request_id: requestId, status: 'pending', items: sources.map(() => null)};
  window.__myagentAnswerImages = state;
  const readBase64 = (blob) => new Promise((resolve, reject) => {
    const reader = new FileReader();
    reader.onerror = () => reject(new Error('read'));
    reader.onload = () => {
      const value = String(reader.result || '');
      const comma = value.indexOf(',');
      resolve(comma >= 0 ? value.slice(comma + 1) : '');
    };
    reader.readAsDataURL(blob);
  });
  const toPng = async (blob) => {
    const bitmap = await createImageBitmap(blob);
    const canvas = document.createElement('canvas');
    canvas.width = bitmap.width; canvas.height = bitmap.height;
    canvas.getContext('2d').drawImage(bitmap, 0, 0);
    return await new Promise((resolve, reject) =>
      canvas.toBlob((out) => out ? resolve(out) : reject(new Error('png')), 'image/png'));
  };
  const download = async (src) => {
    if (!/^https:\/\//i.test(src)) return null;
    let response = null;
    for (const credentials of ['include', 'omit']) {
      try {
        response = await fetch(src, {credentials: credentials});
        if (response.ok) break;
      } catch (_) { response = null; }
    }
    if (!response || !response.ok) return null;
    let blob = await response.blob();
    if (blob.size < 1 || blob.size > maxBytes * 4) return null;
    if (!supported.includes(blob.type)) blob = await toPng(blob);
    if (blob.size < 1 || blob.size > maxBytes || !supported.includes(blob.type)) return null;
    return {media_type: blob.type, size: blob.size, b64: await readBase64(blob)};
  };
  (async () => {
    let total = 0;
    try {
      for (let i = 0; i < sources.length; i++) {
        try {
          const item = await download(sources[i]);
          if (item && total + item.size <= maxTotal) {
            total += item.size;
            state.items[i] = item;
          }
        } catch (_) {}
      }
    } finally {
      state.status = 'complete';
    }
  })();
  return JSON.stringify({started: true});
})();
'''
        .replaceAll('__REQUEST_ID__', jsonEncode(requestId))
        .replaceAll('__SOURCES__', jsonEncode(images.map((i) => i.src).toList()))
        .replaceAll('__MAX_BYTES__', maxImageBytes.toString())
        .replaceAll('__MAX_TOTAL__', maxTotalBytes.toString());
    try {
      final started = _decodeJson(await controller
          .runJavaScriptReturningResult(startScript)
          .timeout(javascriptTimeout));
      if (started is! Map || started['started'] != true) return results;
      final deadline = DateTime.now().add(downloadTimeout);
      var complete = false;
      final statusScript = '''
(() => {
  const state = window.__myagentAnswerImages;
  if (!state || state.request_id !== ${jsonEncode(requestId)}) return JSON.stringify({status: 'missing'});
  return JSON.stringify({
    status: state.status,
    items: state.items.map((item) => item ? {media_type: item.media_type, length: item.b64.length} : null)
  });
})();
''';
      Map? status;
      while (DateTime.now().isBefore(deadline)) {
        await Future<void>.delayed(pollInterval);
        final decoded = _decodeJson(await controller
            .runJavaScriptReturningResult(statusScript)
            .timeout(javascriptTimeout));
        if (decoded is! Map || decoded['status'] == 'missing') return results;
        if (decoded['status'] == 'complete') {
          status = decoded;
          complete = true;
          break;
        }
      }
      if (!complete || status == null) return results;
      final items = status['items'];
      if (items is! List) return results;
      for (var index = 0; index < items.length && index < results.length; index++) {
        final item = items[index];
        if (item is! Map) continue;
        final mediaType = item['media_type'];
        final length = item['length'];
        if (mediaType is! String || length is! num || length < 1) continue;
        final buffer = StringBuffer();
        var offset = 0;
        var ok = true;
        while (offset < length) {
          final chunkScript = '''
(() => {
  const state = window.__myagentAnswerImages;
  const item = state && state.request_id === ${jsonEncode(requestId)} ? state.items[$index] : null;
  return item ? item.b64.slice($offset, ${offset + chunkSize}) : '';
})();
''';
          final raw = await controller
              .runJavaScriptReturningResult(chunkScript)
              .timeout(javascriptTimeout);
          final chunk = _decodeChunk(raw);
          if (chunk == null || chunk.isEmpty) {
            ok = false;
            break;
          }
          buffer.write(chunk);
          offset += chunk.length;
        }
        if (ok && buffer.length == length.toInt()) {
          results[index] = {
            'media_type': mediaType,
            'image_base64': buffer.toString(),
          };
        }
      }
    } catch (error) {
      debugPrint('PROVIDER RESPONSE IMAGES DOWNLOAD FAILED type=${error.runtimeType}');
    } finally {
      try {
        await controller.runJavaScriptReturningResult(
          'window.__myagentAnswerImages = null; true;',
        );
      } catch (_) {}
    }
    return results;
  }

  static Object? _decodeJson(Object? raw) {
    Object? decoded = raw;
    try {
      if (decoded is String) {
        decoded = jsonDecode(decoded);
        if (decoded is String) decoded = jsonDecode(decoded);
      }
    } catch (_) {
      return null;
    }
    return decoded;
  }

  /// A raw base64 chunk, possibly wrapped in JSON quotes by the platform.
  static String? _decodeChunk(Object? raw) {
    if (raw is! String) return null;
    try {
      final decoded = jsonDecode(raw);
      if (decoded is String) return decoded;
    } catch (_) {}
    return raw;
  }
}
