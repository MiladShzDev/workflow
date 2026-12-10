import 'dart:convert';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import 'local_backend_auth.dart';

/// Authenticated Desktop client for the ADR-076 Operation lifecycle.
///
/// This client transports the Backend-owned Operation contract. It does not
/// construct approval digests, authorize Actions, or execute native input.
class ComputerUseOperationService {
  ComputerUseOperationService._();

  static const String _base =
      'http://127.0.0.1:8765/api/v1/computer-use/operations';
  static const String _sessionBase =
      'http://127.0.0.1:8765/api/v1/computer-use/sessions';
  static final RegExp _digestPattern = RegExp(r'^[0-9a-f]{64}$');
  static final RegExp _opaqueIdPattern = RegExp(r'^[A-Za-z0-9_-]{32,128}$');

  static Future<Map<String, dynamic>> create({
    required String requestId,
    required String conversationId,
    required Map<String, dynamic> proposal,
    required String idempotencyKey,
    http.Client? client,
  }) {
    _validateRequestIdentity(requestId, conversationId);
    _validateIdempotencyKey(idempotencyKey);
    if (proposal.isEmpty) {
      throw ArgumentError('An Operation proposal is required.');
    }
    return _request(
      client: client,
      method: 'POST',
      uri: Uri.parse(_base),
      body: {
        'schema_version': 1,
        'request_id': requestId,
        'conversation_id': conversationId,
        'proposal': proposal,
        'idempotency_key': idempotencyKey,
      },
      resultKey: 'operation',
    );
  }

  static Future<Map<String, dynamic>> generateApiComputerUse({
    required String requestId,
    required String conversationId,
    required String providerId,
    required String modelId,
    required String prompt,
    http.Client? client,
  }) async {
    _validateRequestIdentity(requestId, conversationId);
    if (providerId.trim().isEmpty ||
        providerId.length > 256 ||
        modelId.trim().isEmpty ||
        modelId.length > 256 ||
        prompt.trim().isEmpty ||
        prompt.length > 100000) {
      throw ArgumentError(
        'Invalid API Computer Use inference identity or prompt.',
      );
    }
    final response = await _request(
      client: client,
      method: 'POST',
      uri: Uri.parse(
        '$_sessionBase/${Uri.encodeComponent(requestId)}/api-inference',
      ),
      body: {
        'request_id': requestId,
        'conversation_id': conversationId,
        'provider_id': providerId,
        'model_id': modelId,
        'prompt': prompt,
      },
      timeout: const Duration(seconds: 150),
    );
    if (response['model_id'] != modelId || response['response'] is! String) {
      throw const FormatException(
        'Invalid API Computer Use inference response.',
      );
    }
    return response;
  }

  static Future<List<Map<String, dynamic>>> list({
    required String conversationId,
    http.Client? client,
  }) async {
    _validateConversationId(conversationId);
    final response = await _request(
      client: client,
      method: 'GET',
      uri: Uri.parse(
        _base,
      ).replace(queryParameters: {'conversation_id': conversationId}),
    );
    final value = response['operations'];
    if (value is! List || value.any((item) => item is! Map<String, dynamic>)) {
      throw const FormatException('Invalid Operation list response.');
    }
    return value.cast<Map<String, dynamic>>();
  }

  static Future<Map<String, dynamic>> get({
    required String operationId,
    required String conversationId,
    http.Client? client,
  }) {
    _validateOperationId(operationId);
    _validateConversationId(conversationId);
    return _request(
      client: client,
      method: 'GET',
      uri: Uri.parse(
        '$_base/${Uri.encodeComponent(operationId)}',
      ).replace(queryParameters: {'conversation_id': conversationId}),
      resultKey: 'operation',
    );
  }

  static Future<Map<String, dynamic>> decide({
    required String operationId,
    required String conversationId,
    required String approvalId,
    required String digest,
    required String decision,
    bool visualCaptureConsent = false,
    bool visualModelProcessingConsent = false,
    bool visualApiProcessingConsent = false,
    bool visualLocalOcrConsent = false,
    http.Client? client,
  }) {
    _validateOperationId(operationId);
    _validateConversationId(conversationId);
    _validateApprovalId(approvalId);
    _validateDigest(digest);
    if (!const {'approved', 'rejected'}.contains(decision)) {
      throw ArgumentError('Operation decision must be approved or rejected.');
    }
    if (visualModelProcessingConsent &&
        (!visualCaptureConsent || decision != 'approved')) {
      throw ArgumentError(
        'Local image processing requires explicit Visual Capture consent.',
      );
    }
    if (visualApiProcessingConsent &&
        (!visualCaptureConsent || decision != 'approved')) {
      throw ArgumentError(
        'API image processing requires explicit Visual Capture consent.',
      );
    }
    if (visualLocalOcrConsent &&
        (!visualCaptureConsent || decision != 'approved')) {
      throw ArgumentError(
        'Local OCR requires explicit Visual Capture consent.',
      );
    }
    return _request(
      client: client,
      method: 'POST',
      uri: Uri.parse('$_base/${Uri.encodeComponent(operationId)}/decision'),
      body: {
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
        'decision': decision,
        'visual_capture_consent': visualCaptureConsent,
        'visual_model_processing_consent': visualModelProcessingConsent,
        'visual_api_processing_consent': visualApiProcessingConsent,
        'visual_local_ocr_consent': visualLocalOcrConsent,
      },
      resultKey: 'operation',
    );
  }

  static Future<Map<String, dynamic>> recognizeLocalOCR({
    required String operationId,
    required String requestId,
    required String conversationId,
    required String approvalId,
    required String digest,
    required String evidenceRef,
    http.Client? client,
  }) async {
    _validateOperationId(operationId);
    _validateRequestIdentity(requestId, conversationId);
    _validateApprovalId(approvalId);
    _validateDigest(digest);
    if (evidenceRef.trim().isEmpty || evidenceRef.length > 128) {
      throw ArgumentError('Invalid local OCR evidence reference.');
    }
    final response = await _request(
      client: client,
      method: 'POST',
      uri: Uri.parse('$_base/${Uri.encodeComponent(operationId)}/local-ocr'),
      body: {
        'request_id': requestId,
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
        'evidence_ref': evidenceRef,
      },
      timeout: const Duration(seconds: 45),
    );
    final result = response['result'];
    if (result is! Map<String, dynamic> ||
        result['schema_version'] != 1 ||
        result['source'] != 'local_apple_vision' ||
        !const {'complete', 'truncated'}.contains(result['status']) ||
        result['truncated'] is! bool ||
        (result['status'] == 'truncated') != result['truncated'] ||
        result['content_trust'] != 'untrusted_observation' ||
        result['media_bytes_included'] != false ||
        result['text'] is! String ||
        (result['text'] as String).length > 32768 ||
        result['lines'] is! List ||
        (result['lines'] as List).length > 256) {
      throw const FormatException('Invalid local OCR result.');
    }
    final lines = result['lines'] as List;
    final projectedLines = <String>[];
    for (final rawLine in lines) {
      if (rawLine is! Map ||
          rawLine.length != 3 ||
          !rawLine.containsKey('text') ||
          !rawLine.containsKey('confidence') ||
          !rawLine.containsKey('bounding_box') ||
          rawLine['text'] is! String ||
          (rawLine['text'] as String).length > 256 ||
          rawLine['confidence'] is! num ||
          !(rawLine['confidence'] as num).isFinite ||
          (rawLine['confidence'] as num) < 0 ||
          (rawLine['confidence'] as num) > 1 ||
          rawLine['bounding_box'] is! Map) {
        throw const FormatException('Invalid local OCR line.');
      }
      final box = rawLine['bounding_box'] as Map;
      if (box.keys.toSet().difference({
            'x',
            'y',
            'width',
            'height',
          }).isNotEmpty ||
          box.length != 4 ||
          box.values.any((value) => value is! num || !value.isFinite)) {
        throw const FormatException('Invalid local OCR geometry.');
      }
      final x = box['x'] as num;
      final y = box['y'] as num;
      final width = box['width'] as num;
      final height = box['height'] as num;
      if (x < 0 ||
          x > 1 ||
          y < 0 ||
          y > 1 ||
          width <= 0 ||
          width > 1 ||
          height <= 0 ||
          height > 1 ||
          x + width > 1.000001 ||
          y + height > 1.000001) {
        throw const FormatException('Local OCR geometry is out of bounds.');
      }
      projectedLines.add(rawLine['text'] as String);
    }
    if ((result['text'] as String) != projectedLines.join('\n')) {
      throw const FormatException('Local OCR text projection is inconsistent.');
    }
    return Map<String, dynamic>.from(result);
  }

  static Future<Map<String, dynamic>> inferWithApiVision({
    required String operationId,
    required String requestId,
    required String conversationId,
    required String approvalId,
    required String digest,
    required String evidenceRef,
    required String prompt,
    http.Client? client,
  }) async {
    _validateOperationId(operationId);
    _validateRequestIdentity(requestId, conversationId);
    _validateApprovalId(approvalId);
    _validateDigest(digest);
    if (evidenceRef.trim().isEmpty ||
        evidenceRef.length > 128 ||
        prompt.trim().isEmpty ||
        prompt.length > 100000) {
      throw ArgumentError('Invalid API Vision evidence reference or prompt.');
    }
    final response = await _request(
      client: client,
      method: 'POST',
      uri: Uri.parse(
        '$_base/${Uri.encodeComponent(operationId)}/vision-inference',
      ),
      body: {
        'request_id': requestId,
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
        'evidence_ref': evidenceRef,
        'prompt': prompt,
      },
      timeout: const Duration(seconds: 150),
    );
    if (response['model_id'] is! String || response['response'] is! String) {
      throw const FormatException('Invalid API Vision inference response.');
    }
    return response;
  }

  static Future<Map<String, dynamic>> inferWithApiText({
    required String operationId,
    required String requestId,
    required String conversationId,
    required String approvalId,
    required String digest,
    required String prompt,
    http.Client? client,
  }) async {
    _validateOperationId(operationId);
    _validateRequestIdentity(requestId, conversationId);
    _validateApprovalId(approvalId);
    _validateDigest(digest);
    if (prompt.trim().isEmpty || prompt.length > 100000) {
      throw ArgumentError('Invalid API Computer Use prompt.');
    }
    final response = await _request(
      client: client,
      method: 'POST',
      uri: Uri.parse('$_base/${Uri.encodeComponent(operationId)}/text-inference'),
      body: {
        'request_id': requestId,
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
        'prompt': prompt,
      },
      timeout: const Duration(seconds: 150),
    );
    if (response['model_id'] is! String || response['response'] is! String) {
      throw const FormatException('Invalid API text inference response.');
    }
    return response;
  }

  static Future<Map<String, dynamic>> observe({
    required String operationId,
    required String requestId,
    required String conversationId,
    required String approvalId,
    required String digest,
    required String visualCaptureStatus,
    Uint8List? visualImage,
    int? visualWindowId,
    Map<String, double>? visualWindowFrame,
    http.Client? client,
  }) {
    _validateOperationId(operationId);
    _validateRequestIdentity(requestId, conversationId);
    _validateApprovalId(approvalId);
    _validateDigest(digest);
    if (!const {
      'not_requested',
      'complete',
      'unavailable',
      'failed',
      'timed_out',
      'cancelled',
    }.contains(visualCaptureStatus)) {
      throw ArgumentError('Invalid Visual Capture lifecycle status.');
    }
    if ((visualCaptureStatus == 'complete') != (visualImage != null) ||
        (visualCaptureStatus == 'complete') != (visualWindowId != null) ||
        (visualCaptureStatus == 'complete') != (visualWindowFrame != null)) {
      throw ArgumentError(
        'Visual Capture bytes and lifecycle status do not match.',
      );
    }
    return _request(
      client: client,
      method: 'POST',
      uri: Uri.parse('$_base/${Uri.encodeComponent(operationId)}/observations'),
      body: {
        'request_id': requestId,
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
        'ax_requested': true,
        'visual_capture_status': visualCaptureStatus,
        if (visualImage != null)
          'visual_image_base64': base64Encode(visualImage),
        if (visualWindowId != null) 'visual_window_id': visualWindowId,
        if (visualWindowFrame != null) 'visual_window_frame': visualWindowFrame,
      },
    );
  }

  static Future<Map<String, dynamic>> previewContent({
    required String operationId,
    required String conversationId,
    http.Client? client,
  }) async {
    _validateOperationId(operationId);
    _validateConversationId(conversationId);
    final response = await _request(
      client: client,
      method: 'GET',
      uri: Uri.parse(
        '$_base/${Uri.encodeComponent(operationId)}/content-preview',
      ).replace(queryParameters: {'conversation_id': conversationId}),
    );
    final preview = response['preview'];
    if (preview is! Map<String, dynamic> ||
        preview['operation_id'] != operationId ||
        preview['text'] is! String ||
        preview['content_id'] is! String ||
        preview['sha256'] is! String ||
        preview['byte_length'] is! int ||
        preview['operation_digest'] is! String) {
      throw const FormatException(
        'Invalid Operation content preview response.',
      );
    }
    return preview;
  }

  static Future<Map<String, dynamic>> admitAction({
    required String operationId,
    required String requestId,
    required String conversationId,
    required String approvalId,
    required String digest,
    required String action,
    required Map<String, dynamic> parameters,
    required String idempotencyKey,
    http.Client? client,
  }) {
    _validateOperationId(operationId);
    _validateRequestIdentity(requestId, conversationId);
    _validateApprovalId(approvalId);
    _validateDigest(digest);
    _validateIdempotencyKey(idempotencyKey);
    if (action.trim().isEmpty || action.length > 64) {
      throw ArgumentError('A bounded Operation Action name is required.');
    }
    return _request(
      client: client,
      method: 'POST',
      uri: Uri.parse('$_base/${Uri.encodeComponent(operationId)}/actions'),
      body: {
        'request_id': requestId,
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
        'action': action,
        'parameters': parameters,
        'idempotency_key': idempotencyKey,
      },
    );
  }

  static Future<Map<String, dynamic>> executeAction({
    required String operationId,
    required String actionId,
    required String requestId,
    required String conversationId,
    required String approvalId,
    required String digest,
    http.Client? client,
  }) {
    _validateOperationId(operationId);
    _validateOperationId(actionId);
    _validateRequestIdentity(requestId, conversationId);
    _validateApprovalId(approvalId);
    _validateDigest(digest);
    return _request(
      client: client,
      method: 'POST',
      uri: Uri.parse(
        '$_base/${Uri.encodeComponent(operationId)}/actions/${Uri.encodeComponent(actionId)}/execute',
      ),
      body: {
        'request_id': requestId,
        'conversation_id': conversationId,
        'approval_id': approvalId,
        'digest': digest,
      },
    );
  }

  static Future<Map<String, dynamic>> finalize({
    required String operationId,
    required String requestId,
    required String conversationId,
    required String digest,
    http.Client? client,
  }) {
    _validateOperationId(operationId);
    _validateRequestIdentity(requestId, conversationId);
    _validateDigest(digest);
    return _request(
      client: client,
      method: 'POST',
      uri: Uri.parse('$_base/${Uri.encodeComponent(operationId)}/finalize'),
      body: {
        'request_id': requestId,
        'conversation_id': conversationId,
        'digest': digest,
      },
    );
  }

  static Future<Map<String, dynamic>> _request({
    required String method,
    required Uri uri,
    Map<String, dynamic>? body,
    String? resultKey,
    http.Client? client,
    Duration? timeout,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final headers = LocalBackendAuth.headers({
        if (body != null) 'content-type': 'application/json',
      });
      final response = method == 'GET'
          ? await requestClient
                .get(uri, headers: headers)
                .timeout(timeout ?? const Duration(seconds: 15))
          : await requestClient
                .post(uri, headers: headers, body: jsonEncode(body))
                .timeout(timeout ?? const Duration(seconds: 30));
      final decoded = jsonDecode(response.body);
      if (response.statusCode != 200 ||
          decoded is! Map<String, dynamic> ||
          decoded['success'] != true ||
          (resultKey != null && decoded[resultKey] is! Map<String, dynamic>)) {
        final status = decoded is Map ? decoded['status'] : null;
        final reason = decoded is Map ? decoded['reason'] : null;
        throw FormatException(
          'Computer Use Operation request failed: ${status ?? reason ?? 'HTTP_${response.statusCode}'}',
        );
      }
      return decoded;
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static void _validateRequestIdentity(
    String requestId,
    String conversationId,
  ) {
    if (requestId.trim().isEmpty || requestId.length > 256) {
      throw ArgumentError('Invalid Operation request identity.');
    }
    _validateConversationId(conversationId);
  }

  static void _validateConversationId(String value) {
    if (value.length != 32 || !_opaqueIdPattern.hasMatch(value)) {
      throw ArgumentError('Invalid Operation conversation identity.');
    }
  }

  static void _validateOperationId(String value) {
    if (!_opaqueIdPattern.hasMatch(value)) {
      throw ArgumentError('Invalid Operation or Action identity.');
    }
  }

  static void _validateApprovalId(String value) {
    if (value.length != 32 || !_opaqueIdPattern.hasMatch(value)) {
      throw ArgumentError('Invalid Operation approval identity.');
    }
  }

  static void _validateDigest(String value) {
    if (!_digestPattern.hasMatch(value)) {
      throw ArgumentError('Invalid Operation digest.');
    }
  }

  static void _validateIdempotencyKey(String value) {
    if (value.trim().isEmpty || value.length > 128) {
      throw ArgumentError('Invalid Operation idempotency key.');
    }
  }
}
