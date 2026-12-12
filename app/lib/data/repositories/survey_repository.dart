import 'dart:convert';
import 'package:dio/dio.dart';
import 'package:http_parser/http_parser.dart';
import '../../core/network/api_client.dart';
import '../../core/network/api_endpoints.dart';
import '../../core/network/api_envelope.dart';
import '../models/ml_prediction_model.dart';
import '../models/survey_submission_model.dart';

class SurveyRepository {
  final _dio = ApiClient.instance.dio;

  MediaType _getContentType(String name) {
    final lower = name.toLowerCase();
    if (lower.endsWith('.png')) {
      return MediaType('image', 'png');
    }
    return MediaType('image', 'jpeg');
  }

  /// POST /api/survey/upload/ (multipart). Field names must match
  /// apps/surveys/serializers.py::SurveyUploadSerializer exactly:
  /// crop_plan_id, stage_id (optional), image, gps_lat, gps_lng.
  /// Response is nested: {"submission": {...}, "ml_prediction": {...}}
  /// under the standard envelope — always check
  /// result.mlPrediction.status before trusting the prediction fields,
  /// since the submission is saved even when the ML call fails.
  Future<SurveyUploadResult> uploadSurveyPhoto({
    required int cropPlanId,
    int? stageId,
    required String imagePath,
    List<int>? imageBytes,
    String? filename,
    required double lat,
    required double lng,
    // Free-form details (plant type, soil, weather, fertilizer...). Sent as a
    // JSON string. The backend's SurveySubmission.answers column exists, but
    // the upload serializer ignores unknown fields until it is patched to
    // accept `answers` (see backend_answers_patch.diff) -- harmless until then.
    Map<String, dynamic>? answers,
  }) async {
    final name = filename ?? imagePath;
    final mediaType = _getContentType(name);

    final MultipartFile multipartFile;
    if (imageBytes != null && imageBytes.isNotEmpty) {
      multipartFile = MultipartFile.fromBytes(
        imageBytes,
        filename: filename ?? 'plant_${DateTime.now().millisecondsSinceEpoch}.jpg',
        contentType: mediaType,
      );
    } else {
      multipartFile = await MultipartFile.fromFile(
        imagePath,
        filename: filename,
        contentType: mediaType,
      );
    }

    final formData = FormData.fromMap({
      'crop_plan_id': cropPlanId,
      if (stageId != null) 'stage_id': stageId,
      'gps_lat': double.parse(lat.toStringAsFixed(6)),
      'gps_lng': double.parse(lng.toStringAsFixed(6)),
      'image': multipartFile,
      if (answers != null && answers.isNotEmpty) 'answers': jsonEncode(answers),
    });

    final res = await _dio.post(ApiEndpoints.surveyUpload, data: formData);
    final data = ApiEnvelope.unwrap(res.data as Map<String, dynamic>) as Map<String, dynamic>;
    return SurveyUploadResult.fromJson(data);
  }

  /// GET /api/survey/my-submissions/ — the farmer's own scans with ML result
  /// and supervisor review. Returns an empty list if the backend does not
  /// have this endpoint yet (404/403), so the UI falls back to local history.
  Future<List<MySubmission>> fetchMySubmissions() async {
    try {
      final res = await _dio.get(ApiEndpoints.mySubmissions);
      var data = ApiEnvelope.unwrap(res.data as Map<String, dynamic>);
      if (data is Map && data['results'] is List) data = data['results'];
      return (data as List<dynamic>)
          .map((e) => MySubmission.fromJson(e as Map<String, dynamic>))
          .toList();
    } on DioException catch (e) {
      final code = e.response?.statusCode;
      if (code == 404 || code == 403) return [];
      rethrow;
    }
  }
}
