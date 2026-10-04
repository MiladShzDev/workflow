import 'dart:io';

class ExternalBrowserService {
  static bool isSupportedUrl(String url) {
    final uri = Uri.tryParse(url);
    return uri != null &&
        (uri.scheme == 'https' || uri.scheme == 'http') &&
        uri.host.isNotEmpty;
  }

  static Future<bool> open(String url) async {
    if (!isSupportedUrl(url)) return false;

    final uri = Uri.parse(url);

    try {
      final result = await _run(
        Platform.isMacOS
            ? ('open', <String>[url])
            : Platform.isWindows
                ? ('cmd', <String>['/c', 'start', '', url])
                : ('xdg-open', <String>[url]),
      );
      return result.exitCode == 0;
    } catch (_) {
      return false;
    }
  }

  static Future<ProcessResult> _run(
    (String, List<String>) command,
  ) {
    return Process.run(command.$1, command.$2);
  }
}
