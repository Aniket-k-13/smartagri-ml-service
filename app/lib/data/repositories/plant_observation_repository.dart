
import 'dart:convert';
import 'dart:io';
import 'package:path_provider/path_provider.dart';
import '../models/plant_observation_model.dart';

class PlantObservationRepository {
  Future<File> saveImage(File source) async {
    try {
      final dir = await getApplicationDocumentsDirectory();
      final imagesDir = Directory('${dir.path}/plant_observations');
      if (!await imagesDir.exists()) {
        await imagesDir.create(recursive: true);
      }
      final filename =
          'plant_${DateTime.now().millisecondsSinceEpoch}${_extension(source.path)}';
      return await source.copy('${imagesDir.path}/$filename');
    } catch (_) {
      // Fallback: If desktop platform channel isn't registered or fails, use the original image file directly
      return source;
    }
  }

  Future<File?> saveMetadata(PlantObservation observation) async {
    try {
      final dir = await getApplicationDocumentsDirectory();
      final metadataDir = Directory('${dir.path}/plant_observations');
      if (!await metadataDir.exists()) {
        await metadataDir.create(recursive: true);
      }
      final file = File(
        '${metadataDir.path}/plant_${observation.capturedAt.millisecondsSinceEpoch}.json',
      );
      return await file.writeAsString(
        const JsonEncoder.withIndent('  ').convert(observation.toJson()),
      );
    } catch (_) {
      // If saving local JSON fails, fail silently so backend upload continues uninterrupted
      return null;
    }
  }

  Future<List<PlantObservation>> fetchObservations() async {
    try {
      final dir = await getApplicationDocumentsDirectory();
      final metadataDir = Directory('${dir.path}/plant_observations');
      if (!await metadataDir.exists()) {
        return [];
      }
      final entities = await metadataDir.list().toList();
      final list = <PlantObservation>[];
      for (final entity in entities) {
        if (entity is File && entity.path.endsWith('.json')) {
          try {
            final content = await entity.readAsString();
            final json = jsonDecode(content) as Map<String, dynamic>;
            list.add(PlantObservation.fromJson(json));
          } catch (_) {}
        }
      }
      list.sort((a, b) => b.capturedAt.compareTo(a.capturedAt));
      return list;
    } catch (_) {
      return [];
    }
  }

  String _extension(String path) {
    final i = path.lastIndexOf('.');
    return i == -1 ? '.jpg' : path.substring(i);
  }
}
