/// Matches apps/notifications/serializers.py::NotificationSerializer.
/// notification_type is one of: recommendation, survey_reminder,
/// system_alert, general.
class AppNotification {
  final int id;
  final String type;
  final String title;
  final String message;
  final int? relatedCropPlanId;
  final int? relatedSurveySubmissionId;
  final bool isRead;
  final DateTime? readAt;
  final DateTime createdAt;

  const AppNotification({
    required this.id,
    required this.type,
    required this.title,
    required this.message,
    required this.relatedCropPlanId,
    required this.relatedSurveySubmissionId,
    required this.isRead,
    required this.readAt,
    required this.createdAt,
  });

  factory AppNotification.fromJson(Map<String, dynamic> json) => AppNotification(
        id: json['id'] as int,
        type: json['notification_type'] as String? ?? 'general',
        title: json['title'] as String? ?? '',
        message: json['message'] as String? ?? '',
        relatedCropPlanId: json['related_crop_plan'] as int?,
        relatedSurveySubmissionId: json['related_survey_submission'] as int?,
        isRead: json['is_read'] as bool? ?? false,
        readAt: json['read_at'] != null
            ? DateTime.tryParse(json['read_at'] as String)
            : null,
        createdAt: DateTime.parse(json['created_at'] as String),
      );

  AppNotification copyWith({bool? isRead, DateTime? readAt}) => AppNotification(
        id: id,
        type: type,
        title: title,
        message: message,
        relatedCropPlanId: relatedCropPlanId,
        relatedSurveySubmissionId: relatedSurveySubmissionId,
        isRead: isRead ?? this.isRead,
        readAt: readAt ?? this.readAt,
        createdAt: createdAt,
      );
}

/// One page of GET /api/notifications/ (DRF PageNumberPagination, size 20).
class NotificationPage {
  final int count;
  final bool hasNext;
  final List<AppNotification> results;

  const NotificationPage({
    required this.count,
    required this.hasNext,
    required this.results,
  });
}
