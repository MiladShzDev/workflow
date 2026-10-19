import 'dart:convert';

import 'package:flutter/material.dart';
import 'package:flutter_html/flutter_html.dart';
import 'package:html/dom.dart' as dom;
import 'package:html/parser.dart' as html_parser;
import 'package:markdown/markdown.dart' as markdown;
import 'package:url_launcher/url_launcher.dart';

/// Renders provider output as user-facing content instead of exposing markup.
///
/// Provider text is untrusted. This widget converts Markdown to HTML, then
/// rebuilds a small allowlist of HTML elements and attributes before rendering.
/// It never executes scripts and deliberately drops CSS/style attributes.
class RichResponseRenderer extends StatelessWidget {
  const RichResponseRenderer({
    super.key,
    required this.content,
    this.textColor = const Color(0xffD4D4D8),
  });

  final String content;
  final Color textColor;

  static final RegExp _entityTag = RegExp(r'<Entity\b([^>]*)/\s*>', caseSensitive: false);
  static final RegExp _citeTag = RegExp(r'<Cite\b[^>]*/\s*>', caseSensitive: false);
  static final RegExp _asyncImageTag = RegExp(
    r'<AsyncImage(?:Group)?\b([^>]*)/\s*>',
    caseSensitive: false,
  );
  static final RegExp _attribute = RegExp(r'''([\w-]+)\s*=\s*(?:"([^"]*)"|'([^']*)'|([^\s]+))''');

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
    return RegExp(
      r'(^\s{0,3}#{1,6}\s|\*\*|__|~~|^\s*[-*+]\s+|^\s*\d+\.\s+|'
      r'\[[^\]]+\]\([^)]+\)|!\[[^\]]*\]\([^)]+\)|</?[a-z][^>]*>)',
      caseSensitive: false,
      multiLine: true,
    ).hasMatch(value);
  }

  @override
  Widget build(BuildContext context) {
    if (!containsRichMarkup(content)) {
      return SelectableText(
        content,
        style: TextStyle(color: textColor, height: 1.4),
      );
    }

    final normalized = _normalizeProviderComponents(content);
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
        'p': Style(margin: Margins.only(bottom: 10)),
        'h1': Style(fontSize: FontSize(22), fontWeight: FontWeight.bold),
        'h2': Style(fontSize: FontSize(19), fontWeight: FontWeight.bold),
        'h3': Style(fontSize: FontSize(16), fontWeight: FontWeight.bold),
        'a': Style(color: Theme.of(context).colorScheme.primary),
        'blockquote': Style(
          border: Border(
            left: BorderSide(color: Theme.of(context).colorScheme.primary, width: 3),
          ),
          padding: HtmlPaddings.only(left: 12),
        ),
        'pre': Style(
          backgroundColor: const Color(0xff202024),
          padding: HtmlPaddings.all(10),
        ),
      },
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

  static String _normalizeProviderComponents(String input) {
    var value = input.replaceAllMapped(_entityTag, (match) {
      final attributes = _parseAttributes(match.group(1) ?? '');
      // Entity components are presentation metadata; preserve their visible
      // label without exposing the component syntax.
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
      final terms = RegExp(r'''["']([^"']+)["']''')
          .allMatches(querySource)
          .map((match) => match.group(1)!)
          .toList();
      final query = attributes['query'];
      if (terms.isEmpty && (query == null || query.trim().isEmpty)) return '';
      final label = terms.isNotEmpty ? terms.join('، ') : query!;
      return '\n\n*تصاویر مرتبط: ${label}*\n\n';
    });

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
      final name = entry.key.toLowerCase();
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
      if (value.isEmpty || value.contains('url(') || value.contains('expression')) {
        continue;
      }
      if (property == 'color' || property == 'background-color') {
        if (RegExp(r'^#[0-9a-f]{3,8}
    final uri = Uri.tryParse(value);
    return uri != null &&
        {'http', 'https'}.contains(uri.scheme.toLowerCase()) &&
        uri.host.isNotEmpty;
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
).hasMatch(value) ||
            colorNames.contains(value)) {
          safe[property] = value;
        }
      } else if (property == 'font-weight' &&
          RegExp(r'^(normal|bold|[1-9]00)
    final uri = Uri.tryParse(value);
    return uri != null &&
        {'http', 'https'}.contains(uri.scheme.toLowerCase()) &&
        uri.host.isNotEmpty;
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
).hasMatch(value)) {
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
          RegExp(r'^\d{1,2}(\.\d{1,2})?(px|em|rem|%)
    final uri = Uri.tryParse(value);
    return uri != null &&
        {'http', 'https'}.contains(uri.scheme.toLowerCase()) &&
        uri.host.isNotEmpty;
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
).hasMatch(value)) {
        safe[property] = value;
      } else if (property == 'line-height' &&
          RegExp(r'^[0-3](\.\d{1,2})?
    final uri = Uri.tryParse(value);
    return uri != null &&
        {'http', 'https'}.contains(uri.scheme.toLowerCase()) &&
        uri.host.isNotEmpty;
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
).hasMatch(value)) {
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
    return uri != null &&
        {'http', 'https'}.contains(uri.scheme.toLowerCase()) &&
        uri.host.isNotEmpty;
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
