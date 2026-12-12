import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../../../core/theme/app_theme.dart';
import '../../../data/models/crop_model.dart';
import '../../../data/models/farmer_model.dart';
import '../../../data/models/survey_submission_model.dart';
import '../../../providers/farmer_providers.dart';
import '../../../shared/widgets/app_back_button.dart';
import '../../../shared/widgets/growth_stage_visual.dart';
import '../../../shared/widgets/recommended_products_panel.dart';

/// Opened by tapping a crop plan on Home. Shows the crop growing through
/// 7 visual stages, what to do now, what is coming up, and the ML +
/// supervisor feedback for this plan's scans.
class PlanDetailScreen extends ConsumerStatefulWidget {
  final int planId;
  const PlanDetailScreen({super.key, required this.planId});

  @override
  ConsumerState<PlanDetailScreen> createState() => _PlanDetailScreenState();
}

class _PlanDetailScreenState extends ConsumerState<PlanDetailScreen> {
  int? _previewIndex; // farmer tapped another stage in the strip

  @override
  Widget build(BuildContext context) {
    final planAsync = ref.watch(farmerPlanDetailProvider(widget.planId));

    return Scaffold(
      backgroundColor: AppColors.surfaceWhite,
      appBar: AppBar(
        leading: const AppBackButton(color: Colors.white),
        title: Text(planAsync.valueOrNull?.cropName ?? 'Crop plan'),
        backgroundColor: AppColors.forestMid,
        foregroundColor: Colors.white,
      ),
      body: planAsync.when(
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (e, _) => Center(
          child: Column(mainAxisSize: MainAxisSize.min, children: [
            Text('Could not load this plan: $e', textAlign: TextAlign.center),
            const SizedBox(height: 12),
            ElevatedButton(
              onPressed: () => ref.invalidate(farmerPlanDetailProvider(widget.planId)),
              child: const Text('Retry'),
            ),
          ]),
        ),
        data: _buildBody,
      ),
    );
  }

  Widget _buildBody(FarmerCropPlan plan) {
    final stages = [...plan.stages]..sort((a, b) => a.dayStart.compareTo(b.dayStart));
    final days = DateTime.now().difference(plan.sowingDate).inDays;
    final totalDays = stages.isEmpty
        ? 0
        : stages.map((s) => s.dayEnd).reduce((a, b) => a > b ? a : b);

    CropStage? current;
    for (final s in stages) {
      if (days >= s.dayStart && days <= s.dayEnd) current = s;
    }
    final upcoming = stages.where((s) => s.dayStart > days).toList();

    final liveIndex = GrowthStages.indexFor(
      daysSinceSowing: days < 0 ? 0 : days,
      totalDays: totalDays,
      backendVisualStage: current?.visualStage,
    );
    final shownIndex = _previewIndex ?? liveIndex;
    final progress =
        totalDays == 0 ? 0.0 : (days / totalDays).clamp(0.0, 1.0).toDouble();
    final fmt = DateFormat('MMM d');

    return RefreshIndicator(
      onRefresh: () async {
        ref.invalidate(farmerPlanDetailProvider(widget.planId));
        ref.invalidate(mySubmissionsProvider);
      },
      child: ListView(
        padding: const EdgeInsets.all(16),
        children: [
          GrowthStageVisual(stageIndex: shownIndex),
          const SizedBox(height: 12),
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Expanded(
                child: Text(
                  GrowthStages.names[shownIndex],
                  style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                ),
              ),
              if (_previewIndex != null && _previewIndex != liveIndex)
                TextButton(
                  onPressed: () => setState(() => _previewIndex = null),
                  child: const Text('Back to today'),
                ),
            ],
          ),
          const SizedBox(height: 4),
          Text(
            days < 0
                ? 'Sowing starts ${fmt.format(plan.sowingDate)}'
                : 'Day $days${totalDays > 0 ? ' of $totalDays' : ''} · sown ${DateFormat('MMM d, yyyy').format(plan.sowingDate)}',
            style: const TextStyle(color: AppColors.textMuted, fontSize: 12.5),
          ),
          const SizedBox(height: 10),
          ClipRRect(
            borderRadius: BorderRadius.circular(8),
            child: LinearProgressIndicator(
              value: progress,
              minHeight: 10,
              backgroundColor: Colors.black12,
              color: AppColors.forestMid,
            ),
          ),
          const SizedBox(height: 4),
          Text('${(progress * 100).round()}% of the crop cycle',
              style: const TextStyle(fontSize: 11.5, color: AppColors.textMuted)),

          const SizedBox(height: 16),
          SizedBox(
            height: 78,
            child: ListView.separated(
              scrollDirection: Axis.horizontal,
              itemCount: GrowthStages.count,
              separatorBuilder: (_, __) => const SizedBox(width: 8),
              itemBuilder: (_, i) {
                final done = i < liveIndex;
                final isLive = i == liveIndex;
                final selected = i == shownIndex;
                return GestureDetector(
                  onTap: () => setState(() => _previewIndex = i),
                  child: Container(
                    width: 84,
                    padding: const EdgeInsets.all(6),
                    decoration: BoxDecoration(
                      color: isLive
                          ? AppColors.limeAccent
                          : done
                              ? AppColors.forestMid.withOpacity(0.12)
                              : Colors.white,
                      borderRadius: BorderRadius.circular(12),
                      border: Border.all(
                        color: selected ? AppColors.forestMid : Colors.black12,
                        width: selected ? 2 : 1,
                      ),
                    ),
                    child: Column(
                      mainAxisAlignment: MainAxisAlignment.center,
                      children: [
                        Icon(
                          done
                              ? Icons.check_circle
                              : isLive
                                  ? Icons.eco
                                  : Icons.lock_outline,
                          size: 18,
                          color: done || isLive ? AppColors.forestMid : AppColors.textMuted,
                        ),
                        const SizedBox(height: 4),
                        Text(
                          GrowthStages.names[i],
                          textAlign: TextAlign.center,
                          maxLines: 2,
                          overflow: TextOverflow.ellipsis,
                          style: const TextStyle(fontSize: 10.5),
                        ),
                      ],
                    ),
                  ),
                );
              },
            ),
          ),

          const SizedBox(height: 20),
          if (current != null) ...[
            Text('Now: ${current.stageName}',
                style: const TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 4),
            Text(
              'Day ${current.dayStart} – ${current.dayEnd}'
              '${current.endDate != null ? ' · ends ${fmt.format(current.endDate!)}' : ''}',
              style: const TextStyle(fontSize: 12, color: AppColors.textMuted),
            ),
            if (current.description.isNotEmpty) ...[
              const SizedBox(height: 6),
              Text(current.description, style: const TextStyle(fontSize: 13)),
            ],
            if (current.products.isNotEmpty) ...[
              const SizedBox(height: 10),
              RecommendedProductsPanel(products: current.products),
            ],
          ] else if (stages.isNotEmpty && days > totalDays)
            const _Banner(
              icon: Icons.agriculture,
              text: 'This crop has completed its cycle. Time to harvest!',
            ),

          if (upcoming.isNotEmpty) ...[
            const SizedBox(height: 20),
            const Text('Coming up',
                style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
            const SizedBox(height: 8),
            ...upcoming.take(3).map((s) => Card(
                  elevation: 0,
                  shape: RoundedRectangleBorder(
                    borderRadius: BorderRadius.circular(12),
                    side: const BorderSide(color: Colors.black12),
                  ),
                  child: ListTile(
                    leading: const Icon(Icons.event_note, color: AppColors.forestMid),
                    title: Text(s.stageName,
                        style: const TextStyle(fontWeight: FontWeight.w600, fontSize: 14)),
                    subtitle: Text(
                      '${s.startDate != null ? fmt.format(s.startDate!) : 'Day ${s.dayStart}'}'
                      ' · in ${s.dayStart - days} days'
                      '${s.products.isNotEmpty ? '\nApply: ${s.products.map((p) => p.name).join(', ')}' : ''}',
                      style: const TextStyle(fontSize: 12),
                    ),
                    isThreeLine: s.products.isNotEmpty,
                  ),
                )),
          ],

          const SizedBox(height: 20),
          _Feedback(planId: plan.id),

          const SizedBox(height: 20),
          FilledButton.icon(
            style: FilledButton.styleFrom(
              backgroundColor: AppColors.forestMid,
              padding: const EdgeInsets.symmetric(vertical: 14),
            ),
            onPressed: () => context.push(
              '/upload/${plan.id}/${plan.cropId}?sowingDate=${plan.sowingDate.toIso8601String()}',
            ),
            icon: const Icon(Icons.camera_alt_outlined),
            label: const Text('Scan my plant'),
          ),
          const SizedBox(height: 8),
          OutlinedButton.icon(
            onPressed: () => context.push(
              '/crop-plan/${plan.cropId}?sowingDate=${plan.sowingDate.toIso8601String()}',
            ),
            icon: const Icon(Icons.timeline),
            label: const Text('Full stage-by-stage plan'),
          ),
          const SizedBox(height: 24),
        ],
      ),
    );
  }
}

class _Banner extends StatelessWidget {
  final IconData icon;
  final String text;
  const _Banner({required this.icon, required this.text});
  @override
  Widget build(BuildContext context) => Container(
        padding: const EdgeInsets.all(12),
        decoration: BoxDecoration(
          color: AppColors.limeAccent.withOpacity(0.4),
          borderRadius: BorderRadius.circular(12),
        ),
        child: Row(children: [
          Icon(icon),
          const SizedBox(width: 10),
          Expanded(child: Text(text)),
        ]),
      );
}

/// ML result + supervisor review for this plan's scans.
class _Feedback extends ConsumerWidget {
  final int planId;
  const _Feedback({required this.planId});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final subs = ref.watch(mySubmissionsProvider).valueOrNull ?? <MySubmission>[];
    final mine = subs.where((s) => s.cropPlanId == planId).take(3).toList();
    if (mine.isEmpty) return const SizedBox.shrink();
    final fmt = DateFormat('MMM d, h:mm a');

    return Column(
      crossAxisAlignment: CrossAxisAlignment.start,
      children: [
        const Text('Scan results & supervisor advice',
            style: TextStyle(fontSize: 16, fontWeight: FontWeight.bold)),
        const SizedBox(height: 8),
        ...mine.map((s) => Card(
              elevation: 0,
              shape: RoundedRectangleBorder(
                borderRadius: BorderRadius.circular(12),
                side: const BorderSide(color: Colors.black12),
              ),
              child: Padding(
                padding: const EdgeInsets.all(12),
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    Text(fmt.format(s.submittedAt.toLocal()),
                        style: const TextStyle(fontSize: 11.5, color: AppColors.textMuted)),
                    const SizedBox(height: 6),
                    if (s.mlPrediction?.isSuccess == true)
                      Text('AI check: ${s.mlPrediction!.healthLabel ?? '—'}'
                          '${s.mlPrediction!.confidence != null ? ' (${(s.mlPrediction!.confidence! * 100).round()}%)' : ''}',
                          style: const TextStyle(fontWeight: FontWeight.w600))
                    else
                      const Text('AI check: pending',
                          style: TextStyle(color: AppColors.textMuted)),
                    const SizedBox(height: 4),
                    Row(children: [
                      Icon(
                        s.isReviewed ? Icons.verified : Icons.hourglass_bottom,
                        size: 16,
                        color: s.isReviewed ? Colors.green : AppColors.amber,
                      ),
                      const SizedBox(width: 6),
                      Text(s.reviewLabel, style: const TextStyle(fontSize: 12.5)),
                    ]),
                    if (s.officerNotes.isNotEmpty) ...[
                      const SizedBox(height: 6),
                      Text('Supervisor: ${s.officerNotes}',
                          style: const TextStyle(fontSize: 13)),
                    ],
                  ],
                ),
              ),
            )),
      ],
    );
  }
}
