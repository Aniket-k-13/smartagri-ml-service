import 'package:flutter/material.dart';
import '../../core/theme/app_theme.dart';

/// The 7 visual growth stages shown to the farmer, independent of how many
/// agronomic stages a crop has in the database.
class GrowthStages {
  GrowthStages._();

  static const int count = 7;

  static const List<String> names = [
    'Seed planted',
    'Germination',
    'Seedling',
    'Vegetative growth',
    'Flowering',
    'Fruiting / grain fill',
    'Ready to harvest',
  ];

  static const List<String> assets = [
    'assets/growth/stage_1_seed.png',
    'assets/growth/stage_2_germination.png',
    'assets/growth/stage_3_seedling.png',
    'assets/growth/stage_4_vegetative.png',
    'assets/growth/stage_5_flowering.png',
    'assets/growth/stage_6_fruiting.png',
    'assets/growth/stage_7_harvest.png',
  ];

  /// Returns 0..6. If the backend sends an explicit `visual_stage` (1..7)
  /// for the current crop stage, use it; otherwise derive from progress.
  static int indexFor({
    required int daysSinceSowing,
    required int totalDays,
    int? backendVisualStage,
  }) {
    if (backendVisualStage != null &&
        backendVisualStage >= 1 &&
        backendVisualStage <= count) {
      return backendVisualStage - 1;
    }
    if (totalDays <= 0) return 0;
    final p = (daysSinceSowing / totalDays).clamp(0.0, 1.0);
    if (p < 0.05) return 0;
    if (p < 0.15) return 1;
    if (p < 0.30) return 2;
    if (p < 0.55) return 3;
    if (p < 0.70) return 4;
    if (p < 0.90) return 5;
    return 6;
  }
}

/// Shows the image for a growth stage, or a built-in illustration when the
/// image asset has not been added yet.
class GrowthStageVisual extends StatelessWidget {
  final int stageIndex; // 0..6
  final double height;

  const GrowthStageVisual({super.key, required this.stageIndex, this.height = 220});

  @override
  Widget build(BuildContext context) {
    final i = stageIndex.clamp(0, GrowthStages.count - 1);
    return ClipRRect(
      borderRadius: BorderRadius.circular(20),
      child: Container(
        height: height,
        width: double.infinity,
        color: const Color(0xFFEAF3E4),
        child: Image.asset(
          GrowthStages.assets[i],
          fit: BoxFit.contain,
          errorBuilder: (_, __, ___) => _Fallback(stageIndex: i),
        ),
      ),
    );
  }
}

class _Fallback extends StatelessWidget {
  final int stageIndex;
  const _Fallback({required this.stageIndex});

  @override
  Widget build(BuildContext context) {
    // Plant gets taller as stages progress; stage 0 is soil + seed only.
    final plantHeight = [0.0, 22.0, 50.0, 90.0, 110.0, 120.0, 130.0][stageIndex];
    final icon = [
      Icons.circle,
      Icons.grass,
      Icons.grass,
      Icons.eco,
      Icons.local_florist,
      Icons.spa,
      Icons.agriculture,
    ][stageIndex];
    return Stack(
      alignment: Alignment.bottomCenter,
      children: [
        Align(
          alignment: Alignment.bottomCenter,
          child: Container(height: 56, color: const Color(0xFF7A5A3A)),
        ),
        Positioned(
          bottom: 44,
          child: stageIndex == 0
              ? Container(
                  width: 14,
                  height: 14,
                  decoration: const BoxDecoration(
                    color: Color(0xFF4B3621),
                    shape: BoxShape.circle,
                  ),
                )
              : Icon(icon, size: plantHeight, color: AppColors.forestMid),
        ),
      ],
    );
  }
}
