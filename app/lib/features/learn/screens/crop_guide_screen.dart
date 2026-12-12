import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import '../../../core/theme/app_theme.dart';
import '../../../data/models/crop_model.dart';
import '../../../providers/crop_providers.dart';
import '../../../providers/farmer_providers.dart';
import '../../../shared/widgets/add_crop_plan_sheet.dart';
import '../../../shared/widgets/app_back_button.dart';
import '../../farm/screens/farm_setup_screen.dart';

const _generalTips = <String>[
  'Test your soil every season and apply only what it needs.',
  'Rotate crops (cereal -> pulse) to restore nitrogen and break pest cycles.',
  'Mulch to hold moisture and suppress weeds.',
  'Scout weekly and treat only when needed (integrated pest management).',
  'Irrigate early morning or evening to cut evaporation losses.',
];

/// "Crop Guide" tab: sustainability information per crop, then a button to
/// start the crop's lifecycle plan.
class CropGuideTab extends ConsumerWidget {
  final VoidCallback? onBack;
  const CropGuideTab({super.key, this.onBack});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final cropsAsync = ref.watch(cropListProvider);
    final profile = ref.watch(farmerProfileProvider).valueOrNull;

    return Scaffold(
      backgroundColor: AppColors.surfaceWhite,
      appBar: AppBar(
        leading: AppBackButton(color: Colors.white, onPressed: onBack),
        title: const Text('Crop Guide'),
        backgroundColor: AppColors.forestMid,
        foregroundColor: Colors.white,
      ),
      body: cropsAsync.when(
        data: (crops) => RefreshIndicator(
          onRefresh: () async => ref.invalidate(cropListProvider),
          child: ListView(
            padding: const EdgeInsets.all(16),
            children: [
              if (profile != null && profile.isFarmSetupComplete)
                Container(
                  padding: const EdgeInsets.all(12),
                  margin: const EdgeInsets.only(bottom: 14),
                  decoration: BoxDecoration(
                    color: AppColors.limeAccent.withOpacity(0.35),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Row(children: [
                    const Icon(Icons.agriculture, size: 20),
                    const SizedBox(width: 10),
                    Expanded(
                      child: Text(
                        'Your farm: ${profile.farmSize} acres · '
                        '${farmingTypes[profile.farmingType] ?? profile.farmingType} · '
                        '${irrigationMethods[profile.irrigationMethod] ?? profile.irrigationMethod}',
                        style: const TextStyle(fontSize: 12.5),
                      ),
                    ),
                  ]),
                ),
              const Text(
                'Pick a crop to see how sustainable it is for your farm, then start its lifecycle plan.',
                style: TextStyle(color: AppColors.textMuted, fontSize: 13),
              ),
              const SizedBox(height: 12),
              if (crops.isEmpty) const Center(child: Text('No crops listed yet.')),
              ...crops.map((c) => _CropCard(crop: c)),
            ],
          ),
        ),
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('Failed to load crops: $e')),
      ),
    );
  }
}

class _CropCard extends StatelessWidget {
  final Crop crop;
  const _CropCard({required this.crop});

  @override
  Widget build(BuildContext context) {
    return Card(
      elevation: 0,
      margin: const EdgeInsets.only(bottom: 12),
      shape: RoundedRectangleBorder(
        borderRadius: BorderRadius.circular(14),
        side: const BorderSide(color: Colors.black12),
      ),
      child: InkWell(
        borderRadius: BorderRadius.circular(14),
        onTap: () => context.push('/crop-info/${crop.id}'),
        child: Padding(
          padding: const EdgeInsets.all(14),
          child: Row(
            children: [
              Container(
                width: 42,
                height: 42,
                decoration: BoxDecoration(
                  color: AppColors.forestMid.withOpacity(0.1),
                  borderRadius: BorderRadius.circular(10),
                ),
                child: const Icon(Icons.spa, color: AppColors.forestMid),
              ),
              const SizedBox(width: 12),
              Expanded(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(crop.name,
                        style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 15)),
                    const SizedBox(height: 4),
                    Wrap(spacing: 6, children: [
                      if (crop.season.isNotEmpty) _Pill(_cap(crop.season)),
                      if (crop.waterNeed.isNotEmpty) _Pill('${_cap(crop.waterNeed)} water'),
                      if (crop.durationDays != null) _Pill('${crop.durationDays} days'),
                    ]),
                  ],
                ),
              ),
              const Icon(Icons.arrow_forward_ios, size: 14),
            ],
          ),
        ),
      ),
    );
  }
}

class _Pill extends StatelessWidget {
  final String text;
  const _Pill(this.text);
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
        decoration: BoxDecoration(
          color: AppColors.forestMid.withOpacity(0.08),
          borderRadius: BorderRadius.circular(8),
        ),
        child: Text(text, style: const TextStyle(fontSize: 11, color: AppColors.forestMid)),
      );
}

String _cap(String s) => s.isEmpty ? s : s[0].toUpperCase() + s.substring(1);

/// Detail page for one crop: facts, sustainability tips, then start the plan.
class CropInfoScreen extends ConsumerWidget {
  final int cropId;
  const CropInfoScreen({super.key, required this.cropId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final cropsAsync = ref.watch(cropListProvider);
    final profile = ref.watch(farmerProfileProvider).valueOrNull;

    return Scaffold(
      backgroundColor: AppColors.surfaceWhite,
      appBar: AppBar(
        leading: const AppBackButton(color: Colors.white),
        title: const Text('Crop sustainability'),
        backgroundColor: AppColors.forestMid,
        foregroundColor: Colors.white,
      ),
      body: cropsAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(child: Text('Failed to load: $e')),
        data: (crops) {
          final matches = crops.where((c) => c.id == cropId);
          if (matches.isEmpty) return const Center(child: Text('Crop not found.'));
          final crop = matches.first;
          final tips = crop.sustainabilityTips.isNotEmpty
              ? crop.sustainabilityTips
              : _generalTips;

          String? fitWarning;
          if (profile != null &&
              crop.waterNeed == 'high' &&
              profile.irrigationMethod == 'rainfed') {
            fitWarning =
                '${crop.name} needs a lot of water and your farm is rain-fed. '
                'Plan a water source or choose a lower-water crop.';
          }

          return ListView(
            padding: const EdgeInsets.all(16),
            children: [
              Text(crop.name,
                  style: const TextStyle(fontSize: 22, fontWeight: FontWeight.bold)),
              if (crop.description.isNotEmpty) ...[
                const SizedBox(height: 6),
                Text(crop.description, style: const TextStyle(fontSize: 13.5)),
              ],
              const SizedBox(height: 16),
              Wrap(spacing: 8, runSpacing: 8, children: [
                if (crop.season.isNotEmpty) _Fact(Icons.wb_sunny_outlined, 'Season', _cap(crop.season)),
                if (crop.waterNeed.isNotEmpty) _Fact(Icons.water_drop_outlined, 'Water need', _cap(crop.waterNeed)),
                if (crop.durationDays != null) _Fact(Icons.timelapse, 'Duration', '${crop.durationDays} days'),
                if (crop.soilSuitability.isNotEmpty) _Fact(Icons.landscape_outlined, 'Soil', crop.soilSuitability),
              ]),
              if (fitWarning != null) ...[
                const SizedBox(height: 14),
                Container(
                  padding: const EdgeInsets.all(12),
                  decoration: BoxDecoration(
                    color: Colors.orange.shade50,
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                    const Icon(Icons.warning_amber_rounded, color: Colors.orange),
                    const SizedBox(width: 8),
                    Expanded(child: Text(fitWarning, style: const TextStyle(fontSize: 12.5))),
                  ]),
                ),
              ],
              const SizedBox(height: 20),
              Row(children: [
                const Icon(Icons.eco, color: AppColors.forestMid, size: 20),
                const SizedBox(width: 8),
                Text(
                  crop.sustainabilityTips.isNotEmpty
                      ? 'Sustainable practices'
                      : 'General sustainable practices',
                  style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
              ]),
              if (crop.sustainabilitySummary.isNotEmpty) ...[
                const SizedBox(height: 6),
                Text(crop.sustainabilitySummary, style: const TextStyle(fontSize: 13)),
              ],
              const SizedBox(height: 8),
              ...tips.map((t) => Padding(
                    padding: const EdgeInsets.symmetric(vertical: 4),
                    child: Row(crossAxisAlignment: CrossAxisAlignment.start, children: [
                      const Icon(Icons.check_circle, size: 16, color: AppColors.forestMid),
                      const SizedBox(width: 8),
                      Expanded(child: Text(t, style: const TextStyle(fontSize: 13))),
                    ]),
                  )),
              const SizedBox(height: 24),
              OutlinedButton.icon(
                onPressed: () => context.push(
                  '/crop-plan/${crop.id}?sowingDate=${DateTime.now().toIso8601String()}',
                ),
                icon: const Icon(Icons.timeline),
                label: const Text('Preview the lifecycle'),
              ),
              const SizedBox(height: 10),
              FilledButton.icon(
                style: FilledButton.styleFrom(
                  backgroundColor: AppColors.forestMid,
                  padding: const EdgeInsets.symmetric(vertical: 14),
                ),
                onPressed: () => showAddCropPlanSheet(context, cropId: crop.id),
                icon: const Icon(Icons.play_arrow),
                label: const Text('Start this crop'),
              ),
            ],
          );
        },
      ),
    );
  }
}

class _Fact extends StatelessWidget {
  final IconData icon;
  final String label;
  final String value;
  const _Fact(this.icon, this.label, this.value);

  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 8),
        decoration: BoxDecoration(
          color: Colors.white,
          borderRadius: BorderRadius.circular(12),
          border: Border.all(color: Colors.black12),
        ),
        child: Row(mainAxisSize: MainAxisSize.min, children: [
          Icon(icon, size: 18, color: AppColors.forestMid),
          const SizedBox(width: 8),
          Column(crossAxisAlignment: CrossAxisAlignment.start, children: [
            Text(label, style: const TextStyle(fontSize: 10.5, color: AppColors.textMuted)),
            Text(value, style: const TextStyle(fontSize: 13, fontWeight: FontWeight.w600)),
          ]),
        ]),
      );
}
