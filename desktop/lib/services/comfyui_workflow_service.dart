import 'dart:async';
import 'dart:convert';
import 'dart:io';
import 'dart:typed_data';

import 'package:http/http.dart' as http;

import 'local_backend_auth.dart';

/// A request may have reached Backend even though Desktop did not receive its response.
/// Retrying the same immutable request identity lets Backend replay a completed result.
class ComfyUIWorkflowRetryableException implements Exception {
  const ComfyUIWorkflowRetryableException(this.reason);

  final String reason;

  @override
  String toString() => 'ComfyUI workflow request outcome is unknown: $reason';
}

/// Desktop boundary for the user-owned native ComfyUI Product API.
class ComfyUIWorkflowService {
  ComfyUIWorkflowService._();

  static final Uri _baseUri = Uri.parse(
    'http://127.0.0.1:8765/api/v1/comfyui-workflows',
  );
  static final RegExp _fingerprintPattern = RegExp(r'^[0-9a-f]{64}$');
  static final RegExp _imageAssetPattern = RegExp(r'^ast_[A-Za-z0-9_-]{32}$');
  static final RegExp _videoAssetPattern = RegExp(r'^vid_[0-9a-f]{32}$');
  static const int maxWorkflowBytes = 16 * 1024 * 1024;
  static const int maxAssetBytes = 256 * 1024 * 1024;

  static Map<String, dynamic> parseWorkflowGraph(Uint8List bytes) {
    if (bytes.isEmpty || bytes.length > maxWorkflowBytes) {
      throw const FormatException(
        'Workflow JSON must be between 1 byte and 16 MiB.',
      );
    }
    final decoded = jsonDecode(utf8.decode(bytes));
    if (decoded is! Map<String, dynamic> || decoded.isEmpty) {
      throw const FormatException(
        'ComfyUI workflow must be a non-empty native prompt graph object.',
      );
    }
    return Map<String, dynamic>.from(decoded);
  }

  static Future<Map<String, dynamic>> getStatus({
    http.Client? client,
    Map<String, String> Function()? headers,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(
            _baseUri.resolve('/api/v1/comfyui-workflows/status'),
            headers: (headers ?? LocalBackendAuth.headers)(),
          )
          .timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException(
          'ComfyUI workflow status must be a JSON object.',
        );
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw StateError(
          'ComfyUI workflow status unavailable: '
          '${code ?? 'HTTP_${response.statusCode}'}.',
        );
      }
      final tasks = decoded['supported_tasks'];
      const bindingStates = {'verified', 'lost', 'not_applicable'};
      if (decoded['available'] is! bool ||
          tasks is! List ||
          tasks.any((task) => task != 'image' && task != 'video') ||
          decoded['execution_mode'] is! String ||
          decoded['process_lifecycle'] is! String ||
          !bindingStates.contains(decoded['binding_state']) ||
          (decoded['custom_nodes_disclosure'] != null &&
              decoded['custom_nodes_disclosure'] is! String)) {
        throw const FormatException(
          'ComfyUI workflow status does not match the Desktop contract.',
        );
      }
      return Map<String, dynamic>.from(decoded);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> getProgress({
    required String requestId,
    required String conversationId,
    http.Client? client,
    Map<String, String> Function()? headers,
  }) async {
    if (requestId.trim().isEmpty ||
        requestId.length > 128 ||
        conversationId.trim().isEmpty ||
        conversationId.length > 128) {
      throw ArgumentError('A request and conversation identity are required.');
    }
    final uri = _baseUri
        .resolve('/api/v1/comfyui-workflows/progress/${Uri.encodeComponent(requestId)}')
        .replace(queryParameters: {'conversation_id': conversationId});
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .get(uri, headers: (headers ?? LocalBackendAuth.headers)())
          .timeout(const Duration(seconds: 5));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException(
          'ComfyUI workflow progress must be a JSON object.',
        );
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw StateError(
          'ComfyUI workflow progress unavailable: '
          '${code ?? 'HTTP_${response.statusCode}'}.',
        );
      }
      const statuses = {'running', 'completed', 'failed', 'cancelled'};
      if (decoded['request_id'] != requestId ||
          decoded['conversation_id'] != conversationId ||
          (decoded['task'] != 'image' && decoded['task'] != 'video') ||
          !statuses.contains(decoded['status']) ||
          decoded['stage'] is! String ||
          (decoded['stage'] as String).isEmpty ||
          (decoded['stage'] as String).length > 128) {
        throw const FormatException(
          'ComfyUI workflow progress does not match the Desktop contract.',
        );
      }
      return Map<String, dynamic>.from(decoded);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> attachUserProcess({
    required int processId,
    required int port,
    required bool trustedLocalAcknowledged,
    http.Client? client,
    Map<String, String> Function()? headers,
  }) async {
    if (processId <= 1 ||
        processId > 2147483647 ||
        port < 1024 ||
        port > 65535 ||
        !trustedLocalAcknowledged) {
      throw ArgumentError(
        'A valid process, port and explicit Trusted Local acknowledgement are required.',
      );
    }
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            _baseUri.resolve('/api/v1/comfyui-workflows/attach'),
            headers: {
              ...(headers ?? LocalBackendAuth.headers)(),
              'content-type': 'application/json',
            },
            body: jsonEncode({
              'process_id': processId,
              'port': port,
              'trusted_local_acknowledged': true,
            }),
          )
          .timeout(const Duration(seconds: 8));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException(
          'ComfyUI process attachment must return a JSON object.',
        );
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw StateError(
          'ComfyUI process attachment failed: '
          '${code ?? 'HTTP_${response.statusCode}'}.',
        );
      }
      if (decoded['available'] != true ||
          decoded['execution_mode'] != 'user_owned_trusted_local' ||
          decoded['process_lifecycle'] != 'user_owned_not_managed' ||
          decoded['supported_tasks'] is! List ||
          (decoded['supported_tasks'] as List).length != 2 ||
          !(decoded['supported_tasks'] as List).contains('image') ||
          !(decoded['supported_tasks'] as List).contains('video')) {
        throw const FormatException(
          'ComfyUI process attachment response violates the Product contract.',
        );
      }
      return Map<String, dynamic>.from(decoded);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> detachUserProcess({
    http.Client? client,
    Map<String, String> Function()? headers,
  }) async {
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final response = await requestClient
          .post(
            _baseUri.resolve('/api/v1/comfyui-workflows/detach'),
            headers: (headers ?? LocalBackendAuth.headers)(),
          )
          .timeout(const Duration(seconds: 8));
      final decoded = jsonDecode(response.body);
      if (decoded is! Map<String, dynamic>) {
        throw const FormatException(
          'ComfyUI process detachment must return a JSON object.',
        );
      }
      if (response.statusCode != 200) {
        final detail = decoded['detail'];
        final code = detail is Map ? detail['code'] : null;
        throw StateError(
          'ComfyUI process detachment failed: '
          '${code ?? 'HTTP_${response.statusCode}'}.',
        );
      }
      if (decoded['detached'] != true ||
          decoded['available'] != false ||
          decoded['execution_mode'] != 'unavailable' ||
          decoded['process_lifecycle'] != 'user_owned_not_managed') {
        throw const FormatException(
          'ComfyUI process detachment response violates the Product contract.',
        );
      }
      return Map<String, dynamic>.from(decoded);
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Uint8List> getAssetBytes({
    required String task,
    required String assetId,
    required String requestId,
    required String conversationId,
    http.Client? client,
    Map<String, String> Function()? headers,
  }) async {
    final validId = task == 'image'
        ? _imageAssetPattern.hasMatch(assetId)
        : task == 'video' && _videoAssetPattern.hasMatch(assetId);
    if (!validId ||
        requestId.trim().isEmpty ||
        requestId.length > 128 ||
        conversationId.trim().isEmpty ||
        conversationId.length > 128) {
      throw ArgumentError('A valid request-owned ComfyUI asset is required.');
    }
    final base = task == 'image'
        ? Uri.parse('http://127.0.0.1:8765/api/v1/chat-assets/$assetId/content')
        : Uri.parse(
            'http://127.0.0.1:8765/api/v1/video-generation/assets/$assetId',
          );
    final uri = base.replace(
      queryParameters: {
        'request_id': requestId,
        'conversation_id': conversationId,
      },
    );
    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      final request = http.Request('GET', uri)
        ..headers.addAll((headers ?? LocalBackendAuth.headers)());
      final response = await requestClient
          .send(request)
          .timeout(const Duration(seconds: 90));
      if (response.statusCode != 200) {
        throw StateError(
          'ComfyUI asset retrieval failed: HTTP_${response.statusCode}.',
        );
      }
      final contentType = response.headers['content-type']?.split(';').first;
      final validType = task == 'image'
          ? const {
              'image/png',
              'image/jpeg',
              'image/webp',
            }.contains(contentType)
          : const {'video/mp4', 'video/x-msvideo'}.contains(contentType);
      if (!validType) {
        throw const FormatException(
          'ComfyUI asset response has an unsupported media type.',
        );
      }
      final builder = BytesBuilder(copy: false);
      var totalBytes = 0;
      await for (final chunk in response.stream.timeout(
        const Duration(seconds: 90),
      )) {
        totalBytes += chunk.length;
        if (totalBytes > maxAssetBytes) {
          throw const FormatException(
            'ComfyUI asset response exceeds 256 MiB.',
          );
        }
        builder.add(chunk);
      }
      if (totalBytes == 0) {
        throw const FormatException('ComfyUI asset response is empty.');
      }
      return builder.takeBytes();
    } finally {
      if (ownsClient) requestClient.close();
    }
  }

  static Future<Map<String, dynamic>> executeWorkflow({
    required Map<String, dynamic> graph,
    required String task,
    required List<String> outputNodeIds,
    required String requestId,
    required String conversationId,
    int timeoutSeconds = 900,
    http.Client? client,
    Map<String, String> Function()? headers,
  }) async {
    if (graph.isEmpty ||
        (task != 'image' && task != 'video') ||
        outputNodeIds.isEmpty ||
        outputNodeIds.length > 64 ||
        outputNodeIds.any((id) => id.isEmpty || id.length > 64) ||
        outputNodeIds.toSet().length != outputNodeIds.length ||
        requestId.trim().isEmpty ||
        requestId.length > 128 ||
        conversationId.trim().isEmpty ||
        conversationId.length > 128 ||
        timeoutSeconds < 1 ||
        timeoutSeconds > 1800) {
      throw ArgumentError('A bounded native workflow execution is required.');
    }
    if (outputNodeIds.any((id) => !graph.containsKey(id))) {
      throw ArgumentError(
        'Every selected output node ID must exist in the imported workflow graph.',
      );
    }
    final graphJson = jsonEncode(graph);
    if (utf8.encode(graphJson).length > maxWorkflowBytes) {
      throw ArgumentError('ComfyUI workflow graph exceeds the 16 MiB limit.');
    }

    final ownsClient = client == null;
    final requestClient = client ?? http.Client();
    try {
      late final http.Response response;
      try {
        response = await requestClient
            .post(
              _baseUri.resolve('/api/v1/comfyui-workflows/execute'),
              headers: {
                ...(headers ?? LocalBackendAuth.headers)(),
                'content-type': 'application/json',
              },
              body: jsonEncode({
                'task': task,
                'graph': graph,
                'output_node_ids': outputNodeIds,
                'request_id': requestId,
                'conversation_id': conversationId,
                'timeout_seconds': timeoutSeconds,
              }),
            )
            .timeout(Duration(seconds: timeoutSeconds + 30));
      } on TimeoutException catch (error) {
        throw ComfyUIWorkflowRetryableException('HTTP request timed out: $error');
      } on http.ClientException catch (error) {
        throw ComfyUIWorkflowRetryableException('HTTP transport failed: $error');
      } on SocketException catch (error) {
        throw ComfyUIWorkflowRetryableException('Socket transport failed: $error');
      }
      final decoded = jsonDecode(response.body);
      if (response.statusCode == 409 && decoded is Map<String, dynamic>) {
        final detail = decoded['detail'];
        if (detail is Map &&
            detail['code'] == 'DUPLICATE_COMFYUI_NATIVE_WORKFLOW_REQUEST') {
          throw const ComfyUIWorkflowRetryableException(
            'the original request is still running; retry the same request ID after it settles',
          );
        }
      }
      if ((response.statusCode != 200 && response.statusCode != 201) ||
          decoded is! Map<String, dynamic>) {
        final detail = decoded is Map ? decoded['detail'] : null;
        final code = detail is Map ? detail['code'] : null;
        throw StateError(
          'ComfyUI workflow execution failed: '
          '${code ?? 'HTTP_${response.statusCode}'}.',
        );
      }
      final assets = decoded['assets'];
      if (decoded['status'] != 'completed' ||
          decoded['task'] != task ||
          decoded['workflow_fingerprint'] is! String ||
          !_fingerprintPattern.hasMatch(
            decoded['workflow_fingerprint'] as String,
          ) ||
          assets is! List ||
          assets.isEmpty ||
          assets.length > 64) {
        throw const FormatException(
          'ComfyUI execution response does not match the Product contract.',
        );
      }
      final validatedAssets = <Map<String, dynamic>>[];
      final seenAssetIds = <String>{};
      for (final item in assets) {
        if (item is! Map<String, dynamic> ||
            item['asset'] is! Map ||
            item['output_node_id'] is! String ||
            !outputNodeIds.contains(item['output_node_id'])) {
          throw const FormatException(
            'ComfyUI execution returned an invalid output reference.',
          );
        }
        final asset = Map<String, dynamic>.from(item['asset'] as Map);
        final assetId = asset['asset_id'];
        final validId = task == 'image'
            ? assetId is String && _imageAssetPattern.hasMatch(assetId)
            : assetId is String && _videoAssetPattern.hasMatch(assetId);
        final validMediaType = task == 'image'
            ? const {
                'image/png',
                'image/jpeg',
                'image/webp',
              }.contains(asset['media_type'])
            : const {
                'video/mp4',
                'video/x-msvideo',
              }.contains(asset['media_type']);
        if (!validId ||
            !validMediaType ||
            asset['saved'] != false ||
            asset['purpose'] != 'generated') {
          throw const FormatException(
            'ComfyUI execution returned invalid transient asset metadata.',
          );
        }
        if (!seenAssetIds.add(assetId)) {
          throw const FormatException(
            'ComfyUI execution returned a duplicate transient asset reference.',
          );
        }
        validatedAssets.add({
          'asset': asset,
          'output_node_id': item['output_node_id'],
        });
      }
      return {
        'status': 'completed',
        'task': task,
        'workflow_fingerprint': decoded['workflow_fingerprint'],
        'request_id': requestId,
        'conversation_id': conversationId,
        'assets': validatedAssets,
        'saved': false,
      };
    } finally {
      if (ownsClient) requestClient.close();
    }
  }
}
