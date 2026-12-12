import 'dart:io';
import 'package:flutter/foundation.dart';
import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import '../../../core/theme/app_theme.dart';
import '../../../data/models/plant_observation_model.dart';
import '../../../data/repositories/plant_observation_repository.dart';
import '../../../data/models/survey_submission_model.dart';
import '../../../providers/farmer_providers.dart';
import '../../../shared/widgets/app_back_button.dart';

final observationRepositoryProvider = Provider((ref) => PlantObservationRepository());

final pastObservationsProvider = FutureProvider<List<PlantObservation>>((ref) {
  return ref.read(observationRepositoryProvider).fetchObservations();
});

class SurveyHistoryScreen extends ConsumerWidget {
  const SurveyHistoryScreen({super.key});

  void _showObservationDetail(BuildContext context, PlantObservation item) {
    final dateFormat = DateFormat('MMM d, yyyy · h:mm a');
    final plantedFormat = DateFormat('MMM d, yyyy');

    showModalBottomSheet(
      context: context,
      isScrollControlled: true,
      shape: const RoundedRectangleBorder(
        borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
      ),
      builder: (ctx) => Padding(
        padding: const EdgeInsets.all(20),
        child: Column(
          mainAxisSize: MainAxisSize.min,
          crossAxisAlignment: CrossAxisAlignment.stretch,
          children: [
            Row(
              mainAxisAlignment: MainAxisAlignment.spaceBetween,
              children: [
                Text(
                  item.plantType.isNotEmpty ? item.plantType : 'Plant Observation',
                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                ),
                IconButton(
                  icon: const Icon(Icons.close),
                  onPressed: () => Navigator.of(ctx).pop(),
                ),
              ],
            ),
            const SizedBox(height: 12),
            if (item.imagePath.isNotEmpty && File(item.imagePath).existsSync() && !kIsWeb)
              ClipRRect(
                borderRadius: BorderRadius.circular(12),
                child: Image.file(
                  File(item.imagePath),
                  height: 200,
                  fit: BoxFit.cover,
                ),
              ),
            const SizedBox(height: 16),
            _DetailTile(label: 'Scanned On', value: dateFormat.format(item.capturedAt), icon: Icons.event),
            _DetailTile(label: 'Planted On', value: plantedFormat.format(item.plantedOn), icon: Icons.calendar_month),
            _DetailTile(label: 'Soil Type', value: item.soilType.isNotEmpty ? item.soilType : 'Default', icon: Icons.landscape),
            _DetailTile(label: 'Soil Condition', value: item.soilCondition.isNotEmpty ? item.soilCondition : 'Moist', icon: Icons.opacity),
            _DetailTile(label: 'Weather', value: item.weatherCondition.isNotEmpty ? item.weatherCondition : 'Sunny', icon: Icons.wb_sunny_outlined),
            _DetailTile(label: 'Fertilizer Used', value: item.fertilizerUsed.isNotEmpty ? item.fertilizerUsed : 'None', icon: Icons.science_outlined),
            if (item.latitude != null && item.longitude != null)
              _DetailTile(
                label: 'GPS Location',
                value: '${item.latitude!.toStringAsFixed(4)}, ${item.longitude!.toStringAsFixed(4)}',
                icon: Icons.location_on_outlined,
              ),
            const SizedBox(height: 12),
          ],
        ),
      ),
    );
  }

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final observationsAsync = ref.watch(pastObservationsProvider);
    final submissions = ref.watch(mySubmissionsProvider).valueOrNull ?? <MySubmission>[];
    final dateFormat = DateFormat('MMM d, yyyy · h:mm a');

    return Scaffold(
      backgroundColor: AppColors.surfaceWhite,
      appBar: AppBar(
        leading: const AppBackButton(color: Colors.white),
        title: const Text('My Scan History'),
        backgroundColor: AppColors.forestMid,
        foregroundColor: Colors.white,
      ),
      body: observationsAsync.when(
        data: (list) {
          if (list.isEmpty && submissions.isEmpty) {
            return Center(
              child: Padding(
                padding: const EdgeInsets.all(32),
                child: Column(
                  mainAxisAlignment: MainAxisAlignment.center,
                  children: const [
                    Icon(Icons.history, size: 64, color: AppColors.textMuted),
                    SizedBox(height: 16),
                    Text(
                      'No scan history found',
                      style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                    ),
                    SizedBox(height: 8),
                    Text(
                      'Scan a plant photo to view past observation logs here.',
                      textAlign: TextAlign.center,
                      style: TextStyle(color: AppColors.textMuted, fontSize: 13),
                    ),
                  ],
                ),
              ),
            );
          }

          return RefreshIndicator(
            onRefresh: () async {
              ref.invalidate(pastObservationsProvider);
              ref.invalidate(mySubmissionsProvider);
            },
            child: ListView.builder(
              padding: const EdgeInsets.all(16),
              itemCount: list.length + 1,
              itemBuilder: (ctx, idx) {
                if (idx == 0) return _SubmissionsSection(items: submissions);
                final item = list[idx - 1];
                final hasFile = item.imagePath.isNotEmpty && File(item.imagePath).existsSync() && !kIsWeb;

                return Card(
                  elevation: 0,
                  margin: const EdgeInsets.only(bottom: 12),
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(14),
                    side: const BorderSide(color: Colors.black12),
                  ),
                  child: ListTile(
                    contentPadding: const EdgeInsets.all(12),
                    leading: Container(
                      width: 50,
                      height: 50,
                      decoration: BoxDecoration(
                        color: AppColors.forestMid.withOpacity(0.1),
                        borderRadius: BorderRadius.circular(10),
                      ),
                      child: hasFile
                          ? ClipRRect(
                              borderRadius: BorderRadius.circular(10),
                              child: Image.file(File(item.imagePath), fit: BoxFit.cover),
                            )
                          : const Icon(Icons.eco, color: AppColors.forestMid),
                    ),
                    title: Text(
                      item.plantType.isNotEmpty ? item.plantType : 'Plant Scan #$idx',
                      style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15),
                    ),
                    subtitle: Column(
                      crossAxisAlignment: CrossAxisAlignment.start,
                      children: [
                        const SizedBox(height: 4),
                        Text(
                          dateFormat.format(item.capturedAt),
                          style: const TextStyle(fontSize: 12, color: AppColors.textMuted),
                        ),
                        if (item.healthStatus != null)
                          Padding(
                            padding: const EdgeInsets.only(top: 2),
                            child: Text(
                              'Status: ${item.healthStatus}',
                              style: const TextStyle(fontSize: 12, color: AppColors.forestMid, fontWeight: FontWeight.w500),
                            ),
                          ),
                      ],
                    ),
                    trailing: const Icon(Icons.chevron_right, color: AppColors.textMuted),
                    onTap: () => _showObservationDetail(context, item),
                  ),
                );
              },
            ),
          );
        },
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (err, _) => Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text('Failed to load history: $err'),
              const SizedBox(height: 12),
              ElevatedButton(
                onPressed: () => ref.invalidate(pastObservationsProvider),
                child: const Text('Retry'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _DetailTile extends StatelessWidget {
  final String label;
  final String value;
  final IconData icon;

  const _DetailTile({
    required this.label,
    required this.value,
    required this.icon,
  });

  @override
  Widget build(BuildContext context) {
    return Padding(
      padding: const EdgeInsets.symmetric(vertical: 6),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Row(
            children: [
              Icon(icon, size: 16, color: AppColors.textMuted),
              const SizedBox(width: 8),
              Text(label, style: const TextStyle(color: AppColors.textMuted, fontSize: 13)),
            ],
          ),
          Text(value, style: const TextStyle(fontWeight: FontWeight.w500, fontSize: 13)),
        ],
      ),
    );
  }
}

/// ML result + supervisor recommendation for each scan, from the backend.
class _SubmissionsSection extends StatelessWidget {
  final List<MySubmission> items;
  const _SubmissionsSection({required this.items});

  @override
  Widget build(BuildContext context) {
    if (items.isEmpty) return const SizedBox.shrink();
    final fmt = DateFormat('MMM d, yyyy · h:mm a');
    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Scan results & supervisor advice',
            style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
        const SizedBox(height: 8),
        ...items.map((s) => Card(
              elevation: 0,
              margin: const EdgeInsets.only(bottom: 10),
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(14),
                side: const BorderSide(color: Colors.black12),
              ),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(
                      '${s.cropName.isNotEmpty ? s.cropName : 'Plant'}'
                      '${s.stageName.isNotEmpty ? ' · ${s.stageName}' : ''}',
                      style: const TextStyle(fontWeight: FontWeight.bold),
                    ),
                    Text(fmt.format(s.submittedAt.toLocal()),
                        style: const TextStyle(fontSize: 11.5, color: AppColors.textMuted)),
                    const SizedBox(height: 6),
                    Text(
                      s.mlPrediction?.isSuccess == true
                          ? 'AI check: ${s.mlPrediction!.healthLabel ?? '—'}'
                          : 'AI check: pending',
                      style: const TextStyle(fontSize: 13),
                    ),
                    if (s.mlPrediction?.finalRecommendation?.isNotEmpty == true)
                      Padding(
                        padding: const EdgeInsets.only(top: 2),
                        child: Text(s.mlPrediction!.finalRecommendation!,
                            style: const TextStyle(fontSize: 12.5)),
                      ),
                    const SizedBox(height: 6),
                    Row(children: [
                      Icon(s.isReviewed ? Icons.verified : Icons.hourglass_bottom,
                          size: 16,
                          color: s.isReviewed ? Colors.green : AppColors.amber),
                      const SizedBox(width: 6),
                      Text(s.reviewLabel, style: const TextStyle(fontSize: 12.5)),
                    ]),
                    if (s.officerNotes.isNotEmpty)
                      Padding(
                        padding: const EdgeInsets.only(top: 6),
                        child: Text('Supervisor: ${s.officerNotes}',
                            style: const TextStyle(fontSize: 13)),
                      ),
                  ],
                ),
              ),
            )),
        const SizedBox(height: 8),
        const Text('Saved on this phone',
            style: TextStyle(fontSize: 14, fontWeight: FontWeight.bold)),
        const SizedBox(height: 8),
      ],
    );
  }
}
