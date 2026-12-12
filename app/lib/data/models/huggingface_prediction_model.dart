class HuggingFaceClassProbability {
  final String label;
  final double confidence;

  const HuggingFaceClassProbability({
    required this.label,
    required this.confidence,
  });

  factory HuggingFaceClassProbability.fromJson(Map<String, dynamic> json) =>
      HuggingFaceClassProbability(
        label: json['label']?.toString() ?? 'Unknown',
        confidence: _asDouble(json['confidence']) ?? 0,
      );
}

class HuggingFacePrediction {
  final String predictionText;
  final String predictedLabel;
  final List<HuggingFaceClassProbability> probabilities;
  final String? heatmapUrl;

  const HuggingFacePrediction({
    required this.predictionText,
    required this.predictedLabel,
    required this.probabilities,
    required this.heatmapUrl,
  });

  double? get topConfidence =>
      probabilities.isEmpty ? null : probabilities.first.confidence;

  factory HuggingFacePrediction.fromGradioOutputs(
    List<dynamic> outputs, {
    required String baseUrl,
  }) {
    if (outputs.length < 2) {
      throw const FormatException('The model returned fewer than 2 outputs.');
    }

    final predictionText = outputs[0]?.toString() ?? '';
    final labelOutput = outputs[1];
    var label = '';
    final probabilities = <HuggingFaceClassProbability>[];

    if (labelOutput is Map) {
      label = labelOutput['label']?.toString() ?? '';
      final raw = labelOutput['confidences'];
      if (raw is List) {
        for (final item in raw) {
          if (item is Map) {
            probabilities.add(
              HuggingFaceClassProbability.fromJson(
                Map<String, dynamic>.from(item),
              ),
            );
          }
        }
      }
    } else if (labelOutput != null) {
      label = labelOutput.toString();
    }
    probabilities.sort((a, b) => b.confidence.compareTo(a.confidence));

    final heatmap = outputs.length > 2 ? outputs[2] : null;
    final heatmapUrl = _resolveHeatmapUrl(heatmap, baseUrl);
    if (predictionText.isEmpty && label.isEmpty) {
      throw const FormatException('The model did not return a class label.');
    }

    return HuggingFacePrediction(
      predictionText: predictionText,
      predictedLabel: label.isNotEmpty ? label : predictionText,
      probabilities: probabilities,
      heatmapUrl: heatmapUrl,
    );
  }
}

String? _resolveHeatmapUrl(dynamic value, String baseUrl) {
  if (value == null) return null;
  String? url;
  String? path;
  if (value is String) {
    if (value.startsWith('http://') || value.startsWith('https://')) {
      return value;
    }
    path = value;
  } else if (value is Map) {
    final rawUrl = value['url'];
    if (rawUrl is String && rawUrl.isNotEmpty) url = rawUrl;
    final rawPath = value['path'];
    if (rawPath is String && rawPath.isNotEmpty) path = rawPath;
  }
  if (url != null) {
    if (url.startsWith('http://') || url.startsWith('https://')) return url;
    return '$baseUrl${url.startsWith('/') ? '' : '/'}$url';
  }
  if (path == null || path.isEmpty) return null;
  return '$baseUrl/gradio_api/file=${Uri.encodeFull(path)}';
}

double? _asDouble(dynamic value) {
  if (value is num) return value.toDouble();
  if (value is String) return double.tryParse(value);
  return null;
}
