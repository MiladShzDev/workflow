import 'package:desktop/services/computer_use_visual_capture_ledger.dart';
import 'package:flutter_test/flutter_test.dart';

void main() {
  const operationId = 'oooooooooooooooooooooooooooooooo';

  group('ComputerUseVisualCaptureLedger', () {
    test('allows only one native capture attempt per Operation', () {
      final ledger = ComputerUseVisualCaptureLedger();

      expect(ledger.beginCapture(operationId), isTrue);
      expect(ledger.wasCaptureAttempted(operationId), isTrue);
      expect(ledger.beginCapture(operationId), isFalse);
    });

    test('retains only the Backend evidence reference, not image bytes', () {
      final ledger = ComputerUseVisualCaptureLedger();
      ledger.beginCapture(operationId);

      ledger.recordEvidenceReference(operationId, 'evidence-reference-1');

      expect(
        ledger.evidenceReference(operationId),
        'evidence-reference-1',
      );
      expect(
        () => ledger.recordEvidenceReference(
          operationId,
          'evidence-reference-2',
        ),
        throwsStateError,
      );
    });

    test('does not accept an evidence reference without a capture attempt', () {
      final ledger = ComputerUseVisualCaptureLedger();

      expect(
        () => ledger.recordEvidenceReference(
          operationId,
          'evidence-reference-1',
        ),
        throwsArgumentError,
      );
    });

    test('clears attempt and reference at Operation terminal cleanup', () {
      final ledger = ComputerUseVisualCaptureLedger();
      ledger.beginCapture(operationId);
      ledger.recordEvidenceReference(operationId, 'evidence-reference-1');

      ledger.clear(operationId);

      expect(ledger.wasCaptureAttempted(operationId), isFalse);
      expect(ledger.evidenceReference(operationId), isNull);
      expect(ledger.beginCapture(operationId), isTrue);
    });

    test('rejects malformed Operation identity', () {
      final ledger = ComputerUseVisualCaptureLedger();

      expect(() => ledger.beginCapture('../operation'), throwsArgumentError);
    });
  });
}
