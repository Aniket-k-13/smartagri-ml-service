import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import '../../../core/theme/app_theme.dart';
import '../../../providers/crop_providers.dart';
import '../../../data/models/crop_model.dart';
import '../../../shared/widgets/recommended_products_panel.dart';
import '../../../shared/widgets/app_back_button.dart';

class CropPlanScreen extends ConsumerWidget {
  final int cropId;
  final DateTime sowingDate;

  const CropPlanScreen({
    super.key,
    required this.cropId,
    required this.sowingDate,
  });

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final planAsync = ref.watch(
      cropPlanProvider((cropId: cropId, sowingDate: sowingDate)),
    );

    final daysSinceSowing = DateTime.now().difference(sowingDate).inDays;

    return Scaffold(
      backgroundColor: AppColors.surfaceWhite,
      appBar: AppBar(
        leading: const AppBackButton(color: Colors.white),
        title: const Text('Crop Lifecycle Plan'),
        backgroundColor: AppColors.forestMid,
        foregroundColor: Colors.white,
        elevation: 0,
      ),
      body: planAsync.when(
        data: (stages) {
          if (stages.isEmpty) {
            return const Center(
              child: Text('No stages found for this crop plan.'),
            );
          }

          return RefreshIndicator(
            onRefresh: () async {
              ref.invalidate(cropPlanProvider((cropId: cropId, sowingDate: sowingDate)));
            },
            child: ListView(
              padding: const EdgeInsets.symmetric(horizontal: 16, vertical: 20),
              children: [
                _HeaderCard(sowingDate: sowingDate, daysSinceSowing: daysSinceSowing),
                const SizedBox(height: 20),
                const Text(
                  'Stage Timeline',
                  style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold),
                ),
                const SizedBox(height: 12),
                ...List.generate(stages.length, (index) {
                  final stage = stages[index];
                  final isCurrent = daysSinceSowing >= stage.dayStart &&
                      daysSinceSowing <= stage.dayEnd;
                  final isPast = daysSinceSowing > stage.dayEnd;
                  final isLast = index == stages.length - 1;

                  return _TimelineStageItem(
                    stage: stage,
                    isCurrent: isCurrent,
                    isPast: isPast,
                    isLast: isLast,
                  );
                }),
              ],
            ),
          );
        },
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (err, _) => Center(
          child: Padding(
            padding: const EdgeInsets.all(20),
            child: Column(
              mainAxisAlignment: MainAxisAlignment.center,
              children: [
                const Icon(Icons.error_outline, size: 48, color: Colors.red),
                const SizedBox(height: 12),
                Text('Failed to load plan: $err', textAlign: TextAlign.center),
                const SizedBox(height: 16),
                ElevatedButton(
                  onPressed: () => ref.invalidate(
                    cropPlanProvider((cropId: cropId, sowingDate: sowingDate)),
                  ),
                  child: const Text('Retry'),
                )
              ],
            ),
          ),
        ),
      ),
    );
  }
}

class _HeaderCard extends StatelessWidget {
  final DateTime sowingDate;
  final int daysSinceSowing;

  const _HeaderCard({required this.sowingDate, required this.daysSinceSowing});

  @override
  Widget build(BuildContext context) {
    final dateFormat = DateFormat('MMM d, yyyy');
    return Container(
      padding: const EdgeInsets.all(16),
      decoration: BoxDecoration(
        color: AppColors.forestMid.withOpacity(0.08),
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: AppColors.forestMid.withOpacity(0.2)),
      ),
      child: Row(
        mainAxisAlignment: MainAxisAlignment.spaceBetween,
        children: [
          Column(
            crossAxisAlignment: CrossAxisAlignment.start,
            children: [
              const Text(
                'Sowing Date',
                style: TextStyle(fontSize: 12, color: AppColors.textMuted),
              ),
              const SizedBox(height: 4),
              Text(
                dateFormat.format(sowingDate),
                style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14),
              ),
            ],
          ),
          Container(
            padding: const EdgeInsets.symmetric(horizontal: 12, vertical: 6),
            decoration: BoxDecoration(
              color: AppColors.forestMid,
              borderRadius: BorderRadius.circular(20),
            ),
            child: Text(
              'Day $daysSinceSowing',
              style: const TextStyle(
                color: Colors.white,
                fontWeight: FontWeight.bold,
                fontSize: 13,
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _TimelineStageItem extends StatelessWidget {
  final CropStage stage;
  final bool isCurrent;
  final bool isPast;
  final bool isLast;

  const _TimelineStageItem({
    required this.stage,
    required this.isCurrent,
    required this.isPast,
    required this.isLast,
  });

  @override
  Widget build(BuildContext context) {
    final dateFormat = DateFormat('MMM d');
    final hasDates = stage.startDate != null && stage.endDate != null;

    Color nodeColor = AppColors.textMuted;
    IconData nodeIcon = Icons.radio_button_unchecked;

    if (isCurrent) {
      nodeColor = AppColors.forestMid;
      nodeIcon = Icons.timelapse;
    } else if (isPast) {
      nodeColor = Colors.green;
      nodeIcon = Icons.check_circle;
    }

    return IntrinsicHeight(
      child: Row(
        crossAxisAlignment: CrossAxisAlignment.start,
        children: [
          // Timeline indicator
          Column(
            children: [
              Icon(nodeIcon, color: nodeColor, size: 22),
              if (!isLast)
                Expanded(
                  child: Container(
                    width: 2,
                    color: isPast ? Colors.green : Colors.grey.shade300,
                  ),
                ),
            ],
          ),
          const SizedBox(width: 14),
          // Content card
          Expanded(
            child: Padding(
              padding: const EdgeInsets.only(bottom: 20),
              child: Container(
                padding: const EdgeInsets.all(16),
                decoration: BoxDecoration(
                  color: isCurrent ? Colors.white : Colors.white.withOpacity(0.85),
                  borderRadius: BorderRadius.circular(16),
                  border: Border.all(
                    color: isCurrent ? AppColors.forestMid : Colors.black12,
                    width: isCurrent ? 2 : 1,
                  ),
                  boxShadow: isCurrent
                      ? [
                          BoxShadow(
                            color: AppColors.forestMid.withOpacity(0.1),
                            blurRadius: 8,
                            offset: const Offset(0, 4),
                          )
                        ]
                      : null,
                ),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        Expanded(
                          child: Text(
                            stage.stageName,
                            style: TextStyle(
                              fontSize: 15,
                              fontWeight: FontWeight.bold,
                              color: isCurrent ? AppColors.forestMid : Colors.black87,
                            ),
                          ),
                        ),
                        if (isCurrent)
                          Container(
                            padding: const EdgeInsets.symmetric(horizontal: 8, vertical: 2),
                            decoration: BoxDecoration(
                              color: AppColors.limeAccent,
                              borderRadius: BorderRadius.circular(8),
                            ),
                            child: const Text(
                              'CURRENT',
                              style: TextStyle(
                                fontSize: 10,
                                fontWeight: FontWeight.bold,
                                color: Colors.black87,
                              ),
                            ),
                          ),
                      ],
                    ),
                    const SizedBox(height: 6),
                    Row(
                      children: [
                        Text(
                          'Day ${stage.dayStart} – ${stage.dayEnd}',
                          style: const TextStyle(fontSize: 12, color: AppColors.textMuted),
                        ),
                        if (hasDates) ...[
                          const Text(' · ', style: TextStyle(color: AppColors.textMuted)),
                          Text(
                            '${dateFormat.format(stage.startDate!)} - ${dateFormat.format(stage.endDate!)}',
                            style: const TextStyle(fontSize: 12, color: AppColors.textMuted),
                          ),
                        ],
                      ],
                    ),
                    if (stage.products.isNotEmpty) ...[
                      const SizedBox(height: 12),
                      const Divider(height: 1),
                      const SizedBox(height: 10),
                      RecommendedProductsPanel(products: stage.products),
                    ],
                  ],
                ),
              ),
            ),
          ),
        ],
      ),
    );
  }
}

