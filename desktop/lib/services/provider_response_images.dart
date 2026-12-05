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
  });

  final String src;
  final int width;
  final int height;

  /// Visible text immediately preceding the image in the Provider page.
  final String before;
}

/// Reads images from the completed Provider answer and re-inserts them, with
/// their rendered size and approximate position, into the response text as
/// `<img>` markup. The chat renderer sanitizes this markup and loads the
/// original HTTPS addresses.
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

  /// Inserts [images] into [response]. ChatGPT `<AsyncImage .../>` placeholders
  /// are replaced one-to-one in order; otherwise each image is placed after
  /// the text that preceded it on the Provider page, or appended at the end
  /// when that text cannot be located.
  @visibleForTesting
  static String embed(String response, List<ProviderResponseImage> images) {
    if (images.isEmpty) return response;
    var remaining = List<ProviderResponseImage>.of(images);
    var result = response;

    if (_asyncImageTag.hasMatch(result)) {
      var next = 0;
      result = result.replaceAllMapped(_asyncImageTag, (match) {
        if (next >= remaining.length) return '';
        return _imageTag(remaining[next++]);
      });
      remaining = remaining.sublist(next);
      if (remaining.isEmpty) return result;
    }

    final insertions = <int, List<String>>{};
    final trailing = <String>[];
    for (final image in remaining) {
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
      '<img src="${const HtmlEscape(HtmlEscapeMode.attribute).convert(image.src)}" '
      'width="${image.width}" height="${image.height}">';
}
