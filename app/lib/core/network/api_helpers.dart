import 'package:dio/dio.dart';

/// Turns any error into a message a farmer can read.
///
/// The backend returns THREE different error shapes, depending on the view:
///   1. project envelope : {"success": false, "error": {"message", "details"}}
///   2. DRF detail       : {"detail": "No active account found ..."}   (login 401)
///   3. DRF field errors : {"email": ["user with this email already exists."]}
/// Dio throws a DioException for every 4xx/5xx, so without this the UI only
/// ever sees "Http status error [400]".
String extractApiErrorMessage(Object error) {
  if (error is! DioException) return error.toString();

  final data = error.response?.data;
  final status = error.response?.statusCode;

  final fromBody = _messageFromBody(data);
  if (fromBody != null && fromBody.isNotEmpty) return fromBody;

  // An HTML body usually means Django rejected the Host header
  // (DJANGO_ALLOWED_HOSTS) before reaching any API code.
  if (data is String && (data.contains('<html') || data.contains('DisallowedHost'))) {
    return "The server rejected this request. If you're using a tunnel URL, "
        "ask the backend owner to add it to DJANGO_ALLOWED_HOSTS.";
  }

  switch (error.type) {
    case DioExceptionType.connectionError:
    case DioExceptionType.connectionTimeout:
      return "Can't reach the server. The backend URL may be down or changed.";
    case DioExceptionType.receiveTimeout:
    case DioExceptionType.sendTimeout:
      return 'The server is taking too long to respond. Try again.';
    default:
      break;
  }

  if (status != null) return _statusFallback(status);
  return 'Network error: ${error.message ?? error.type.name}';
}

String? _messageFromBody(dynamic data) {
  if (data is! Map) return null;

  final err = data['error'];
  if (err is Map) {
    final message = err['message']?.toString();
    final details = _flattenErrors(err['details']);
    final generic = message == null ||
        message.isEmpty ||
        message == 'Validation failed.' ||
        message == 'Request failed.';
    if (generic && details != null) return details;
    return message;
  }

  final detail = data['detail'];
  if (detail != null) return detail.toString();

  return _flattenErrors(data);
}

String? _flattenErrors(dynamic node) {
  if (node == null) return null;
  if (node is String) return node;
  if (node is List) {
    final parts = node.map((e) => e.toString()).where((e) => e.isNotEmpty);
    return parts.isEmpty ? null : parts.join(' ');
  }
  if (node is Map) {
    final lines = <String>[];
    node.forEach((key, value) {
      final text = _flattenErrors(value);
      if (text == null || text.isEmpty) return;
      final k = key.toString();
      if (k == 'non_field_errors' || k == 'detail') {
        lines.add(text);
      } else {
        final label = k.replaceAll('_', ' ');
        lines.add(label.isEmpty
            ? text
            : '${label[0].toUpperCase()}${label.substring(1)}: $text');
      }
    });
    return lines.isEmpty ? null : lines.join('\n');
  }
  return node.toString();
}

String _statusFallback(int status) {
  if (status == 401) return 'Incorrect credentials, or your session has expired.';
  if (status == 403) return "You don't have permission to do that.";
  if (status == 404) return 'That item was not found.';
  if (status == 413) return 'The file is too large.';
  if (status >= 500) return 'The server had a problem. Please try again shortly.';
  return 'Request failed ($status).';
}
