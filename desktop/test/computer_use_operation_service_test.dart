import 'dart:convert';
import 'dart:typed_data';

import 'package:desktop/services/computer_use_operation_service.dart';
import 'package:flutter_test/flutter_test.dart';
import 'package:http/http.dart' as http;
import 'package:http/testing.dart';

const conversationId = 'cccccccccccccccccccccccccccccccc';
const operationId = 'dddddddddddddddddddddddddddddddd';
const approvalId = 'aaaaaaaaaaaaaaaaaaaaaaaaaaaaaaaa';
const digest = 'bbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbbb';
const requestId = 'eeeeeeeeeeeeeeeeeeeeeeeeeeeeeeee';

void main() {
  group('ComputerUseOperationService', () {
    test('validates identifiers before issuing requests', () {
      expect(
        () => ComputerUseOperationService.get(
          operationId: 'invalid',
          conversationId: conversationId,
        ),
        throwsArgumentError,
      );
    });
  });
}
