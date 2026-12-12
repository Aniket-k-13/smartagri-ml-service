import 'dart:convert';
import 'dart:typed_data';

import 'package:dio/dio.dart';

import '../models/huggingface_prediction_model.dart';

/// Calls the public SmartAgri Hugging Face Gradio Space directly.
/// This repository intentionally does not use the app's Django ApiClient.
class HuggingFaceRepository {
  static const String _baseUrl =
      'https://aniketkhandare-smartagri-ml-backend.hf.space';

  final Dio _dio = Dio(
    BaseOptions(
      baseUrl: _baseUrl,
      connectTimeout: const Duration(seconds: 30),
      sendTimeout: const Duration(seconds: 120),
      receiveTimeout: const Duration(seconds: 240),
      headers: const {'Accept': 'application/json'},
    ),
  );

  /// Uploads the image to the Gradio Space's file endpoint, then invokes
  /// its /predict event and reads the returned SSE result.
  /// No plant image is posted to the Django backend by this method.
  Future<HuggingFacePrediction> predictImage({
    required Uint8List imageBytes,
    required String filename,
  }) async {
    if (imageBytes.isEmpty) {
      throw const HuggingFaceException('The selected image is empty.');
    }

    final remoteFilePath = await _uploadImage(imageBytes, filename);
    final eventId = await _startPrediction(remoteFilePath, filename);
    final outputs = await _readPrediction(eventId);
    return HuggingFacePrediction.fromGradioOutputs(outputs,
        baseUrl: _baseUrl);
  }

  Future<String> _uploadImage(Uint8List bytes, String filename) async {
    final form = FormData();
    form.files.add(
      MapEntry(
        'files',
        MultipartFile.fromBytes(
          bytes,
          filename: filename.isEmpty ? 'groundnut_leaf.jpg' : filename,
        ),
      ),
    );

    Response<dynamic> response;
    try {
      response = await _dio.post<dynamic>(
        '/gradio_api/upload',
        data: form,
        options: Options(
          contentType: 'multipart/form-data',
          receiveTimeout: const Duration(seconds: 120),
        ),
      );
    } on DioException catch (e) {
      // Support Spaces still exposing the older root /upload route.
      if (e.response?.statusCode != 404) rethrow;
      response = await _dio.post<dynamic>(
        '/upload',
        data: form,
        options: Options(
          contentType: 'multipart/form-data',
          receiveTimeout: const Duration(seconds: 120),
        ),
      );
    }

    final data = response.data;
    if (data is List && data.isNotEmpty && data.first is String) {
      return data.first as String;
    }
    if (data is Map && data['path'] is String) {
      return data['path'] as String;
    }
    throw const HuggingFaceException(
      'Hugging Face received the upload but returned an unexpected file response.',
    );
  }

  Future<String> _startPrediction(String remoteFilePath, String filename) async {
    final requestBody = {
      'data': [
        {
              'path': remoteFilePath,
              'orig_name': filename,
              'meta': {'_type': 'gradio.FileData'},
            },
      ],
    };

    Response<dynamic> response;
    try {
      response = await _dio.post<dynamic>(
        '/gradio_api/call/predict',
        data: requestBody,
        options: Options(contentType: Headers.jsonContentType),
      );
    } on DioException catch (e) {
      if (e.response?.statusCode != 404) rethrow;
      response = await _dio.post<dynamic>(
        '/call/predict',
        data: requestBody,
        options: Options(contentType: Headers.jsonContentType),
      );
    }

    final body = response.data;
    if (body is Map && body['event_id'] is String) {
      return body['event_id'] as String;
    }
    throw const HuggingFaceException(
      'Hugging Face did not return a prediction event ID.',
    );
  }

  Future<List<dynamic>> _readPrediction(String eventId) async {
    Response<ResponseBody> response;
    try {
      response = await _dio.get<ResponseBody>(
        '/gradio_api/call/predict/${Uri.encodeComponent(eventId)}',
        options: Options(responseType: ResponseType.stream),
      );
    } on DioException catch (e) {
      if (e.response?.statusCode != 404) rethrow;
      response = await _dio.get<ResponseBody>(
        '/call/predict/${Uri.encodeComponent(eventId)}',
        options: Options(responseType: ResponseType.stream),
      );
    }

    final stream = response.data?.stream;
    if (stream == null) {
      throw const HuggingFaceException('No prediction stream was returned.');
    }

    final sseText = await stream.map((chunk) => utf8.decode(chunk)).join();
    String? eventName;
    final dataLines = <String>[];
    for (final line in const LineSplitter().convert(sseText)) {
      if (line.startsWith('event:')) {
        eventName = line.substring(6).trim();
      } else if (line.startsWith('data:')) {
        dataLines.add(line.substring(5).trim());
      }
    }

    if (eventName == 'error') {
      final message = dataLines.isEmpty ? 'The model returned an error.' : dataLines.last;
      throw HuggingFaceException('Hugging Face prediction failed: $message');
    }
    if (dataLines.isEmpty) {
      throw const HuggingFaceException('The model returned no prediction data.');
    }

    // The completed SSE event contains a JSON array with the 3 outputs.
    dynamic decoded;
    try {
      decoded = jsonDecode(dataLines.last);
    } on FormatException {
      throw const HuggingFaceException('Could not read the model response.');
    }
    if (decoded is List) return decoded;
    if (decoded is Map && decoded['data'] is List) {
      return decoded['data'] as List<dynamic>;
    }
    throw const HuggingFaceException(
      'The Hugging Face response did not contain the expected outputs.',
    );
  }
}

class HuggingFaceException implements Exception {
  final String message;
  const HuggingFaceException(this.message);
  @override
  String toString() => message;
}
