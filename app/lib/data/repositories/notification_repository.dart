import '../../core/network/api_client.dart';
import '../../core/network/api_endpoints.dart';
import '../../core/network/api_envelope.dart';
import '../models/notification_model.dart';

class NotificationRepository {
  final _dio = ApiClient.instance.dio;

  /// GET /api/notifications/?page=N[&is_read=true|false]
  /// Unlike crops/plans, this endpoint IS paginated, so `data` is
  /// {count, next, previous, results:[...]} rather than a bare list.
  Future<NotificationPage> fetchPage({int page = 1, bool? isRead}) async {
    final res = await _dio.get(
      ApiEndpoints.notifications,
      queryParameters: {
        'page': page,
        if (isRead != null) 'is_read': isRead,
      },
    );
    final data = ApiEnvelope.unwrap(res.data as Map<String, dynamic>);

    // Tolerate a bare list in case pagination is ever switched off.
    if (data is List) {
      return NotificationPage(
        count: data.length,
        hasNext: false,
        results: data
            .map((e) => AppNotification.fromJson(e as Map<String, dynamic>))
            .toList(),
      );
    }

    final map = data as Map<String, dynamic>;
    return NotificationPage(
      count: map['count'] as int? ?? 0,
      hasNext: map['next'] != null,
      results: (map['results'] as List<dynamic>? ?? [])
          .map((e) => AppNotification.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }

  /// The API has no dedicated unread-count endpoint, but the paginated
  /// response's `count` for ?is_read=false is exactly that.
  Future<int> fetchUnreadCount() async => (await fetchPage(isRead: false)).count;

  /// PATCH /api/notifications/{id}/read/ (no body).
  Future<AppNotification> markRead(int id) async {
    final res = await _dio.patch(ApiEndpoints.notificationRead(id));
    final data = ApiEnvelope.unwrap(res.data as Map<String, dynamic>) as Map<String, dynamic>;
    return AppNotification.fromJson(data);
  }

  /// PATCH /api/notifications/read-all/ -> {"marked_read": <n>}
  Future<int> markAllRead() async {
    final res = await _dio.patch(ApiEndpoints.notificationsReadAll);
    final data = ApiEnvelope.unwrap(res.data as Map<String, dynamic>) as Map<String, dynamic>;
    return data['marked_read'] as int? ?? 0;
  }
}
