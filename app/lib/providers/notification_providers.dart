import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../data/repositories/notification_repository.dart';

final notificationRepositoryProvider =
    Provider((ref) => NotificationRepository());

/// Drives the unread badge on Home's bell. autoDispose so it re-fetches
/// whenever Home is shown again; invalidate it after reading notifications.
final unreadNotificationCountProvider = FutureProvider.autoDispose<int>((ref) {
  return ref.read(notificationRepositoryProvider).fetchUnreadCount();
});
