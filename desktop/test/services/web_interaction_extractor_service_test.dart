import 'dart:io';

import 'package:flutter_test/flutter_test.dart';

void main() {
  test('extractor start script uses runtime-safe selector quoting', () {
    final source = File('lib/services/web_interaction_extractor_service.dart').readAsStringSync();

    expect(source, contains('const cssQuote=v=>JSON.stringify(String(v)).slice(1,-1);'));
    expect(source, isNot(contains(
      r'''const cssQuote=v=>String(v).replace(/\\/g,'\\\\').replace(/"/g,'\\"');''',
    )));
    expect(source, contains('submitSelector'));
    expect(source, contains('observedSelector'));
  });
}
