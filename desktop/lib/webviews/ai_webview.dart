import 'package:flutter/material.dart';
import 'package:webview_flutter/webview_flutter.dart';

class AIWebViewDiagnostics {
  static bool enabledFor(String provider) {
    return provider.trim().toLowerCase() == 'copilot';
  }

  static String sanitizeUrl(String url) {
    final uri = Uri.tryParse(url);
    if (uri == null || uri.host.isEmpty) {
      return '<invalid-url>';
    }

    final path = uri.path.isEmpty ? '/' : uri.path;
    return '${uri.scheme}://${uri.host}$path';
  }

  static void logNavigation({
    required String provider,
    required String event,
    required String url,
  }) {
    if (!enabledFor(provider)) return;

    debugPrint(
      'AIWebView auth-diagnostic '
      'provider=$provider event=$event '
      'url=${sanitizeUrl(url)}',
    );
  }
}

class AIWebView extends StatefulWidget {
  final String provider;
  final String url;
  final bool hidden;
  final void Function(WebViewController controller)? onControllerReady;
  final void Function(WebViewController controller)?
      onWebContentProcessTerminated;

  const AIWebView({
    super.key,
    required this.provider,
    required this.url,
    this.hidden = false,
    this.onControllerReady,
    this.onWebContentProcessTerminated,
  });

  @override
  State<AIWebView> createState() => _AIWebViewState();
}

class _AIWebViewState extends State<AIWebView> {
  late final WebViewController controller;
  final WebViewCookieManager cookieManager = WebViewCookieManager();
  bool _controllerReadyNotified = false;

  @override
  void initState() {
    super.initState();

    debugPrint(
      'AIWebView initState: '
      '${AIWebViewDiagnostics.sanitizeUrl(widget.url)}',
    );

    _logCopilotCookieState('before-oauth');

    controller = WebViewController()
      ..setJavaScriptMode(
        JavaScriptMode.unrestricted,
      )
      ..setNavigationDelegate(
        NavigationDelegate(
          onNavigationRequest: (request) {
            AIWebViewDiagnostics.logNavigation(
              provider: widget.provider,
              event: 'navigation-request',
              url: request.url,
            );
            return NavigationDecision.navigate;
          },
          onPageStarted: (url) {
            AIWebViewDiagnostics.logNavigation(
              provider: widget.provider,
              event: 'page-started',
              url: url,
            );
            debugPrint(
              'AIWebView page started: '
              '${AIWebViewDiagnostics.sanitizeUrl(url)}',
            );
          },
          onPageFinished: (url) async {
            AIWebViewDiagnostics.logNavigation(
              provider: widget.provider,
              event: 'page-finished',
              url: url,
            );
            debugPrint(
              'AIWebView page finished: '
              '${AIWebViewDiagnostics.sanitizeUrl(url)}',
            );

            if (!_controllerReadyNotified) {
              _controllerReadyNotified = true;
              widget.onControllerReady?.call(controller);
            }
            _logCopilotCookieStateForUrl(url, 'page-finished');
          },
          onUrlChange: (change) {
            final url = change.url;
            if (url == null) return;

            AIWebViewDiagnostics.logNavigation(
              provider: widget.provider,
              event: 'url-change',
              url: url,
            );
          },
          onHttpError: (error) {
            final url = error.request?.uri.toString();
            final status = error.response?.statusCode ?? 'unknown';

            if (url != null) {
              AIWebViewDiagnostics.logNavigation(
                provider: widget.provider,
                event: 'http-error-$status',
                url: url,
              );
            }

            debugPrint(
              'AIWebView HTTP error: '
              'status=$status '
              'url=${url == null ? '<unavailable>' : AIWebViewDiagnostics.sanitizeUrl(url)}',
            );

            if (url != null) {
              _logCopilotCookieStateForUrl(url, 'http-error');
            }
          },
          onWebResourceError: (error) {
            final url = error.url;
            if (url != null) {
              AIWebViewDiagnostics.logNavigation(
                provider: widget.provider,
                event: 'resource-error',
                url: url,
              );
            }

            debugPrint(
              'AIWebView error: '
              'code=${error.errorCode} '
              'type=${error.errorType} '
              'mainFrame=${error.isForMainFrame} '
              'url=${url == null ? '<unavailable>' : AIWebViewDiagnostics.sanitizeUrl(url)} '
              'description=${error.description}',
            );

            if (error.errorType ==
                WebResourceErrorType.webContentProcessTerminated) {
              debugPrint(
                'AIWebView WebKit content process terminated: '
                'provider=${widget.provider}',
              );
              widget.onWebContentProcessTerminated?.call(controller);
            }
          },
        ),
      )
      ..loadRequest(
        Uri.parse(
          widget.url,
        ),
      );
  }

  Future<void> _logCopilotCookieState(String checkpoint) async {
    if (!AIWebViewDiagnostics.enabledFor(widget.provider)) return;

    const domains = <String>[
      'https://copilot.com/',
      'https://copilot.microsoft.com/',
      'https://login.microsoftonline.com/',
      'https://login.live.com/',
    ];

    for (final domain in domains) {
      try {
        final uri = Uri.parse(domain);
        final cookies = await cookieManager.getCookies(domain: uri);
        debugPrint(
          'AIWebView auth-cookie-diagnostic '
          'provider=${widget.provider} checkpoint=$checkpoint '
          'domain=${uri.host} count=${cookies.length}',
        );
      } catch (error) {
        final uri = Uri.parse(domain);
        debugPrint(
          'AIWebView auth-cookie-diagnostic '
          'provider=${widget.provider} checkpoint=$checkpoint '
          'domain=${uri.host} error=${error.runtimeType}',
        );
      }
    }
  }

  void _logCopilotCookieStateForUrl(String url, String checkpoint) {
    final host = Uri.tryParse(url)?.host.toLowerCase();
    if (host == null || host.isEmpty) return;

    const relevantHosts = <String>{
      'copilot.com',
      'copilot.microsoft.com',
      'login.microsoftonline.com',
      'login.live.com',
    };
    if (!relevantHosts.contains(host)) return;

    _logCopilotCookieState(checkpoint);
  }

  @override
  void dispose() {
    debugPrint(
      'AIWebView dispose: '
      '${AIWebViewDiagnostics.sanitizeUrl(widget.url)}',
    );
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final webView = WebViewWidget(
      controller: controller,
    );

    if (widget.hidden) {
      // ProviderRuntime paints this full-size native view behind the actual
      // app UI. Do not use Opacity(0): on macOS that can make WebKit report a
      // zero-sized viewport and prevent composer layout.
      return IgnorePointer(child: webView);
    }

    return webView;
  }
}
