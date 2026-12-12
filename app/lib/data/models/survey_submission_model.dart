import 'ml_prediction_model.dart';

/// One of the farmer's own submissions, from GET /api/survey/my-submissions/
/// (backend change required). Includes the ML result and the supervisor's
/// review so the farmer can follow: photo -> ML -> supervisor recommendation.
class MySubmission {
  final int id;
  final int cropPlanId;
  final String cropName;
  final String stageName;
  final DateTime submittedAt;
  final String? imageUrl;
  final String reviewStatus; // submitted | under_review | reviewed | rejected
  final String officerNotes;
  final DateTime? reviewedAt;
  final MlPrediction? mlPrediction;

  const MySubmission({
    required this.id,
    required this.cropPlanId,
    required this.cropName,
    required this.stageName,
    required this.submittedAt,
    required this.imageUrl,
    required this.reviewStatus,
    required this.officerNotes,
    required this.reviewedAt,
    required this.mlPrediction,
  });

  bool get isReviewed => reviewStatus == 'reviewed';

  String get reviewLabel {
    switch (reviewStatus) {
      case 'reviewed':
        return 'Supervisor reviewed';
      case 'under_review':
        return 'Supervisor is reviewing';
      case 'rejected':
        return 'Needs a new photo';
      default:
        return 'Waiting for supervisor';
    }
  }

  factory MySubmission.fromJson(Map<String, dynamic> json) {
    final crop = json['crop'] as Map<String, dynamic>?;
    final stage = json['stage'] as Map<String, dynamic>?;
    final ml = json['latest_ml_prediction'] as Map<String, dynamic>?;
    return MySubmission(
      id: json['id'] as int,
      cropPlanId: json['crop_plan_id'] as int? ?? 0,
      cropName: crop?['name'] as String? ?? '',
      stageName: stage?['name'] as String? ?? '',
      submittedAt: DateTime.parse(json['submitted_at'] as String),
      imageUrl: json['image_url'] as String?,
      reviewStatus: json['officer_review_status'] as String? ?? 'submitted',
      officerNotes: json['officer_notes'] as String? ?? '',
      reviewedAt: json['reviewed_at'] != null
          ? DateTime.tryParse(json['reviewed_at'] as String)
          : null,
      mlPrediction: ml != null ? MlPrediction.fromJson(ml) : null,
    );
  }
}
