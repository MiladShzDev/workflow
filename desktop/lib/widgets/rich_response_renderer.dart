import 'dart:convert';

import 'package:http/http.dart' as http;

import 'package:flutter/material.dart';
import 'package:flutter/services.dart';
import 'package:flutter_html/flutter_html.dart';
import 'package:html/dom.dart' as dom;
import 'package:html/parser.dart' as html_parser;
import 'package:markdown/markdown.dart' as markdown;
import 'package:url_launcher/url_launcher.dart';
import '../design_system/myagent_tokens.dart';

/// Renders provider output as user-facing content instead of exposing markup.
///
/// Provider text is untrusted. This widget converts Markdown to HTML, then
/// rebuilds a small allowlist of HTML elements and attributes before rendering.
/// It never executes scripts or stylesheets and allows only a small, validated
/// subset of inline CSS declarations.
class RichResponseRenderer extends StatefulWidget {
  const RichResponseRenderer({
    super.key,
    required this.content,
    this.textColor = const Color(0xffD4D4D8),
    this.imageQueryResolver,
    this.preserveProviderContent = false,
  });

  final String content;
  final Color textColor;
  final ImageQueryResolver? imageQueryResolver;
  /// Keeps ordinary CHAT/QUESTION provider text intact; rendering may sanitize
  /// active HTML, but does not reinterpret MYAGENT/DIL component syntax.
  final bool preserveProviderContent;

  /// Whether [value] contains Markdown or HTML/provider-component markup that
  /// this renderer should present instead of showing it as raw text.
  static bool containsRichMarkup(String value) =>
      _RichResponseRendererState.containsRichMarkup(value);

  @override
  State<RichResponseRenderer> createState() => _RichResponseRendererState();
}

typedef ImageQueryResolver = Future<String?> Function(String query);

class _ImageFallback extends StatelessWidget {
  const _ImageFallback({
    required this.label,
    this.progress,
    this.failed = false,
  });

  final String label;
  final double? progress;
  final bool failed;

  @override
  Widget build(BuildContext context) {
    final colors = Theme.of(context).colorScheme;
    return Container(
      width: double.infinity,
      constraints: const BoxConstraints(minHeight: 100, maxHeight: 220),
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: colors.surfaceContainerHighest.withValues(alpha: 0.35),
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: colors.outlineVariant),
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        mainAxisAlignment: MainAxisAlignment.center,
        children: [
          Icon(
            failed ? Icons.broken_image_outlined : Icons.image_outlined,
            color: colors.onSurfaceVariant,
            size: 28,
          ),
          const SizedBox(height: 8),
          Text(label, textAlign: TextAlign.center, style: TextStyle(color: colors.onSurfaceVariant)),
          if (progress != null) ...[
            const SizedBox(height: 10),
            LinearProgressIndicator(value: progress),
          ],
        ],
      ),
    );
  }
}

class _RichResponseRendererState extends State<RichResponseRenderer> {
  Future<Map<String, String>>? _imageUrlsFuture;

  @override
  void initState() { super.initState(); _startImageResolution(); }

  @override
  void didUpdateWidget(covariant RichResponseRenderer oldWidget) {
    super.didUpdateWidget(oldWidget);
    if (oldWidget.content != widget.content || oldWidget.imageQueryResolver != widget.imageQueryResolver) _startImageResolution();
  }

  void _startImageResolution() {
    _imageUrlsFuture = widget.preserveProviderContent
        ? Future.value(const <String, String>{})
        : _resolveImageUrls(_extractImageQueries(widget.content), widget.imageQueryResolver);
  }

  Future<Map<String, String>> _resolveImageUrls(List<String> queries, ImageQueryResolver? resolver) async {
    final result = <String, String>{};
    for (final query in queries.take(4)) {
      try {
        final url = await (resolver ?? _resolveCommonsImage)(query).timeout(const Duration(seconds: 6));
        if (url != null && _isHttpUrl(url)) result[query] = url;
      } catch (_) { /* Best effort; preserve the text response on lookup failure. */ }
    }
    return result;
  }

  static Future<String?> _resolveCommonsImage(String query) async {
    final uri = Uri.https('commons.wikimedia.org', '/w/api.php', {'action':'query','generator':'search','gsrsearch':'filetype:bitmap $query','gsrnamespace':'6','gsrlimit':'1','prop':'imageinfo','iiprop':'url','iiurlwidth':'900','format':'json','origin':'*'});
    final response = await http.get(uri, headers: const {'Accept':'application/json','User-Agent':'MYAGENT-Desktop/1.0'}).timeout(const Duration(seconds: 5));
    if (response.statusCode != 200) return null;
    final payload = jsonDecode(response.body);
    if (payload is! Map || payload['query'] is! Map) return null;
    final pages = (payload['query'] as Map)['pages'];
    if (pages is! Map) return null;
    for (final page in pages.values) {
      if (page is! Map || page['imageinfo'] is! List) continue;
      final infos = page['imageinfo'] as List;
      if (infos.isEmpty || infos.first is! Map) continue;
      final info = infos.first as Map;
      final url = info['thumburl'] ?? info['url'];
      if (url is String && _isCommonsImageUrl(url)) return url;
    }
    return null;
  }

  static bool _isCommonsImageUrl(String value) {
    final uri = Uri.tryParse(value);
    return uri != null && uri.scheme == 'https' && {'commons.wikimedia.org','upload.wikimedia.org'}.contains(uri.host);
  }

  static List<String> _extractImageQueries(String input) {
    final queries = <String>{};
    for (final match in _asyncImageTag.allMatches(input)) {
      final source = match.group(1) ?? '';
      final attrs = _parseAttributes(source);
      final src = attrs['src'];
      if (src != null && _isHttpUrl(src)) continue;
      final array = RegExp(r'query\s*=\s*\{?\s*\[(.*?)\]', dotAll: true).firstMatch(source);
      final values = array == null ? <String>[(attrs['query'] ?? '').trim()] : RegExp(r'''["\x27]([^"\x27]+)["\x27]''').allMatches(array.group(1)!).map((m) => m.group(1)!.trim()).toList();
      for (final value in values) { if (value.isNotEmpty) queries.add(value); }
    }
    return queries.toList(growable: false);
  }

  static final RegExp _fencedCode = RegExp(r'```([^\n]*)\n([\s\S]*?)```');
  static final RegExp _entityTag = RegExp(r'<Entity\b([^>]*)/\s*>', caseSensitive: false);
  static final RegExp _citeTag = RegExp(r'<Cite\b[^>]*/\s*>', caseSensitive: false);
  static final RegExp _asyncImageTag = RegExp(
    r'<AsyncImage(?:Group)?\b([^>]*)/\s*>',
    caseSensitive: false,
  );
  static final RegExp _attribute = RegExp(r'''([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s]+))''');
  // These are ChatGPT/DIL layout primitives, not standard HTML. Remove their
  // wrappers before Markdown parsing so the contained text is still formatted.
  static final RegExp _layoutComponent = RegExp(
    r'</?(?:box|row|col|flow|flow-item|grid|grid-item|card|'
    r'pressable|text|title|caption|label)\b[^>]*>',
    caseSensitive: false,
  );
  static final RegExp _iconComponent = RegExp(
    r'<icon\b([^>]*)/\s*>',
    caseSensitive: false,
  );

  static const _allowedTags = <String>{
    'a', 'b', 'blockquote', 'br', 'code', 'del', 'div', 'em', 'figcaption',
    'figure', 'h1', 'h2', 'h3', 'h4', 'h5', 'h6', 'hr', 'i', 'img', 'li',
    'ol', 'p', 'pre', 's', 'span', 'strong', 'table', 'tbody', 'td', 'th',
    'thead', 'tr', 'u', 'ul',
  };
  static const _voidTags = <String>{'br', 'hr', 'img'};
  static const _discardTags = <String>{
    'script', 'style', 'iframe', 'object', 'embed', 'form', 'input', 'button',
    'svg', 'math', 'video', 'audio', 'source',
  };

  static bool containsRichMarkup(String value) {
    final markdownMarkup = RegExp(
      r'(^\s{0,3}#{1,6}\s|\*\*|__|~~|^\s*[-*+]\s+|^\s*\d+\.\s+|'
      r'\[[^\]]+\]\([^)]+\)|!\[[^\]]*\]\([^)]+\)|'
      r'^\s*\|?.+\|.+\n\s*\|?\s*:?-{3,}:?\s*\|)',
      caseSensitive: false,
      multiLine: true,
    ).hasMatch(value);
    if (markdownMarkup) return true;

    // Raw HTML and supported DIL tags also require sanitization/normalization;
    // otherwise they leak as source text instead of safe rendered content.
    return RegExp(
      r'<\s*/?\s*(?:a|p|div|span|h[1-6]|ul|ol|li|blockquote|pre|code|'
      r'table|thead|tbody|tr|th|td|img|figure|figcaption|Entity|Cite|'
      r'AsyncImage(?:Group)?|icon|box|row|col|flow|flow-item|grid|grid-item|'
      r'card|pressable|text|title|caption|label|checkbox)\b',
      caseSensitive: false,
    ).hasMatch(value);
  }
  @override
  Widget build(BuildContext context) {
    if (widget.preserveProviderContent || _extractImageQueries(widget.content).isEmpty) {
      return _buildContent(context, const <String, String>{});
    }
    return FutureBuilder<Map<String, String>>(future: _imageUrlsFuture, builder: (context, snapshot) => _buildContent(context, snapshot.data ?? const <String, String>{}));
  }

  Widget _buildContent(BuildContext context, Map<String, String> imageUrls) {
    if (!widget.preserveProviderContent && _fencedCode.hasMatch(widget.content)) {
      final children = <Widget>[];
      var offset = 0;
      for (final match in _fencedCode.allMatches(widget.content)) {
        if (match.start > offset) {
          final prose = widget.content.substring(offset, match.start).trim();
          if (prose.trim().isNotEmpty) {
            children.add(_buildSingleContent(context, prose, imageUrls));
          }
        }
        children.add(_buildCodeBlock(
          context,
          match.group(2) ?? '',
          (match.group(1) ?? '').trim(),
        ));
        offset = match.end;
      }
      if (offset < widget.content.length) {
        final prose = widget.content.substring(offset).trim();
        if (prose.trim().isNotEmpty) {
          children.add(_buildSingleContent(context, prose, imageUrls));
        }
      }
      return Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: children,
      );
    }
    return _buildSingleContent(context, widget.content, imageUrls);
  }

  Widget _buildCodeBlock(BuildContext context, String code, String language) {
    final colors = Theme.of(context).colorScheme;
    return Container(
      margin: const EdgeInsets.only(top: 6, bottom: 14),
      decoration: BoxDecoration(
        color: MyAgentTokens.surface,
        borderRadius: BorderRadius.circular(10),
        border: Border.all(color: colors.outlineVariant.withValues(alpha: 0.55)),
      ),
      clipBehavior: Clip.antiAlias,
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Container(
            color: MyAgentTokens.surfaceRaised,
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 7),
            child: Row(
              children: [
                Expanded(
                  child: Text(
                    language.isEmpty ? 'CODE' : language.toUpperCase(),
                    style: const TextStyle(
                      color: Color(0xffA1A1AA),
                      fontSize: 11,
                      fontWeight: FontWeight.w600,
                      letterSpacing: 0.7,
                    ),
                  ),
                ),
                TextButton.icon(
                  onPressed: () async {
                    await Clipboard.setData(ClipboardData(text: code));
                    if (!context.mounted) return;
                    ScaffoldMessenger.maybeOf(context)?.showSnackBar(
                      const SnackBar(
                        content: Text('کد کپی شد'),
                        duration: Duration(seconds: 1),
                      ),
                    );
                  },
                  icon: const Icon(Icons.copy_rounded, size: 14),
                  label: const Text('کپی'),
                  style: TextButton.styleFrom(
                    foregroundColor: const Color(0xffD4D4D8),
                    visualDensity: VisualDensity.compact,
                    padding: const EdgeInsets.symmetric(horizontal: 8),
                  ),
                ),
              ],
            ),
          ),
          SingleChildScrollView(
            scrollDirection: Axis.horizontal,
            padding: const EdgeInsets.all(14),
            child: SelectableText(
              code,
              style: const TextStyle(
                color: Color(0xffE4E4E7),
                fontFamily: 'monospace',
                fontSize: 13,
                height: 1.5,
              ),
            ),
          ),
        ],
      ),
    );
  }

  Widget _buildSingleContent(
    BuildContext context,
    String content,
    Map<String, String> imageUrls,
  ) {
    final textColor = widget.textColor;
    if (!containsRichMarkup(content)) return SelectableText(content, style: TextStyle(color: textColor, height: 1.4));
    // Ordinary CHAT/QUESTION responses are provider-owned content. Convert
    // Markdown for presentation and sanitize HTML for safety, but do not strip
    // DIL-like text, rewrite entities, resolve image queries, or reshape it.
    final normalized = widget.preserveProviderContent
        ? _normalizeProviderImageComponents(content)
        : _normalizeProviderComponents(content, imageUrls);
    final converted = markdown.markdownToHtml(
      normalized,
      extensionSet: markdown.ExtensionSet.gitHubWeb,
    );
    final safeHtml = _sanitizeHtml(converted);

    return Html(
      data: safeHtml,
      style: {
        'body': Style(
          margin: Margins.zero,
          padding: HtmlPaddings.zero,
          color: textColor,
          fontSize: FontSize(14),
          lineHeight: const LineHeight(1.4),
        ),
        'p': Style(
          margin: Margins.only(bottom: 10),
          lineHeight: const LineHeight(1.55),
        ),
        'h1': Style(
          fontSize: FontSize(24),
          fontWeight: FontWeight.bold,
          margin: Margins.only(top: 20, bottom: 12),
        ),
        'h2': Style(
          fontSize: FontSize(20),
          fontWeight: FontWeight.bold,
          margin: Margins.only(top: 18, bottom: 10),
        ),
        'h3': Style(
          fontSize: FontSize(17),
          fontWeight: FontWeight.bold,
          margin: Margins.only(top: 14, bottom: 8),
        ),
        'h4, h5, h6': Style(
          fontWeight: FontWeight.bold,
          margin: Margins.only(top: 12, bottom: 6),
        ),
        'a': Style(
          color: Theme.of(context).colorScheme.primary,
          textDecoration: TextDecoration.underline,
        ),
        'blockquote': Style(
          backgroundColor: Theme.of(context).colorScheme.surfaceContainerHighest.withValues(alpha: 0.35),
          border: Border(
            left: BorderSide(color: Theme.of(context).colorScheme.primary, width: 3),
          ),
          margin: Margins.only(top: 8, bottom: 12),
          padding: HtmlPaddings.only(left: 12, top: 8, bottom: 8),
        ),
        'pre': Style(
          backgroundColor: MyAgentTokens.surfaceRaised,
          color: const Color(0xffE4E4E7),
          padding: HtmlPaddings.all(12),
          margin: Margins.only(top: 8, bottom: 12),
          whiteSpace: WhiteSpace.pre,
        ),
        'code': Style(
          backgroundColor: Theme.of(context).colorScheme.surfaceContainerHighest,
          fontFamily: 'monospace',
          fontSize: FontSize(13),
        ),
        'ul, ol': Style(
          margin: Margins.only(top: 4, bottom: 12),
          padding: HtmlPaddings.only(left: 22),
        ),
        'li': Style(margin: Margins.only(bottom: 5)),
        'table': Style(
          margin: Margins.only(top: 8, bottom: 14),
          border: Border.all(
            color: Theme.of(context).dividerColor,
            width: 1,
          ),
        ),
        'th': Style(
          backgroundColor: Theme.of(context).colorScheme.surfaceContainerHighest,
          fontWeight: FontWeight.bold,
          padding: HtmlPaddings.symmetric(horizontal: 10, vertical: 8),
          border: Border.all(color: Theme.of(context).dividerColor, width: 0.7),
        ),
        'td': Style(
          padding: HtmlPaddings.symmetric(horizontal: 10, vertical: 8),
          border: Border.all(color: Theme.of(context).dividerColor, width: 0.7),
        ),
        'hr': Style(
          margin: Margins.only(top: 12, bottom: 12),
          border: Border(top: BorderSide(color: Theme.of(context).dividerColor)),
        ),
        'img': Style(
          margin: Margins.symmetric(vertical: 8),
          alignment: Alignment.center,
        ),
        'figure': Style(
          backgroundColor: Theme.of(context).colorScheme.surfaceContainerHighest.withValues(alpha: 0.28),
          border: Border.all(color: Theme.of(context).dividerColor),
          padding: HtmlPaddings.all(12),
          margin: Margins.only(top: 8, bottom: 12),
        ),
        'figcaption': Style(
          color: Theme.of(context).colorScheme.onSurfaceVariant,
          fontSize: FontSize(12),
          margin: Margins.only(top: 6),
        ),
      },
      extensions: [
        TagExtension(
          tagsToExtend: {'table'},
          builder: (extensionContext) {
            final table = extensionContext.element;
            if (table == null) return const SizedBox.shrink();
            final rows = table.querySelectorAll('tr').map((row) {
              return row.children
                  .where((cell) => cell.localName == 'th' || cell.localName == 'td')
                  .map((cell) => cell.text.trim())
                  .toList(growable: false);
            }).where((row) => row.isNotEmpty).toList(growable: false);
            if (rows.isEmpty) return const SizedBox.shrink();
            final columnCount = rows.fold<int>(
              0,
              (max, row) => row.length > max ? row.length : max,
            );
            if (columnCount == 0) return const SizedBox.shrink();
            final normalizedRows = rows
                .map((row) => List<String>.generate(
                      columnCount,
                      (index) => index < row.length ? row[index] : '',
                    ))
                .toList(growable: false);
            final header = normalizedRows.first;
            final body = normalizedRows.skip(1).toList(growable: false);
            final buildContext = extensionContext.buildContext;
            if (buildContext == null) return const SizedBox.shrink();
            final colors = Theme.of(buildContext).colorScheme;
            return Container(
              margin: const EdgeInsets.only(top: 8, bottom: 14),
              decoration: BoxDecoration(
                border: Border.all(color: colors.outlineVariant),
                borderRadius: BorderRadius.circular(8),
              ),
              child: SingleChildScrollView(
                scrollDirection: Axis.horizontal,
                child: DataTable(
                  headingRowColor:
                      WidgetStatePropertyAll(colors.surfaceContainerHighest),
                  dataRowMinHeight: 42,
                  dataRowMaxHeight: 88,
                  columnSpacing: 24,
                  horizontalMargin: 14,
                  columns: header
                      .map((value) => DataColumn(
                            label: Text(
                              value,
                              style: const TextStyle(fontWeight: FontWeight.w700),
                            ),
                          ))
                      .toList(growable: false),
                  rows: body
                      .map((row) => DataRow(
                            cells: row
                                .map((value) => DataCell(
                                      ConstrainedBox(
                                        constraints:
                                            const BoxConstraints(maxWidth: 320),
                                        child: SelectableText(value),
                                      ),
                                    ))
                                .toList(growable: false),
                          ))
                      .toList(growable: false),
                ),
              ),
            );
          },
        ),
        TagExtension(
          tagsToExtend: {'img'},
          builder: (extensionContext) {
            final element = extensionContext.element;
            final source = element?.attributes['src'];
            final alt = element?.attributes['alt']?.trim();
            final width = double.tryParse(element?.attributes['width'] ?? '');
            final height = double.tryParse(element?.attributes['height'] ?? '');
            if (source == null || !_isHttpUrl(source)) {
              return _ImageFallback(
                label: alt?.isNotEmpty == true ? alt! : 'تصویر در دسترس نیست',
              );
            }
            return ConstrainedBox(
              constraints: const BoxConstraints(maxWidth: 760, maxHeight: 440),
              child: Image.network(
                source,
                width: width,
                height: height,
                fit: BoxFit.contain,
                alignment: Alignment.center,
                loadingBuilder: (context, child, progress) {
                  if (progress == null) return child;
                  final expected = progress.expectedTotalBytes;
                  final value = expected == null || expected == 0
                      ? null
                      : progress.cumulativeBytesLoaded / expected;
                  return _ImageFallback(
                    label: alt?.isNotEmpty == true ? alt! : 'در حال بارگذاری تصویر…',
                    progress: value,
                  );
                },
                errorBuilder: (context, error, stackTrace) => _ImageFallback(
                  label: alt?.isNotEmpty == true ? alt! : 'بارگذاری تصویر ناموفق بود',
                  failed: true,
                ),
              ),
            );
          },
        ),
      ],
      onLinkTap: (url, attributes, element) async {
        if (url == null) return;
        final uri = Uri.tryParse(url);
        if (uri == null ||
            !{'http', 'https', 'mailto'}.contains(uri.scheme.toLowerCase())) {
          return;
        }
        await launchUrl(uri, mode: LaunchMode.externalApplication);
      },
    );
  }

  /// Converts only URL-backed AsyncImage primitives in provider-owned
  /// responses. Other provider markup remains untouched and is still handled
  /// by the existing sanitizer; query-only components never trigger a lookup.
  static String _normalizeProviderImageComponents(String input) {
    return input.replaceAllMapped(_asyncImageTag, (match) {
      final attributes = _parseAttributes(match.group(1) ?? '');
      final source = attributes['src'];
      if (source == null || !_isHttpUrl(source)) return '';

      final imageAttributes = <String, String>{
        'src': source,
        if ((attributes['alt'] ?? '').isNotEmpty) 'alt': attributes['alt']!,
        if (RegExp(r'^\\d{1,4}
    var value = _normalizeRawDil(input);
    value = value.replaceAllMapped(_iconComponent, (match) {
      final attributes = _parseAttributes(match.group(1) ?? '');
      final name = attributes['name'];
      // Icon identifiers are implementation metadata, not user-facing prose.
      return name == null || name.trim().isEmpty ? '' : ' ';
    });

    // DIL layout tags (for example <box flex="1" gap={1}>) are not HTML.
    // Strip only known presentation wrappers; retain and Markdown-parse children.
    value = value.replaceAll(_layoutComponent, '\\n\\n');

    value = value.replaceAllMapped(_entityTag, (match) {
      final attributes = _parseAttributes(match.group(1) ?? '');
      // File entities have no guaranteed download endpoint. Render a metadata
      // card and only expose a link when the provider supplied a safe URL.
      if ((attributes['category'] ?? '').toLowerCase() == 'file') {
        final name = (attributes['value'] ?? 'فایل پیوست').trim();
        final metadata = (attributes['disambig'] ?? '').trim();
        final href = attributes['url'] ?? attributes['href'];
        final title = '<strong>${_escapeText(name)}</strong>';
        final details = metadata.isEmpty ? '' : '<figcaption>${_escapeText(metadata)}</figcaption>';
        final label = href != null && _isSafeLink(href)
            ? '<a href="${_escapeAttribute(href)}">$title</a>'
            : title;
        return '<figure>$label$details</figure>';
      }
      // Other Entity components are presentation metadata; preserve their
      // visible label without exposing the component syntax.
      return attributes['value'] ?? '';
    });

    // The current provider transcript may contain internal citation refs but
    // not the URLs or citation records needed to resolve them safely.
    value = value.replaceAll(_citeTag, '');

    value = value.replaceAllMapped(_asyncImageTag, (match) {
      final attributes = _parseAttributes(match.group(1) ?? '');
      final src = attributes['src'];
      if (src != null && _isHttpUrl(src)) {
        final alt = attributes['alt'] ?? 'تصویر';
        return '<img src="${_escapeAttribute(src)}" alt="${_escapeAttribute(alt)}">';
      }

      // A query is not an image URL. Do not invent one or show the internal
      // component tag; keep a concise, readable description as a fallback.
      final querySource = match.group(1) ?? '';
      final array = RegExp(r'query\s*=\s*\{?\s*\[(.*?)\]', dotAll: true).firstMatch(querySource);
      final terms = array == null
          ? <String>[(attributes['query'] ?? '').trim()].where((item) => item.isNotEmpty).toList()
          : RegExp(r'''["\x27]([^"\x27]+)["\x27]''').allMatches(array.group(1)!).map((item) => item.group(1)!.trim()).toList();
      if (terms.isEmpty) return '';
      final images = terms.where(imageUrls.containsKey).map((term) {
        final url = imageUrls[term]!;
        return '<img src="${_escapeAttribute(url)}" alt="${_escapeAttribute(term)}">';
      }).join('\n');
      final unresolved = terms.where((term) => !imageUrls.containsKey(term)).toList();
      final fallback = unresolved.isEmpty ? '' : '\n\n*تصاویر مرتبط: ${unresolved.join('، ')}*\n\n';
      return images.isEmpty ? fallback : '$images$fallback';
    });

    // Normalize transport-escaped line breaks before filtering orphaned metadata.
    value = value.replaceAll(r'\n', '\n');
    value = value.replaceAll(
      RegExp(
        r'^\s*\d{1,2}:\d{1,2}\s*,\s*\d{1,4}px\s*$',
        multiLine: true,
      ),
      '',
    );
    return value;
  }

  static String _normalizeRawDil(String input) {
    var value = input;
    final match = RegExp(r'const\s+ingredients\s*=\s*\[(.*?)\]', dotAll: true).firstMatch(value);
    final items = <String>[];
    if (match != null) {
      final pattern = RegExp(r'\{\s*amount\s*:\s*["\x27]([^"\x27]*)["\x27]\s*,\s*name\s*:\s*["\x27]([^"\x27]*)["\x27]\s*\}');
      for (final item in pattern.allMatches(match.group(1)!)) {
        final amount = item.group(1)!.trim();
        final name = item.group(2)!.trim();
        if (name.isNotEmpty) items.add('- $amount $name'.trim());
      }
    }
    if (items.isNotEmpty && value.contains('{/each}')) {
      value = value.replaceFirst(RegExp(r'\{@body\s+const\s+ingredients\s*=.*?\{/each\}', dotAll: true),
          '**مواد لازم**\n\n${items.join('\n')}\n\n');
    }
    value = value.replaceAll(RegExp(r'\{@body\b.*?\}', dotAll: true), '');
    value = value.replaceAll(RegExp(r'\{#each\b.*?\{/each\}', dotAll: true), '');
    value = value.replaceAll(RegExp(r'\{\s*(?:checked|ingredients|item\.[a-zA-Z_]+|checked\.length)[^}]*\}'), '');
    value = value.replaceAll(RegExp(r'\b(?:DIL\.useState|setChecked|checked\.includes)\b[^\n]*'), '');
    return value;
  }


  static Map<String, String> _parseAttributes(String source) {
    final result = <String, String>{};
    for (final match in _attribute.allMatches(source)) {
      final name = match.group(1)!.toLowerCase();
      final value = match.group(2) ?? match.group(3) ?? match.group(4) ?? '';
      result[name] = value;
    }
    return result;
  }

  static String _sanitizeHtml(String source) {
    final fragment = html_parser.parseFragment(source);
    return fragment.nodes.map(_sanitizeNode).join();
  }

  static String _sanitizeNode(dom.Node node) {
    if (node is dom.Text) return _escapeText(node.data);
    if (node is! dom.Element) {
      return node.nodes.map(_sanitizeNode).join();
    }

    final tag = (node.localName ?? '').toLowerCase();
    if (_discardTags.contains(tag)) return '';

    final children = node.nodes.map(_sanitizeNode).join();
    if (!_allowedTags.contains(tag)) return children;

    final attributes = <String, String>{};
    for (final entry in node.attributes.entries) {
      final name = entry.key.toString().toLowerCase();
      final value = entry.value.trim();
      if (name == 'href' && tag == 'a' && _isSafeLink(value)) {
        attributes[name] = value;
      } else if (name == 'src' && tag == 'img' && _isHttpUrl(value)) {
        attributes[name] = value;
      } else if (name == 'alt' && tag == 'img') {
        attributes[name] = value;
      } else if (name == 'title' && {'a', 'img', 'span', 'div'}.contains(tag)) {
        attributes[name] = value;
      } else if (name == 'style' && _allowedTags.contains(tag)) {
        final safeStyle = _sanitizeInlineStyle(value);
        if (safeStyle.isNotEmpty) attributes[name] = safeStyle;
      } else if ((name == 'width' || name == 'height') &&
          tag == 'img' &&
          RegExp(r'^\d{1,4}$').hasMatch(value)) {
        final dimension = int.parse(value);
        if (dimension > 0 && dimension <= 2000) attributes[name] = value;
      }
      // Event handlers, class/id, and unknown attributes are intentionally
      // dropped. Inline styles are restricted to a tiny value-checked subset.
    }

    final serializedAttributes = attributes.entries
        .map((entry) =>
            ' ${entry.key}="${_escapeAttribute(entry.value)}"')
        .join();
    if (_voidTags.contains(tag)) {
      return '<$tag$serializedAttributes>';
    }
    return '<$tag$serializedAttributes>$children</$tag>';
  }

  static String _sanitizeInlineStyle(String source) {
    const colorNames = {
      'black', 'white', 'red', 'green', 'blue', 'gray', 'grey', 'yellow',
      'orange', 'purple', 'transparent', 'currentcolor',
    };
    final safe = <String, String>{};
    for (final declaration in source.split(';')) {
      final separator = declaration.indexOf(':');
      if (separator <= 0) continue;
      final property = declaration.substring(0, separator).trim().toLowerCase();
      final value = declaration.substring(separator + 1).trim().toLowerCase();
      if (value.isEmpty ||
          value.contains('url(') ||
          value.contains('expression') ||
          value.contains('javascript:')) {
        continue;
      }
      if (property == 'color' || property == 'background-color') {
        if (RegExp(r'^#[0-9a-f]{3,8}$').hasMatch(value) ||
            colorNames.contains(value)) {
          safe[property] = value;
        }
      } else if (property == 'font-weight' &&
          RegExp(r'^(normal|bold|[1-9]00)$').hasMatch(value)) {
        safe[property] = value;
      } else if (property == 'font-style' &&
          {'normal', 'italic', 'oblique'}.contains(value)) {
        safe[property] = value;
      } else if (property == 'text-decoration' &&
          {'none', 'underline', 'line-through', 'overline'}.contains(value)) {
        safe[property] = value;
      } else if (property == 'text-align' &&
          {'left', 'right', 'center', 'justify', 'start', 'end'}.contains(value)) {
        safe[property] = value;
      } else if (property == 'font-size' &&
          RegExp(r'^\d{1,2}(\.\d{1,2})?(px|em|rem|%)$').hasMatch(value)) {
        safe[property] = value;
      } else if (property == 'line-height' &&
          RegExp(r'^[0-3](\.\d{1,2})?$').hasMatch(value)) {
        safe[property] = value;
      } else if (property == 'white-space' &&
          {'normal', 'pre', 'pre-wrap', 'nowrap'}.contains(value)) {
        safe[property] = value;
      }
    }
    return safe.entries.map((entry) => '${entry.key}: ${entry.value}').join('; ');
  }

  static bool _isHttpUrl(String value) {
    final uri = Uri.tryParse(value);
    if (uri == null ||
        !{'http', 'https'}.contains(uri.scheme.toLowerCase()) ||
        uri.host.isEmpty) {
      return false;
    }

    final host = uri.host.toLowerCase();
    if (host == 'localhost' ||
        host.contains(':') ||
        host.endsWith('.local') ||
        host == '0.0.0.0' ||
        host.startsWith('127.') ||
        host.startsWith('10.') ||
        host.startsWith('192.168.') ||
        host.startsWith('169.254.')) {
      return false;
    }
    final octets = host.split('.');
    if (octets.length == 4 && octets[0] == '172') {
      final second = int.tryParse(octets[1]);
      if (second != null && second >= 16 && second <= 31) return false;
    }
    return true;
  }

  static bool _isSafeLink(String value) {
    final uri = Uri.tryParse(value);
    return uri != null &&
        {'http', 'https', 'mailto'}.contains(uri.scheme.toLowerCase());
  }

  static String _escapeText(String value) =>
      const HtmlEscape(HtmlEscapeMode.element).convert(value);

  static String _escapeAttribute(String value) =>
      const HtmlEscape(HtmlEscapeMode.attribute).convert(value);
}
).hasMatch(attributes['width'] ?? '') &&
            int.parse(attributes['width']!) > 0 &&
            int.parse(attributes['width']!) <= 2000)
          'width': attributes['width']!,
        if (RegExp(r'^\\d{1,4}
    var value = _normalizeRawDil(input);
    value = value.replaceAllMapped(_iconComponent, (match) {
      final attributes = _parseAttributes(match.group(1) ?? '');
      final name = attributes['name'];
      // Icon identifiers are implementation metadata, not user-facing prose.
      return name == null || name.trim().isEmpty ? '' : ' ';
    });

    // DIL layout tags (for example <box flex="1" gap={1}>) are not HTML.
    // Strip only known presentation wrappers; retain and Markdown-parse children.
    value = value.replaceAll(_layoutComponent, '\\n\\n');

    value = value.replaceAllMapped(_entityTag, (match) {
      final attributes = _parseAttributes(match.group(1) ?? '');
      // File entities have no guaranteed download endpoint. Render a metadata
      // card and only expose a link when the provider supplied a safe URL.
      if ((attributes['category'] ?? '').toLowerCase() == 'file') {
        final name = (attributes['value'] ?? 'فایل پیوست').trim();
        final metadata = (attributes['disambig'] ?? '').trim();
        final href = attributes['url'] ?? attributes['href'];
        final title = '<strong>${_escapeText(name)}</strong>';
        final details = metadata.isEmpty ? '' : '<figcaption>${_escapeText(metadata)}</figcaption>';
        final label = href != null && _isSafeLink(href)
            ? '<a href="${_escapeAttribute(href)}">$title</a>'
            : title;
        return '<figure>$label$details</figure>';
      }
      // Other Entity components are presentation metadata; preserve their
      // visible label without exposing the component syntax.
      return attributes['value'] ?? '';
    });

    // The current provider transcript may contain internal citation refs but
    // not the URLs or citation records needed to resolve them safely.
    value = value.replaceAll(_citeTag, '');

    value = value.replaceAllMapped(_asyncImageTag, (match) {
      final attributes = _parseAttributes(match.group(1) ?? '');
      final src = attributes['src'];
      if (src != null && _isHttpUrl(src)) {
        final alt = attributes['alt'] ?? 'تصویر';
        return '<img src="${_escapeAttribute(src)}" alt="${_escapeAttribute(alt)}">';
      }

      // A query is not an image URL. Do not invent one or show the internal
      // component tag; keep a concise, readable description as a fallback.
      final querySource = match.group(1) ?? '';
      final array = RegExp(r'query\s*=\s*\{?\s*\[(.*?)\]', dotAll: true).firstMatch(querySource);
      final terms = array == null
          ? <String>[(attributes['query'] ?? '').trim()].where((item) => item.isNotEmpty).toList()
          : RegExp(r'''["\x27]([^"\x27]+)["\x27]''').allMatches(array.group(1)!).map((item) => item.group(1)!.trim()).toList();
      if (terms.isEmpty) return '';
      final images = terms.where(imageUrls.containsKey).map((term) {
        final url = imageUrls[term]!;
        return '<img src="${_escapeAttribute(url)}" alt="${_escapeAttribute(term)}">';
      }).join('\n');
      final unresolved = terms.where((term) => !imageUrls.containsKey(term)).toList();
      final fallback = unresolved.isEmpty ? '' : '\n\n*تصاویر مرتبط: ${unresolved.join('، ')}*\n\n';
      return images.isEmpty ? fallback : '$images$fallback';
    });

    // Normalize transport-escaped line breaks before filtering orphaned metadata.
    value = value.replaceAll(r'\n', '\n');
    value = value.replaceAll(
      RegExp(
        r'^\s*\d{1,2}:\d{1,2}\s*,\s*\d{1,4}px\s*$',
        multiLine: true,
      ),
      '',
    );
    return value;
  }

  static String _normalizeRawDil(String input) {
    var value = input;
    final match = RegExp(r'const\s+ingredients\s*=\s*\[(.*?)\]', dotAll: true).firstMatch(value);
    final items = <String>[];
    if (match != null) {
      final pattern = RegExp(r'\{\s*amount\s*:\s*["\x27]([^"\x27]*)["\x27]\s*,\s*name\s*:\s*["\x27]([^"\x27]*)["\x27]\s*\}');
      for (final item in pattern.allMatches(match.group(1)!)) {
        final amount = item.group(1)!.trim();
        final name = item.group(2)!.trim();
        if (name.isNotEmpty) items.add('- $amount $name'.trim());
      }
    }
    if (items.isNotEmpty && value.contains('{/each}')) {
      value = value.replaceFirst(RegExp(r'\{@body\s+const\s+ingredients\s*=.*?\{/each\}', dotAll: true),
          '**مواد لازم**\n\n${items.join('\n')}\n\n');
    }
    value = value.replaceAll(RegExp(r'\{@body\b.*?\}', dotAll: true), '');
    value = value.replaceAll(RegExp(r'\{#each\b.*?\{/each\}', dotAll: true), '');
    value = value.replaceAll(RegExp(r'\{\s*(?:checked|ingredients|item\.[a-zA-Z_]+|checked\.length)[^}]*\}'), '');
    value = value.replaceAll(RegExp(r'\b(?:DIL\.useState|setChecked|checked\.includes)\b[^\n]*'), '');
    return value;
  }


  static Map<String, String> _parseAttributes(String source) {
    final result = <String, String>{};
    for (final match in _attribute.allMatches(source)) {
      final name = match.group(1)!.toLowerCase();
      final value = match.group(2) ?? match.group(3) ?? match.group(4) ?? '';
      result[name] = value;
    }
    return result;
  }

  static String _sanitizeHtml(String source) {
    final fragment = html_parser.parseFragment(source);
    return fragment.nodes.map(_sanitizeNode).join();
  }

  static String _sanitizeNode(dom.Node node) {
    if (node is dom.Text) return _escapeText(node.data);
    if (node is! dom.Element) {
      return node.nodes.map(_sanitizeNode).join();
    }

    final tag = (node.localName ?? '').toLowerCase();
    if (_discardTags.contains(tag)) return '';

    final children = node.nodes.map(_sanitizeNode).join();
    if (!_allowedTags.contains(tag)) return children;

    final attributes = <String, String>{};
    for (final entry in node.attributes.entries) {
      final name = entry.key.toString().toLowerCase();
      final value = entry.value.trim();
      if (name == 'href' && tag == 'a' && _isSafeLink(value)) {
        attributes[name] = value;
      } else if (name == 'src' && tag == 'img' && _isHttpUrl(value)) {
        attributes[name] = value;
      } else if (name == 'alt' && tag == 'img') {
        attributes[name] = value;
      } else if (name == 'title' && {'a', 'img', 'span', 'div'}.contains(tag)) {
        attributes[name] = value;
      } else if (name == 'style' && _allowedTags.contains(tag)) {
        final safeStyle = _sanitizeInlineStyle(value);
        if (safeStyle.isNotEmpty) attributes[name] = safeStyle;
      } else if ((name == 'width' || name == 'height') &&
          tag == 'img' &&
          RegExp(r'^\d{1,4}$').hasMatch(value)) {
        final dimension = int.parse(value);
        if (dimension > 0 && dimension <= 2000) attributes[name] = value;
      }
      // Event handlers, class/id, and unknown attributes are intentionally
      // dropped. Inline styles are restricted to a tiny value-checked subset.
    }

    final serializedAttributes = attributes.entries
        .map((entry) =>
            ' ${entry.key}="${_escapeAttribute(entry.value)}"')
        .join();
    if (_voidTags.contains(tag)) {
      return '<$tag$serializedAttributes>';
    }
    return '<$tag$serializedAttributes>$children</$tag>';
  }

  static String _sanitizeInlineStyle(String source) {
    const colorNames = {
      'black', 'white', 'red', 'green', 'blue', 'gray', 'grey', 'yellow',
      'orange', 'purple', 'transparent', 'currentcolor',
    };
    final safe = <String, String>{};
    for (final declaration in source.split(';')) {
      final separator = declaration.indexOf(':');
      if (separator <= 0) continue;
      final property = declaration.substring(0, separator).trim().toLowerCase();
      final value = declaration.substring(separator + 1).trim().toLowerCase();
      if (value.isEmpty ||
          value.contains('url(') ||
          value.contains('expression') ||
          value.contains('javascript:')) {
        continue;
      }
      if (property == 'color' || property == 'background-color') {
        if (RegExp(r'^#[0-9a-f]{3,8}$').hasMatch(value) ||
            colorNames.contains(value)) {
          safe[property] = value;
        }
      } else if (property == 'font-weight' &&
          RegExp(r'^(normal|bold|[1-9]00)$').hasMatch(value)) {
        safe[property] = value;
      } else if (property == 'font-style' &&
          {'normal', 'italic', 'oblique'}.contains(value)) {
        safe[property] = value;
      } else if (property == 'text-decoration' &&
          {'none', 'underline', 'line-through', 'overline'}.contains(value)) {
        safe[property] = value;
      } else if (property == 'text-align' &&
          {'left', 'right', 'center', 'justify', 'start', 'end'}.contains(value)) {
        safe[property] = value;
      } else if (property == 'font-size' &&
          RegExp(r'^\d{1,2}(\.\d{1,2})?(px|em|rem|%)$').hasMatch(value)) {
        safe[property] = value;
      } else if (property == 'line-height' &&
          RegExp(r'^[0-3](\.\d{1,2})?$').hasMatch(value)) {
        safe[property] = value;
      } else if (property == 'white-space' &&
          {'normal', 'pre', 'pre-wrap', 'nowrap'}.contains(value)) {
        safe[property] = value;
      }
    }
    return safe.entries.map((entry) => '${entry.key}: ${entry.value}').join('; ');
  }

  static bool _isHttpUrl(String value) {
    final uri = Uri.tryParse(value);
    if (uri == null ||
        !{'http', 'https'}.contains(uri.scheme.toLowerCase()) ||
        uri.host.isEmpty) {
      return false;
    }

    final host = uri.host.toLowerCase();
    if (host == 'localhost' ||
        host.contains(':') ||
        host.endsWith('.local') ||
        host == '0.0.0.0' ||
        host.startsWith('127.') ||
        host.startsWith('10.') ||
        host.startsWith('192.168.') ||
        host.startsWith('169.254.')) {
      return false;
    }
    final octets = host.split('.');
    if (octets.length == 4 && octets[0] == '172') {
      final second = int.tryParse(octets[1]);
      if (second != null && second >= 16 && second <= 31) return false;
    }
    return true;
  }

  static bool _isSafeLink(String value) {
    final uri = Uri.tryParse(value);
    return uri != null &&
        {'http', 'https', 'mailto'}.contains(uri.scheme.toLowerCase());
  }

  static String _escapeText(String value) =>
      const HtmlEscape(HtmlEscapeMode.element).convert(value);

  static String _escapeAttribute(String value) =>
      const HtmlEscape(HtmlEscapeMode.attribute).convert(value);
}
).hasMatch(attributes['height'] ?? '') &&
            int.parse(attributes['height']!) > 0 &&
            int.parse(attributes['height']!) <= 2000)
          'height': attributes['height']!,
      };
      final serialized = imageAttributes.entries
          .map((entry) =>
              ' ${entry.key}="${_escapeAttribute(entry.value)}"')
          .join();
      return '<img$serialized>';
    });
  }

  static String _normalizeProviderComponents(String input, Map<String, String> imageUrls) {
    var value = _normalizeRawDil(input);
    value = value.replaceAllMapped(_iconComponent, (match) {
      final attributes = _parseAttributes(match.group(1) ?? '');
      final name = attributes['name'];
      // Icon identifiers are implementation metadata, not user-facing prose.
      return name == null || name.trim().isEmpty ? '' : ' ';
    });

    // DIL layout tags (for example <box flex="1" gap={1}>) are not HTML.
    // Strip only known presentation wrappers; retain and Markdown-parse children.
    value = value.replaceAll(_layoutComponent, '\\n\\n');

    value = value.replaceAllMapped(_entityTag, (match) {
      final attributes = _parseAttributes(match.group(1) ?? '');
      // File entities have no guaranteed download endpoint. Render a metadata
      // card and only expose a link when the provider supplied a safe URL.
      if ((attributes['category'] ?? '').toLowerCase() == 'file') {
        final name = (attributes['value'] ?? 'فایل پیوست').trim();
        final metadata = (attributes['disambig'] ?? '').trim();
        final href = attributes['url'] ?? attributes['href'];
        final title = '<strong>${_escapeText(name)}</strong>';
        final details = metadata.isEmpty ? '' : '<figcaption>${_escapeText(metadata)}</figcaption>';
        final label = href != null && _isSafeLink(href)
            ? '<a href="${_escapeAttribute(href)}">$title</a>'
            : title;
        return '<figure>$label$details</figure>';
      }
      // Other Entity components are presentation metadata; preserve their
      // visible label without exposing the component syntax.
      return attributes['value'] ?? '';
    });

    // The current provider transcript may contain internal citation refs but
    // not the URLs or citation records needed to resolve them safely.
    value = value.replaceAll(_citeTag, '');

    value = value.replaceAllMapped(_asyncImageTag, (match) {
      final attributes = _parseAttributes(match.group(1) ?? '');
      final src = attributes['src'];
      if (src != null && _isHttpUrl(src)) {
        final alt = attributes['alt'] ?? 'تصویر';
        return '<img src="${_escapeAttribute(src)}" alt="${_escapeAttribute(alt)}">';
      }

      // A query is not an image URL. Do not invent one or show the internal
      // component tag; keep a concise, readable description as a fallback.
      final querySource = match.group(1) ?? '';
      final array = RegExp(r'query\s*=\s*\{?\s*\[(.*?)\]', dotAll: true).firstMatch(querySource);
      final terms = array == null
          ? <String>[(attributes['query'] ?? '').trim()].where((item) => item.isNotEmpty).toList()
          : RegExp(r'''["\x27]([^"\x27]+)["\x27]''').allMatches(array.group(1)!).map((item) => item.group(1)!.trim()).toList();
      if (terms.isEmpty) return '';
      final images = terms.where(imageUrls.containsKey).map((term) {
        final url = imageUrls[term]!;
        return '<img src="${_escapeAttribute(url)}" alt="${_escapeAttribute(term)}">';
      }).join('\n');
      final unresolved = terms.where((term) => !imageUrls.containsKey(term)).toList();
      final fallback = unresolved.isEmpty ? '' : '\n\n*تصاویر مرتبط: ${unresolved.join('، ')}*\n\n';
      return images.isEmpty ? fallback : '$images$fallback';
    });

    // Normalize transport-escaped line breaks before filtering orphaned metadata.
    value = value.replaceAll(r'\n', '\n');
    value = value.replaceAll(
      RegExp(
        r'^\s*\d{1,2}:\d{1,2}\s*,\s*\d{1,4}px\s*$',
        multiLine: true,
      ),
      '',
    );
    return value;
  }

  static String _normalizeRawDil(String input) {
    var value = input;
    final match = RegExp(r'const\s+ingredients\s*=\s*\[(.*?)\]', dotAll: true).firstMatch(value);
    final items = <String>[];
    if (match != null) {
      final pattern = RegExp(r'\{\s*amount\s*:\s*["\x27]([^"\x27]*)["\x27]\s*,\s*name\s*:\s*["\x27]([^"\x27]*)["\x27]\s*\}');
      for (final item in pattern.allMatches(match.group(1)!)) {
        final amount = item.group(1)!.trim();
        final name = item.group(2)!.trim();
        if (name.isNotEmpty) items.add('- $amount $name'.trim());
      }
    }
    if (items.isNotEmpty && value.contains('{/each}')) {
      value = value.replaceFirst(RegExp(r'\{@body\s+const\s+ingredients\s*=.*?\{/each\}', dotAll: true),
          '**مواد لازم**\n\n${items.join('\n')}\n\n');
    }
    value = value.replaceAll(RegExp(r'\{@body\b.*?\}', dotAll: true), '');
    value = value.replaceAll(RegExp(r'\{#each\b.*?\{/each\}', dotAll: true), '');
    value = value.replaceAll(RegExp(r'\{\s*(?:checked|ingredients|item\.[a-zA-Z_]+|checked\.length)[^}]*\}'), '');
    value = value.replaceAll(RegExp(r'\b(?:DIL\.useState|setChecked|checked\.includes)\b[^\n]*'), '');
    return value;
  }


  static Map<String, String> _parseAttributes(String source) {
    final result = <String, String>{};
    for (final match in _attribute.allMatches(source)) {
      final name = match.group(1)!.toLowerCase();
      final value = match.group(2) ?? match.group(3) ?? match.group(4) ?? '';
      result[name] = value;
    }
    return result;
  }

  static String _sanitizeHtml(String source) {
    final fragment = html_parser.parseFragment(source);
    return fragment.nodes.map(_sanitizeNode).join();
  }

  static String _sanitizeNode(dom.Node node) {
    if (node is dom.Text) return _escapeText(node.data);
    if (node is! dom.Element) {
      return node.nodes.map(_sanitizeNode).join();
    }

    final tag = (node.localName ?? '').toLowerCase();
    if (_discardTags.contains(tag)) return '';

    final children = node.nodes.map(_sanitizeNode).join();
    if (!_allowedTags.contains(tag)) return children;

    final attributes = <String, String>{};
    for (final entry in node.attributes.entries) {
      final name = entry.key.toString().toLowerCase();
      final value = entry.value.trim();
      if (name == 'href' && tag == 'a' && _isSafeLink(value)) {
        attributes[name] = value;
      } else if (name == 'src' && tag == 'img' && _isHttpUrl(value)) {
        attributes[name] = value;
      } else if (name == 'alt' && tag == 'img') {
        attributes[name] = value;
      } else if (name == 'title' && {'a', 'img', 'span', 'div'}.contains(tag)) {
        attributes[name] = value;
      } else if (name == 'style' && _allowedTags.contains(tag)) {
        final safeStyle = _sanitizeInlineStyle(value);
        if (safeStyle.isNotEmpty) attributes[name] = safeStyle;
      } else if ((name == 'width' || name == 'height') &&
          tag == 'img' &&
          RegExp(r'^\d{1,4}$').hasMatch(value)) {
        final dimension = int.parse(value);
        if (dimension > 0 && dimension <= 2000) attributes[name] = value;
      }
      // Event handlers, class/id, and unknown attributes are intentionally
      // dropped. Inline styles are restricted to a tiny value-checked subset.
    }

    final serializedAttributes = attributes.entries
        .map((entry) =>
            ' ${entry.key}="${_escapeAttribute(entry.value)}"')
        .join();
    if (_voidTags.contains(tag)) {
      return '<$tag$serializedAttributes>';
    }
    return '<$tag$serializedAttributes>$children</$tag>';
  }

  static String _sanitizeInlineStyle(String source) {
    const colorNames = {
      'black', 'white', 'red', 'green', 'blue', 'gray', 'grey', 'yellow',
      'orange', 'purple', 'transparent', 'currentcolor',
    };
    final safe = <String, String>{};
    for (final declaration in source.split(';')) {
      final separator = declaration.indexOf(':');
      if (separator <= 0) continue;
      final property = declaration.substring(0, separator).trim().toLowerCase();
      final value = declaration.substring(separator + 1).trim().toLowerCase();
      if (value.isEmpty ||
          value.contains('url(') ||
          value.contains('expression') ||
          value.contains('javascript:')) {
        continue;
      }
      if (property == 'color' || property == 'background-color') {
        if (RegExp(r'^#[0-9a-f]{3,8}$').hasMatch(value) ||
            colorNames.contains(value)) {
          safe[property] = value;
        }
      } else if (property == 'font-weight' &&
          RegExp(r'^(normal|bold|[1-9]00)$').hasMatch(value)) {
        safe[property] = value;
      } else if (property == 'font-style' &&
          {'normal', 'italic', 'oblique'}.contains(value)) {
        safe[property] = value;
      } else if (property == 'text-decoration' &&
          {'none', 'underline', 'line-through', 'overline'}.contains(value)) {
        safe[property] = value;
      } else if (property == 'text-align' &&
          {'left', 'right', 'center', 'justify', 'start', 'end'}.contains(value)) {
        safe[property] = value;
      } else if (property == 'font-size' &&
          RegExp(r'^\d{1,2}(\.\d{1,2})?(px|em|rem|%)$').hasMatch(value)) {
        safe[property] = value;
      } else if (property == 'line-height' &&
          RegExp(r'^[0-3](\.\d{1,2})?$').hasMatch(value)) {
        safe[property] = value;
      } else if (property == 'white-space' &&
          {'normal', 'pre', 'pre-wrap', 'nowrap'}.contains(value)) {
        safe[property] = value;
      }
    }
    return safe.entries.map((entry) => '${entry.key}: ${entry.value}').join('; ');
  }

  static bool _isHttpUrl(String value) {
    final uri = Uri.tryParse(value);
    if (uri == null ||
        !{'http', 'https'}.contains(uri.scheme.toLowerCase()) ||
        uri.host.isEmpty) {
      return false;
    }

    final host = uri.host.toLowerCase();
    if (host == 'localhost' ||
        host.contains(':') ||
        host.endsWith('.local') ||
        host == '0.0.0.0' ||
        host.startsWith('127.') ||
        host.startsWith('10.') ||
        host.startsWith('192.168.') ||
        host.startsWith('169.254.')) {
      return false;
    }
    final octets = host.split('.');
    if (octets.length == 4 && octets[0] == '172') {
      final second = int.tryParse(octets[1]);
      if (second != null && second >= 16 && second <= 31) return false;
    }
    return true;
  }

  static bool _isSafeLink(String value) {
    final uri = Uri.tryParse(value);
    return uri != null &&
        {'http', 'https', 'mailto'}.contains(uri.scheme.toLowerCase());
  }

  static String _escapeText(String value) =>
      const HtmlEscape(HtmlEscapeMode.element).convert(value);

  static String _escapeAttribute(String value) =>
      const HtmlEscape(HtmlEscapeMode.attribute).convert(value);
}
