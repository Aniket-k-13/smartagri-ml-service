import 'dart:io';
import '../../../shared/widgets/app_back_button.dart';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:dio/dio.dart';
import 'package:geolocator/geolocator.dart';
import 'package:image_picker/image_picker.dart';
import '../../../core/theme/app_theme.dart';
import '../../../data/repositories/huggingface_repository.dart';
import '../../../data/repositories/crop_repository.dart';
import '../../../data/repositories/plant_observation_repository.dart';
import '../../../data/models/huggingface_prediction_model.dart';
import '../../../data/models/crop_model.dart';
import '../../../data/models/plant_observation_model.dart';
import '../../../shared/widgets/recommended_products_panel.dart';
import 'plant_camera_screen.dart';

class UploadScreen extends StatefulWidget {
  final int cropPlanId;
  final int cropId;
  final DateTime sowingDate;
  final int? stageId;

  const UploadScreen({
    super.key,
    required this.cropPlanId,
    required this.cropId,
    required this.sowingDate,
    this.stageId,
  });

  @override
  State<UploadScreen> createState() => _UploadScreenState();
}

class _UploadScreenState extends State<UploadScreen> {
  final _huggingFaceRepo = HuggingFaceRepository();
  final _cropRepo = CropRepository();
  final _observationRepo = PlantObservationRepository();
  final _picker = ImagePicker();

  bool _uploading = false;
  HuggingFacePrediction? _result;
  List<StageProduct> _stageProducts = [];
  String? _error;
  String? _savedPath;
  Uint8List? _imageBytes;
  String? _imageName;

  Future<void> _takePlantPhoto() async {
    setState(() => _error = null);
    final path = await Navigator.of(context).push<String>(
      MaterialPageRoute(builder: (_) => const PlantCameraScreen()),
    );
    if (!mounted || path == null) return;
    setState(() {
      _savedPath = path;
      _imageBytes = null;
      _imageName = path.split(Platform.pathSeparator).last;
    });
    await _showMetadataForm(path);
  }

  Future<void> _pickPlantImage() async {
    setState(() => _error = null);
    try {
      final pickedFile = await _picker.pickImage(
        source: ImageSource.gallery,
        imageQuality: 90,
      );
      if (pickedFile == null || !mounted) return;

      final bytes = await pickedFile.readAsBytes();

      if (kIsWeb) {
        setState(() {
          _savedPath = pickedFile.name;
          _imageBytes = bytes;
          _imageName = pickedFile.name;
        });
        await _showMetadataForm(pickedFile.name);
      } else {
        final saved = await _observationRepo.saveImage(File(pickedFile.path));
        setState(() {
          _savedPath = saved.path;
          _imageBytes = bytes;
          _imageName = pickedFile.name;
        });
        await _showMetadataForm(saved.path);
      }
    } catch (e) {
      if (mounted) {
        setState(() => _error = 'Failed to pick image: $e');
      }
    }
  }

  Future<void> _showMetadataForm(String imagePath) async {
    final plant = TextEditingController();
    final soilCondition = TextEditingController();
    final temperature = TextEditingController();
    final fertilizer = TextEditingController();
    String soilType = 'Loamy';
    String weather = 'Sunny';
    DateTime plantedOn = DateTime.now();

    final result = await showModalBottomSheet<PlantObservation>(
      context: context,
      isScrollControlled: true,
      builder: (sheetContext) {
        return StatefulBuilder(
          builder: (context, setSheetState) {
            return Padding(
              padding: EdgeInsets.only(
                left: 16, right: 16, top: 16,
                bottom: MediaQuery.of(context).viewInsets.bottom + 16,
              ),
              child: SingleChildScrollView(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.stretch,
                  children: [
                    const Text(
                      'Plant information',
                      style: TextStyle(fontSize: 20, fontWeight: FontWeight.w700),
                    ),
                    const SizedBox(height: 12),
                    TextField(
                      controller: plant,
                      decoration: const InputDecoration(
                        labelText: 'What kind of plant is it?',
                        hintText: 'e.g. Soybean',
                      ),
                    ),
                    const SizedBox(height: 10),
                    ListTile(
                      contentPadding: EdgeInsets.zero,
                      title: const Text('When was it planted?'),
                      subtitle: Text(
                        '${plantedOn.day}/${plantedOn.month}/${plantedOn.year}',
                      ),
                      trailing: const Icon(Icons.calendar_today_outlined),
                      onTap: () async {
                        final picked = await showDatePicker(
                          context: context,
                          firstDate: DateTime(2000),
                          lastDate: DateTime.now(),
                          initialDate: plantedOn,
                        );
                        if (picked != null) {
                          setSheetState(() => plantedOn = picked);
                        }
                      },
                    ),
                    DropdownButtonFormField<String>(
                      value: soilType,
                      decoration: const InputDecoration(labelText: 'Soil type'),
                      items: const ['Loamy', 'Clay', 'Sandy', 'Silty', 'Black soil', 'Other']
                          .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                          .toList(),
                      onChanged: (v) => setSheetState(() => soilType = v ?? soilType),
                    ),
                    TextField(
                      controller: soilCondition,
                      decoration: const InputDecoration(
                        labelText: 'Soil condition',
                        hintText: 'e.g. moist, dry, waterlogged',
                      ),
                    ),
                    TextField(
                      controller: temperature,
                      keyboardType: TextInputType.number,
                      decoration: const InputDecoration(
                        labelText: 'Temperature',
                        hintText: 'e.g. 28 °C',
                      ),
                    ),
                    DropdownButtonFormField<String>(
                      value: weather,
                      decoration: const InputDecoration(labelText: 'Current weather'),
                      items: const ['Sunny', 'Cloudy', 'Rainy', 'Windy', 'Humid', 'Other']
                          .map((v) => DropdownMenuItem(value: v, child: Text(v)))
                          .toList(),
                      onChanged: (v) => setSheetState(() => weather = v ?? weather),
                    ),
                    TextField(
                      controller: fertilizer,
                      decoration: const InputDecoration(
                        labelText: 'Fertilizer used',
                        hintText: 'e.g. Urea, NPK, none',
                      ),
                    ),
                    const SizedBox(height: 16),
                    FilledButton(
                      onPressed: plant.text.trim().isEmpty
                          ? null
                          : () async {
                              final observation = PlantObservation(
                                imagePath: imagePath,
                                plantType: plant.text.trim(),
                                plantedOn: plantedOn,
                                soilType: soilType,
                                soilCondition: soilCondition.text.trim(),
                                temperature: temperature.text.trim(),
                                weatherCondition: weather,
                                fertilizerUsed: fertilizer.text.trim(),
                                latitude: null,
                                longitude: null,
                                capturedAt: DateTime.now(),
                              );
                              Navigator.of(sheetContext).pop(observation);
                            },
                      child: const Text('Save details & analyze image'),
                    ),
                  ],
                ),
              ),
            );
          },
        );
      },
    );

    if (!mounted || result == null) return;
    await _uploadObservation(result);
  }

  Future<void> _uploadObservation(PlantObservation observation) async {
    setState(() {
      _uploading = true;
      _error = null;
      _result = null;
      _stageProducts = [];
    });

    try {
      double? lat;
      double? lng;
      try {
        LocationPermission permission = await Geolocator.checkPermission();
        if (permission == LocationPermission.denied) {
          permission = await Geolocator.requestPermission();
        }
        if (permission == LocationPermission.always ||
            permission == LocationPermission.whileInUse) {
          final position = await Geolocator.getCurrentPosition(
            desiredAccuracy: LocationAccuracy.medium,
            timeLimit: const Duration(seconds: 4),
          );
          lat = double.parse(position.latitude.toStringAsFixed(6));
          lng = double.parse(position.longitude.toStringAsFixed(6));
        }
      } catch (_) {
        // Location is optional and is not sent to the Hugging Face model.
      }

      final enriched = PlantObservation(
        imagePath: observation.imagePath,
        plantType: observation.plantType,
        plantedOn: observation.plantedOn,
        soilType: observation.soilType,
        soilCondition: observation.soilCondition,
        temperature: observation.temperature,
        weatherCondition: observation.weatherCondition,
        fertilizerUsed: observation.fertilizerUsed,
        latitude: lat,
        longitude: lng,
        capturedAt: observation.capturedAt,
      );

      // Metadata and the original photo stay on this device. Fetching the
      // crop schedule uses the Django read API, but the image bytes are never
      // sent to Django or to the backend survey-upload endpoint.
      await _observationRepo.saveMetadata(enriched);

      // Camera-captured images have a local path but no cached Uint8List;
      // read the local file here and send its bytes straight to Hugging Face.
      // This is the primary operation and does not call the Django upload API.
      final imageBytes = _imageBytes ?? await File(observation.imagePath).readAsBytes();
      final modelResult = await _huggingFaceRepo.predictImage(
        imageBytes: imageBytes,
        filename: _imageName ?? 'groundnut_leaf_${DateTime.now().millisecondsSinceEpoch}.jpg',
      );

      // Optional read-only lookup after inference to show the crop-stage
      // product panel. It is not needed for model execution and is time-limited.
      List<CropStage> stages = [];
      try {
        stages = await _cropRepo.fetchCropPlan(
          cropId: widget.cropId,
          sowingDate: widget.sowingDate,
        ).timeout(const Duration(seconds: 4));
      } catch (_) {
        stages = [];
      }

      int? effectiveStageId = widget.stageId;
      if (effectiveStageId == null && stages.isNotEmpty) {
        final daysElapsed = DateTime.now().difference(widget.sowingDate).inDays;
        final inRange = stages.where(
          (stage) => daysElapsed >= stage.dayStart && daysElapsed <= stage.dayEnd,
        );
        if (inRange.isNotEmpty) {
          effectiveStageId = inRange.first.id;
        } else {
          final preceding = stages.where((stage) => stage.dayStart <= daysElapsed).toList();
          effectiveStageId = preceding.isNotEmpty ? preceding.last.id : stages.first.id;
        }
      }

      final matchingStage = stages.where((stage) => stage.id == effectiveStageId);
      final products = matchingStage.isNotEmpty
          ? matchingStage.first.products
          : <StageProduct>[];

      // Save the prediction text in the app's local observation record only.
      // No photo or prediction is posted to Django by this survey flow.
      final completedObservation = PlantObservation(
        imagePath: enriched.imagePath,
        plantType: enriched.plantType,
        plantedOn: enriched.plantedOn,
        soilType: enriched.soilType,
        soilCondition: enriched.soilCondition,
        temperature: enriched.temperature,
        weatherCondition: enriched.weatherCondition,
        fertilizerUsed: enriched.fertilizerUsed,
        latitude: enriched.latitude,
        longitude: enriched.longitude,
        capturedAt: enriched.capturedAt,
        healthStatus: modelResult.predictedLabel,
      );
      await _observationRepo.saveMetadata(completedObservation);

      if (!mounted) return;
      setState(() {
        _result = modelResult;
        _stageProducts = products;
      });
    } on DioException catch (e) {
      if (mounted) {
        final data = e.response?.data;
        if (data is Map<String, dynamic> && data['error'] != null) {
          final err = data['error'] as Map<String, dynamic>;
          final msg = err['message'] ?? 'Upload failed';
          final details = err['details'];
          setState(() => _error = 'Hugging Face request failed: $msg ${details != null ? details.toString() : ""}');
        } else {
          setState(() => _error = 'Hugging Face request failed: ${e.message}');
        }
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _uploading = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    return Scaffold(
      appBar: AppBar(
        leading: const AppBackButton(),
        title: const Text('Plant survey'),
      ),
      body: SingleChildScrollView(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            if (_imageBytes != null)
              ClipRRect(
                borderRadius: BorderRadius.circular(16),
                child: Image.memory(
                  _imageBytes!,
                  height: 230,
                  fit: BoxFit.cover,
                ),
              )
            else if (_savedPath != null && !kIsWeb)
              ClipRRect(
                borderRadius: BorderRadius.circular(16),
                child: Image.file(
                  File(_savedPath!),
                  height: 230,
                  fit: BoxFit.cover,
                ),
              ),
            const SizedBox(height: 16),
            Row(
              children: [
                Expanded(
                  child: FilledButton.icon(
                    style: FilledButton.styleFrom(
                      backgroundColor: AppColors.forestMid,
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    onPressed: _uploading ? null : _pickPlantImage,
                    icon: const Icon(Icons.file_upload_outlined),
                    label: Text(_uploading ? 'Sending to AI...' : 'Upload Image'),
                  ),
                ),
                const SizedBox(width: 12),
                Expanded(
                  child: OutlinedButton.icon(
                    style: OutlinedButton.styleFrom(
                      foregroundColor: AppColors.forestMid,
                      side: const BorderSide(color: AppColors.forestMid),
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(
                        borderRadius: BorderRadius.circular(12),
                      ),
                    ),
                    onPressed: _uploading ? null : _takePlantPhoto,
                    icon: const Icon(Icons.camera_alt_outlined),
                    label: const Text('Live Camera'),
                  ),
                ),
              ],
            ),
            const SizedBox(height: 8),
            const Text(
              'Select a groundnut/peanut leaf image. It is sent directly to Hugging Face, not to Django.',
              textAlign: TextAlign.center,
              style: TextStyle(fontSize: 12, color: Colors.grey),
            ),
            if (_uploading) ...[
              const SizedBox(height: 16),
              const LinearProgressIndicator(),
              const SizedBox(height: 8),
              const Text(
                'Uploading image directly to Hugging Face and waiting for the prediction...',
                textAlign: TextAlign.center,
                style: TextStyle(fontSize: 12, color: AppColors.textMuted),
              ),
            ],
            if (_error != null) ...[
              const SizedBox(height: 16),
              Text(_error!, style: const TextStyle(color: Colors.red)),
            ],
            if (_result != null) ...[
              const SizedBox(height: 16),
              _buildResultCard(_result!),
              const SizedBox(height: 8),
              Container(
                padding: const EdgeInsets.all(12),
                decoration: BoxDecoration(
                  color: AppColors.limeAccent.withOpacity(0.35),
                  borderRadius: BorderRadius.circular(12),
                ),
                child: Row(children: const [
                  Icon(Icons.support_agent, size: 20),
                  SizedBox(width: 10),
                  Expanded(
                    child: Text(
                      'Your image was sent directly from this phone to the Hugging Face model. '
                      'The photo and prediction were saved locally on this device, not uploaded to Django.',
                      style: TextStyle(fontSize: 12.5),
                    ),
                  ),
                ]),
              ),
              if (_stageProducts.isNotEmpty) ...[
                const SizedBox(height: 20),
                RecommendedProductsPanel(
                  products: _stageProducts,
                  
                ),
              ],
            ],
          ],
        ),
      ),
    );
  }

  Widget _buildResultCard(HuggingFacePrediction prediction) {
    return Card(
      child: Padding(
        padding: const EdgeInsets.all(16),
        child: Column(
          crossAxisAlignment: CrossAxisAlignment.start,
          children: [
            const Text(
              'Hugging Face prediction',
              style: TextStyle(fontSize: 16, fontWeight: FontWeight.w700),
            ),
            const SizedBox(height: 8),
            Text(
              prediction.predictedLabel,
              style: const TextStyle(fontSize: 20, fontWeight: FontWeight.w700),
            ),
            if (prediction.predictionText.isNotEmpty &&
                prediction.predictionText != prediction.predictedLabel) ...[
              const SizedBox(height: 6),
              Text(prediction.predictionText),
            ],
            if (prediction.probabilities.isNotEmpty) ...[
              const SizedBox(height: 16),
              const Text('Class probabilities',
                  style: TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(height: 10),
              ...prediction.probabilities.take(8).map((score) {
                final confidence = score.confidence.clamp(0.0, 1.0).toDouble();
                return Padding(
                  padding: const EdgeInsets.only(bottom: 10),
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Row(
                        mainAxisAlignment: MainAxisAlignment.spaceBetween,
                        children: [
                          Expanded(child: Text(score.label)),
                          Text('${(confidence * 100).toStringAsFixed(1)}%'),
                        ],
                      ),
                      const SizedBox(height: 4),
                      LinearProgressIndicator(value: confidence, minHeight: 7),
                    ],
                  ),
                );
              }),
            ],
            if (prediction.heatmapUrl != null) ...[
              const SizedBox(height: 12),
              const Text('Grad-CAM attention heatmap',
                  style: TextStyle(fontWeight: FontWeight.w700)),
              const SizedBox(height: 8),
              ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: Image.network(
                  prediction.heatmapUrl!,
                  fit: BoxFit.contain,
                  loadingBuilder: (context, child, progress) => progress == null
                      ? child
                      : const Padding(
                          padding: EdgeInsets.all(20),
                          child: Center(child: CircularProgressIndicator()),
                        ),
                  errorBuilder: (context, error, stackTrace) => const Padding(
                    padding: EdgeInsets.all(8),
                    child: Text('Prediction completed, but the heatmap could not be loaded.'),
                  ),
                ),
              ),
            ],
            const SizedBox(height: 10),
            const Text(
              'Note: this model is trained for groundnut/peanut leaf images. Results for other crops may be unreliable.',
              style: TextStyle(fontSize: 11, color: AppColors.textMuted),
            ),
          ],
        ),
      ),
    );
  }
}
