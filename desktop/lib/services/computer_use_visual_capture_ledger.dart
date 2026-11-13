/// Tracks the one-shot visual acquisition lifecycle for each approved Operation.
///
/// The native capture itself is deliberately not cached here. This ledger keeps
/// only the fact that acquisition was attempted and the Backend-issued opaque
/// evidence reference, never screenshot bytes.
class ComputerUseVisualCaptureLedger {
  final Set<String> _captureAttempts = <String>{};
  final Map<String, String> _evidenceReferences = <String, String>{};

  bool beginCapture(String operationId) {
    _validateOperationId(operationId);
    return _captureAttempts.add(operationId);
  }

  bool wasCaptureAttempted(String operationId) {
    _validateOperationId(operationId);
    return _captureAttempts.contains(operationId);
  }

  String? evidenceReference(String operationId) {
    _validateOperationId(operationId);
    return _evidenceReferences[operationId];
  }

  void recordEvidenceReference(String operationId, String reference) {
    _validateOperationId(operationId);
    if (!_captureAttempts.contains(operationId) ||
        reference.trim().isEmpty ||
        reference.length > 128) {
      throw ArgumentError('Visual evidence reference is not bound to a capture attempt.');
    }
    final existing = _evidenceReferences[operationId];
    if (existing != null && existing != reference) {
      throw StateError('An Operation cannot acquire a second visual evidence reference.');
    }
    _evidenceReferences[operationId] = reference;
  }

  void clear(String operationId) {
    _validateOperationId(operationId);
    _captureAttempts.remove(operationId);
    _evidenceReferences.remove(operationId);
  }

  static void _validateOperationId(String operationId) {
    if (!RegExp(r'^[A-Za-z0-9_-]{32,128}$').hasMatch(operationId)) {
      throw ArgumentError('Invalid Computer Use Operation identity.');
    }
  }
}
