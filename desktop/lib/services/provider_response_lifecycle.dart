enum ProviderResponseState { idle, sending, streaming, done, error, timeout, cancelled }

enum ProviderResponseEventType { delta, completed, error }

/// A request-correlated event. Avoid logging content; only explicit consumers
/// should forward delta content to a UI or backend.
class ProviderResponseEvent {
  final String requestId;
  final String provider;
  final int sequence;
  final ProviderResponseEventType type;
  final String? content;
  final String contentFormat;
  final String source;
  final String? terminalReason;

  const ProviderResponseEvent({
    required this.requestId,
    required this.provider,
    required this.sequence,
    required this.type,
    this.content,
    this.contentFormat = 'text',
    this.source = 'bridge',
    this.terminalReason,
  });

  Map<String, Object?> toJson() => {
        'request_id': requestId,
        'provider': provider,
        'sequence': sequence,
        'type': switch (type) {
          ProviderResponseEventType.delta => 'delta',
          ProviderResponseEventType.completed => 'completed',
          ProviderResponseEventType.error => 'error',
        },
        if (content != null) 'content': content,
        'content_format': contentFormat,
        'source': source,
        if (terminalReason != null) 'terminal_reason': terminalReason,
      };
}

/// Deterministic per-request state machine with exactly one terminal event.
class ProviderResponseLifecycle {
  final String requestId;
  final String provider;
  ProviderResponseState _state = ProviderResponseState.idle;
  int _sequence = 0;
  bool _terminalEmitted = false;

  ProviderResponseLifecycle({
    required this.requestId,
    required this.provider,
  }) {
    if (requestId.trim().isEmpty || provider.trim().isEmpty) {
      throw ArgumentError('request_id and provider must be non-empty');
    }
  }

  ProviderResponseState get state => _state;
  int get sequence => _sequence;
  bool get isTerminal => _terminalEmitted;

  ProviderResponseEvent? startSending() {
    if (_state != ProviderResponseState.idle) return null;
    _state = ProviderResponseState.sending;
    return _event(ProviderResponseEventType.delta, source: 'lifecycle');
  }

  ProviderResponseEvent? startStreaming({String source = 'network'}) {
    if (_state != ProviderResponseState.sending) return null;
    _state = ProviderResponseState.streaming;
    return _event(ProviderResponseEventType.delta, source: source);
  }

  ProviderResponseEvent? addDelta(
    String content, {
    String source = 'network',
    String contentFormat = 'text',
  }) {
    if (_state != ProviderResponseState.streaming ||
        _terminalEmitted ||
        content.isEmpty) {
      return null;
    }
    return _event(
      ProviderResponseEventType.delta,
      content: content,
      source: source,
      contentFormat: contentFormat,
    );
  }

  ProviderResponseEvent? complete({String source = 'network'}) {
    if (_terminalEmitted ||
        (_state != ProviderResponseState.sending &&
            _state != ProviderResponseState.streaming)) {
      return null;
    }
    _state = ProviderResponseState.done;
    _terminalEmitted = true;
    return _event(ProviderResponseEventType.completed, source: source);
  }

  ProviderResponseEvent? fail(
    String reason, {
    bool timedOut = false,
    bool cancelled = false,
    String source = 'bridge',
  }) {
    if (_terminalEmitted) return null;
    _state = cancelled
        ? ProviderResponseState.cancelled
        : timedOut
            ? ProviderResponseState.timeout
            : ProviderResponseState.error;
    _terminalEmitted = true;
    return _event(
      ProviderResponseEventType.error,
      source: source,
      terminalReason: reason.trim().isEmpty ? 'unknown_error' : reason,
    );
  }

  ProviderResponseEvent _event(
    ProviderResponseEventType type, {
    String? content,
    String source = 'bridge',
    String contentFormat = 'text',
    String? terminalReason,
  }) =>
      ProviderResponseEvent(
        requestId: requestId,
        provider: provider,
        sequence: _sequence++,
        type: type,
        content: content,
        contentFormat: contentFormat,
        source: source,
        terminalReason: terminalReason,
      );
}
