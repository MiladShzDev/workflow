import 'package:flutter_test/flutter_test.dart';
import 'package:desktop/services/webview_bridge_service.dart';

void main() {
  test('machine-readable JSON response drops a trailing boundary underscore', () {
    const response =
        '{"capabilities":["text-generation"],"modality":"text","context_capacity":1000}_';

    expect(
      WebViewBridgeService.normalizeMachineReadableResponseForTesting(response),
      '{"capabilities":["text-generation"],"modality":"text","context_capacity":1000}',
    );
  });

  test('valid JSON response is preserved unchanged', () {
    const response =
        '{"capabilities":["text-generation"],"modality":"text"}';

    expect(
      WebViewBridgeService.normalizeMachineReadableResponseForTesting(response),
      response,
    );
  });

  test('ordinary human response ending in underscore is preserved', () {
    const response = 'hello_';

    expect(
      WebViewBridgeService.normalizeMachineReadableResponseForTesting(response),
      response,
    );
  });

  test('non-JSON response ending in underscore is preserved', () {
    const response = 'status: ready_';

    expect(
      WebViewBridgeService.normalizeMachineReadableResponseForTesting(response),
      response,
    );
  });
}
