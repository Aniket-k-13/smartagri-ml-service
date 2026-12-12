import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import '../../../core/network/api_helpers.dart';
import '../../../core/theme/app_theme.dart';
import '../../../data/models/notification_model.dart';
import '../../../providers/notification_providers.dart';
import '../../../shared/widgets/app_back_button.dart';

/// GET /api/notifications/ (paginated) with mark-read / mark-all-read.
class NotificationsScreen extends ConsumerStatefulWidget {
  const NotificationsScreen({super.key});

  @override
  ConsumerState<NotificationsScreen> createState() =>
      _NotificationsScreenState();
}

class _NotificationsScreenState extends ConsumerState<NotificationsScreen> {
  final _scrollController = ScrollController();
  final List<AppNotification> _items = [];
  int _page = 1;
  bool _hasNext = false;
  bool _loading = true;
  bool _loadingMore = false;
  String? _error;

  @override
  void initState() {
    super.initState();
    _scrollController.addListener(_onScroll);
    _load(reset: true);
  }

  @override
  void dispose() {
    _scrollController.dispose();
    super.dispose();
  }

  void _onScroll() {
    if (_hasNext &&
        !_loadingMore &&
        !_loading &&
        _scrollController.position.pixels >=
            _scrollController.position.maxScrollExtent - 200) {
      _load(reset: false);
    }
  }

  Future<void> _load({required bool reset, bool showLoader = true}) async {
    final repo = ref.read(notificationRepositoryProvider);
    setState(() {
      if (reset) {
        _error = null;
        if (showLoader) _loading = true;
      } else {
        _loadingMore = true;
      }
    });
    try {
      final nextPage = reset ? 1 : _page + 1;
      final page = await repo.fetchPage(page: nextPage);
      if (!mounted) return;
      setState(() {
        if (reset) _items.clear();
        _items.addAll(page.results);
        _page = nextPage;
        _hasNext = page.hasNext;
      });
    } catch (e) {
      if (!mounted) return;
      final message = extractApiErrorMessage(e);
      if (_items.isEmpty) {
        setState(() => _error = message);
      } else {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text(message)));
      }
    } finally {
      if (mounted) {
        setState(() {
          _loading = false;
          _loadingMore = false;
        });
      }
    }
  }

  Future<void> _markRead(AppNotification item) async {
    if (item.isRead) return;
    _replace(item.id, item.copyWith(isRead: true)); // optimistic
    try {
      await ref.read(notificationRepositoryProvider).markRead(item.id);
      ref.invalidate(unreadNotificationCountProvider);
    } catch (e) {
      if (!mounted) return;
      _replace(item.id, item); // revert
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(extractApiErrorMessage(e))));
    }
  }

  Future<void> _markAllRead() async {
    try {
      await ref.read(notificationRepositoryProvider).markAllRead();
      if (!mounted) return;
      setState(() {
        for (var i = 0; i < _items.length; i++) {
          _items[i] = _items[i].copyWith(isRead: true);
        }
      });
      ref.invalidate(unreadNotificationCountProvider);
    } catch (e) {
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(SnackBar(content: Text(extractApiErrorMessage(e))));
    }
  }

  void _replace(int id, AppNotification updated) {
    final i = _items.indexWhere((n) => n.id == id);
    if (i == -1) return;
    setState(() => _items[i] = updated);
  }

  IconData _iconFor(String type) {
    switch (type) {
      case 'recommendation':
        return Icons.lightbulb_outline;
      case 'survey_reminder':
        return Icons.camera_alt_outlined;
      case 'system_alert':
        return Icons.warning_amber_rounded;
      case 'activity_reminder':
        return Icons.event_available_outlined;
      case 'progress':
        return Icons.trending_up;
      case 'encouragement':
        return Icons.emoji_events_outlined;
      case 'review':
        return Icons.verified_outlined;
      default:
        return Icons.notifications_none;
    }
  }

  @override
  Widget build(BuildContext context) {
    final hasUnread = _items.any((n) => !n.isRead);
    return Scaffold(
      appBar: AppBar(
        leading: const AppBackButton(),
        title: const Text('Notifications'),
        actions: [
          TextButton(
            onPressed: hasUnread ? _markAllRead : null,
            child: const Text('Mark all read'),
          ),
        ],
      ),
      body: _buildBody(),
    );
  }

  Widget _buildBody() {
    if (_loading) return const Center(child: CircularProgressIndicator());

    if (_error != null && _items.isEmpty) {
      return Center(
        child: Padding(
          padding: const EdgeInsets.all(24),
          child: Column(
            mainAxisSize: MainAxisSize.min,
            children: [
              Text(_error!,
                  textAlign: TextAlign.center,
                  style: const TextStyle(color: Colors.red, fontSize: 13)),
              const SizedBox(height: 12),
              OutlinedButton(
                onPressed: () => _load(reset: true),
                child: const Text('Try again'),
              ),
            ],
          ),
        ),
      );
    }

    if (_items.isEmpty) {
      return RefreshIndicator(
        onRefresh: () => _load(reset: true, showLoader: false),
        child: ListView(
          physics: const AlwaysScrollableScrollPhysics(),
          children: const [
            SizedBox(height: 140),
            Icon(Icons.notifications_off_outlined,
                size: 40, color: AppColors.textMuted),
            SizedBox(height: 12),
            Center(
              child: Text("You're all caught up",
                  style: TextStyle(fontSize: 14, color: AppColors.textMuted)),
            ),
          ],
        ),
      );
    }

    return RefreshIndicator(
      onRefresh: () => _load(reset: true, showLoader: false),
      child: ListView.separated(
        controller: _scrollController,
        physics: const AlwaysScrollableScrollPhysics(),
        itemCount: _items.length + (_loadingMore ? 1 : 0),
        separatorBuilder: (_, __) => const Divider(height: 1),
        itemBuilder: (context, index) {
          if (index >= _items.length) {
            return const Padding(
              padding: EdgeInsets.all(16),
              child: Center(child: CircularProgressIndicator(strokeWidth: 2)),
            );
          }
          final item = _items[index];
          return ListTile(
            onTap: () => _markRead(item),
            tileColor:
                item.isRead ? null : AppColors.forestMid.withOpacity(0.06),
            leading: CircleAvatar(
              backgroundColor: AppColors.forestMid.withOpacity(0.12),
              child: Icon(_iconFor(item.type),
                  color: AppColors.forestMid, size: 20),
            ),
            title: Text(
              item.title,
              style: TextStyle(
                fontSize: 14,
                fontWeight: item.isRead ? FontWeight.w400 : FontWeight.w600,
              ),
            ),
            subtitle: Column(
              crossAxisAlignment: CrossAxisAlignment.start,
              children: [
                const SizedBox(height: 2),
                Text(item.message,
                    style: const TextStyle(
                        fontSize: 12, color: AppColors.textMuted)),
                const SizedBox(height: 4),
                Text(
                  DateFormat('d MMM, h:mm a').format(item.createdAt.toLocal()),
                  style: const TextStyle(
                      fontSize: 11, color: AppColors.textMuted),
                ),
              ],
            ),
            trailing: item.isRead
                ? null
                : const Icon(Icons.circle, size: 10, color: AppColors.forestMid),
          );
        },
      ),
    );
  }
}
