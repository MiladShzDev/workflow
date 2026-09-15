import 'package:flutter/material.dart';

import '../services/provider_service.dart';
import '../webviews/ai_webview_manager.dart';

class ProviderPanel extends StatefulWidget {
  const ProviderPanel({super.key});

  @override
  State<ProviderPanel> createState() => _ProviderPanelState();
}

class _ProviderPanelState extends State<ProviderPanel> {
  final AIWebViewManager manager = AIWebViewManager();
  final TextEditingController promptController = TextEditingController();

  final Map<String, String> providers = {
    'chatgpt_web': 'https://chat.openai.com',
    'claude_web': 'https://claude.ai',
    'gemini_web': 'https://gemini.google.com',
    'copilot_web': 'https://copilot.microsoft.com',
    'perplexity_web': 'https://www.perplexity.ai',
  };

  String? selected;
  Widget? currentView;
  String? currentProvider;

  String requestStatus = 'idle';
  String? requestId;
  String requestResponse = '';
  String? requestError;
  bool sending = false;

  @override
  void dispose() {
    manager.dispose();
    promptController.dispose();
    super.dispose();
  }

  Future<void> runPrompt() async {
    final provider = selected;
    final prompt = promptController.text.trim();

    if (provider == null || prompt.isEmpty || sending) {
      return;
    }

    setState(() {
      sending = true;
      requestStatus = 'queued';
      requestId = null;
      requestResponse = '';
      requestError = null;
    });

    try {
      final queued = await ProviderService.sendPrompt(provider, prompt);
      final id = queued['request_id'] as String?;

      if (id == null || id.isEmpty) {
        throw Exception('Provider request did not return request_id');
      }

      if (!mounted) return;

      setState(() {
        requestId = id;
        requestStatus = queued['status'] as String? ?? 'queued';
      });

      final completed = await ProviderService.waitForCompletion(id);

      if (!mounted) return;

      final status = completed['status'] as String? ?? 'failed';
      final response = completed['response'];

      setState(() {
        requestStatus = status;
        requestResponse = response?.toString() ?? '';
        requestError = status == 'failed'
            ? response?.toString() ?? 'Request failed'
            : null;
      });
    } catch (error) {
      if (!mounted) return;

      setState(() {
        requestStatus = 'failed';
        requestError = error.toString();
      });
    } finally {
      if (mounted) {
        setState(() {
          sending = false;
        });
      }
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      backgroundColor: Colors.black,
      body: Row(
        children: [
          SizedBox(
            width: 220,
            child: Column(
              children: [
                const SizedBox(height: 20),
                ...providers.keys.map((provider) {
                  final active = selected == provider;

                  return Padding(
                    padding: const EdgeInsets.all(8),
                    child: SizedBox(
                      width: double.infinity,
                      child: ElevatedButton(
                        onPressed: sending
                            ? null
                            : () {
                                setState(() {
                                  selected = provider;
                                  currentProvider = provider;
                                  currentView = manager.buildView(
                                    provider,
                                    providers[provider]!,
                                  );
                                  requestStatus = 'idle';
                                  requestId = null;
                                  requestResponse = '';
                                  requestError = null;
                                });
                              },
                        style: ElevatedButton.styleFrom(
                          backgroundColor:
                              active ? Colors.deepPurple : null,
                        ),
                        child: Text(provider),
                      ),
                    ),
                  );
                }),
              ],
            ),
          ),
          const VerticalDivider(width: 1),
          Expanded(
            child: currentView == null
                ? const Center(
                    child: Text(
                      'Select an AI provider',
                      style: TextStyle(color: Colors.white54),
                    ),
                  )
                : Column(
                    children: [
                      Expanded(child: currentView!),
                      ConstrainedBox(
                        constraints: const BoxConstraints(maxHeight: 320),
                        child: SingleChildScrollView(
                          child: _RequestLifecyclePanel(
                            provider: currentProvider,
                            controller: promptController,
                            status: requestStatus,
                            requestId: requestId,
                            response: requestResponse,
                            error: requestError,
                            sending: sending,
                            onSend: runPrompt,
                          ),
                        ),
                      ),
                    ],
                  ),
          ),
        ],
      ),
    );
  }
}

class _RequestLifecyclePanel extends StatelessWidget {
  final String? provider;
  final TextEditingController controller;
  final String status;
  final String? requestId;
  final String response;
  final String? error;
  final bool sending;
  final VoidCallback onSend;

  const _RequestLifecyclePanel({
    required this.provider,
    required this.controller,
    required this.status,
    required this.requestId,
    required this.response,
    required this.error,
    required this.sending,
    required this.onSend,
  });

  Widget _scrollableText(String value) {
    return Container(
      constraints: const BoxConstraints(maxHeight: 140),
      padding: const EdgeInsets.all(8),
      decoration: BoxDecoration(
        color: const Color(0xFF18181B),
        borderRadius: BorderRadius.circular(8),
        border: Border.all(color: const Color(0xFF2A2A2E)),
      ),
      child: SingleChildScrollView(
        child: SelectableText(value),
      ),
    );
  }

  @override
  Widget build(BuildContext context) {
    return Container(
      padding: const EdgeInsets.all(14),
      decoration: const BoxDecoration(
        color: Color(0xFF121214),
        border: Border(
          top: BorderSide(color: Color(0xFF2A2A2E)),
        ),
      ),
      child: Column(
        crossAxisAlignment: CrossAxisAlignment.stretch,
        mainAxisSize: MainAxisSize.min,
        children: [
          Row(
            children: [
              const Text(
                'Request lifecycle',
                style: TextStyle(fontWeight: FontWeight.w700),
              ),
              const Spacer(),
              Text(
                status,
                style: TextStyle(
                  color: status == 'failed'
                      ? Colors.redAccent
                      : status == 'completed'
                          ? Colors.greenAccent
                          : Colors.white70,
                  fontWeight: FontWeight.w600,
                ),
              ),
            ],
          ),
          const SizedBox(height: 8),
          if (requestId != null)
            Text(
              'Request ID: $requestId',
              style: const TextStyle(
                color: Colors.white38,
                fontSize: 11,
              ),
            ),
          const SizedBox(height: 8),
          TextField(
            controller: controller,
            minLines: 2,
            maxLines: 4,
            enabled: !sending && provider != null,
            decoration: const InputDecoration(
              hintText: 'Send a prompt to the selected provider...',
              filled: true,
              fillColor: Color(0xFF18181B),
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 8),
          Align(
            alignment: Alignment.centerRight,
            child: FilledButton.icon(
              onPressed: sending || provider == null ? null : onSend,
              icon: sending
                  ? const SizedBox(
                      width: 16,
                      height: 16,
                      child: CircularProgressIndicator(strokeWidth: 2),
                    )
                  : const Icon(Icons.send),
              label: Text(sending ? 'Running...' : 'Run request'),
            ),
          ),
          if (error != null) ...[
            const SizedBox(height: 8),
            _scrollableText(error!),
          ],
          if (response.isNotEmpty && status == 'completed') ...[
            const SizedBox(height: 8),
            const Text(
              'Response',
              style: TextStyle(fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 4),
            _scrollableText(response),
          ],
        ],
      ),
    );
  }
}
