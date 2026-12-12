import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:intl/intl.dart';
import '../../../core/theme/app_theme.dart';
import '../../../data/models/farmer_model.dart';
import '../../../providers/crop_providers.dart';
import '../../../providers/farmer_providers.dart';
import '../../../shared/widgets/glass_stat_card.dart';
import '../../../providers/notification_providers.dart';
import '../../../shared/widgets/add_crop_plan_sheet.dart';
import '../../learn/screens/crop_guide_screen.dart';
import 'profile_screen.dart';

class HomeScreen extends ConsumerStatefulWidget {
  const HomeScreen({super.key});

  @override
  ConsumerState<HomeScreen> createState() => _HomeScreenState();
}

class _HomeScreenState extends ConsumerState<HomeScreen> {
  int _currentIndex = 0;

  void _showAddCropPlanModal(BuildContext context) => showAddCropPlanSheet(context);

  void _goHomeTab() => setState(() => _currentIndex = 0);

  @override
  Widget build(BuildContext context) {
    // System back on the Guide/Profile tab returns to the Home tab first.
    return PopScope(
      canPop: _currentIndex == 0,
      onPopInvoked: (didPop) {
        if (!didPop) _goHomeTab();
      },
      child: _buildScaffold(context),
    );
  }

  Widget _buildScaffold(BuildContext context) {
    return Scaffold(
      backgroundColor: AppColors.surfaceWhite,
      body: IndexedStack(
        index: _currentIndex,
        children: [
          const _HomeDashboardTab(),
          CropGuideTab(onBack: _goHomeTab),
          ProfileScreen(onBack: _goHomeTab),
        ],
      ),
      floatingActionButton: _currentIndex == 0
          ? FloatingActionButton.extended(
              backgroundColor: AppColors.limeAccent,
              foregroundColor: Colors.black87,
              icon: const Icon(Icons.add),
              label: const Text('Add Plan', style: TextStyle(fontWeight: FontWeight.bold)),
              onPressed: () => _showAddCropPlanModal(context),
            )
          : null,
      bottomNavigationBar: NavigationBar(
        selectedIndex: _currentIndex,
        onDestinationSelected: (idx) => setState(() => _currentIndex = idx),
        backgroundColor: Colors.white,
        indicatorColor: AppColors.limeAccent.withOpacity(0.5),
        destinations: const [
          NavigationDestination(
            icon: Icon(Icons.home_outlined),
            selectedIcon: Icon(Icons.home, color: AppColors.forestMid),
            label: 'Home',
          ),
          NavigationDestination(
            icon: Icon(Icons.menu_book_outlined),
            selectedIcon: Icon(Icons.menu_book, color: AppColors.forestMid),
            label: 'Crop Guide',
          ),
          NavigationDestination(
            icon: Icon(Icons.person_outline),
            selectedIcon: Icon(Icons.person, color: AppColors.forestMid),
            label: 'Profile',
          ),
        ],
      ),
    );
  }
}

class _HomeDashboardTab extends ConsumerWidget {
  const _HomeDashboardTab();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final userAsync = ref.watch(currentUserProvider);
    final plansAsync = ref.watch(farmerPlansProvider);

    return SafeArea(
      child: RefreshIndicator(
        onRefresh: () async {
          ref.invalidate(currentUserProvider);
          ref.invalidate(farmerPlansProvider);
          ref.invalidate(weatherProvider);
        },
        child: CustomScrollView(
          slivers: [
            SliverToBoxAdapter(
              child: _HeaderWithWeather(userAsync: userAsync),
            ),
            SliverPadding(
              padding: const EdgeInsets.fromLTRB(16, 36, 16, 80),
              sliver: SliverToBoxAdapter(
                child: Column(
                  crossAxisAlignment: CrossAxisAlignment.start,
                  children: [
                    const _FarmSetupBanner(),
                    Row(
                      mainAxisAlignment: MainAxisAlignment.spaceBetween,
                      children: [
                        const Text(
                          'My Crop Plans',
                          style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                        ),
                        plansAsync.maybeWhen(
                          data: (plans) => Text(
                            '${plans.length} active',
                            style: const TextStyle(fontSize: 13, color: AppColors.forestMid),
                          ),
                          orElse: () => const SizedBox.shrink(),
                        ),
                      ],
                    ),
                    const SizedBox(height: 14),
                    plansAsync.when(
                      data: (plans) => plans.isEmpty
                          ? const _EmptyPlansCard()
                          : Column(
                              children: plans.map((p) => _CropPlanCard(plan: p)).toList(),
                            ),
                      loading: () => const Padding(
                        padding: EdgeInsets.symmetric(vertical: 36),
                        child: Center(child: CircularProgressIndicator()),
                      ),
                      error: (err, _) => Center(
                        child: Padding(
                          padding: const EdgeInsets.symmetric(vertical: 24),
                          child: Column(
                            children: [
                              Text(
                                'Could not load your crop plans.',
                                style: const TextStyle(color: Colors.red, fontSize: 13),
                              ),
                              const SizedBox(height: 8),
                              TextButton(
                                onPressed: () => ref.invalidate(farmerPlansProvider),
                                child: const Text('Retry'),
                              ),
                            ],
                          ),
                        ),
                      ),
                    ),
                  ],
                ),
              ),
            ),
          ],
        ),
      ),
    );
  }
}

class _HeaderWithWeather extends ConsumerWidget {
  final AsyncValue userAsync;

  const _HeaderWithWeather({required this.userAsync});

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final weatherAsync = ref.watch(weatherProvider);
    final unreadCount = ref.watch(unreadNotificationCountProvider).valueOrNull ?? 0;

    final greetingName = userAsync.when(
      data: (user) => (user.firstName as String).isNotEmpty
          ? user.firstName
          : (user.email as String).split('@').first,
      loading: () => '...',
      error: (_, __) => 'Farmer',
    );

    return Container(
      width: double.infinity,
      padding: const EdgeInsets.fromLTRB(16, 12, 16, 36),
      decoration: const BoxDecoration(
        color: AppColors.forestMid,
        borderRadius: BorderRadius.vertical(bottom: Radius.circular(28)),
      ),
      child: Column(
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              Row(
                children: [
                  const CircleAvatar(
                    radius: 20,
                    backgroundColor: Colors.white24,
                    child: Icon(Icons.person, color: Colors.white, size: 22),
                  ),
                  const SizedBox(width: 12),
                  Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      const Text(
                        'Welcome to SmartAgri',
                        style: TextStyle(color: Colors.white70, fontSize: 12),
                      ),
                      Text(
                        'Hi, $greetingName',
                        style: const TextStyle(
                          color: Colors.white,
                          fontSize: 16,
                          fontWeight: FontWeight.bold,
                        ),
                      ),
                    ],
                  ),
                ],
              ),
              Row(
                children: [
                  IconButton(
                    icon: const Icon(Icons.history, color: Colors.white),
                    tooltip: 'Survey History',
                    onPressed: () => context.push('/history'),
                  ),
                  const SizedBox(width: 4),
                  GestureDetector(
                    onTap: () async {
                      await context.push('/notifications');
                      ref.invalidate(unreadNotificationCountProvider);
                    },
                    child: Stack(
                      clipBehavior: Clip.none,
                      children: [
                        Container(
                          padding: const EdgeInsets.all(8),
                          decoration: const BoxDecoration(
                            color: Colors.white24,
                            shape: BoxShape.circle,
                          ),
                          child: const Icon(Icons.notifications_outlined, color: Colors.white, size: 20),
                        ),
                        if (unreadCount > 0)
                          Positioned(
                            right: -3,
                            top: -3,
                            child: Container(
                              padding: const EdgeInsets.symmetric(horizontal: 5, vertical: 1),
                              decoration: BoxDecoration(
                                color: AppColors.limeAccent,
                                borderRadius: BorderRadius.circular(10),
                              ),
                              child: Text(
                                unreadCount > 9 ? '9+' : '$unreadCount',
                                style: const TextStyle(
                                  color: Colors.black87,
                                  fontSize: 10,
                                  fontWeight: FontWeight.w700,
                                ),
                              ),
                            ),
                          ),
                      ],
                    ),
                  ),
                ],
              ),
            ],
          ),
          const SizedBox(height: 18),
          GlassStatCard(
            child: weatherAsync.when(
              data: (weather) => Row(
                mainAxisAlignment: MainAxisAlignment.spaceAround,
                children: [
                  StatItem(
                    icon: Icons.water_drop_outlined,
                    label: 'Humidity',
                    value: '${weather.humidity}%',
                  ),
                  StatItem(
                    icon: Icons.thermostat_outlined,
                    label: 'Temp',
                    value: '${weather.temperature.toStringAsFixed(1)}°C',
                  ),
                  StatItem(
                    icon: Icons.air,
                    label: 'Wind',
                    value: '${weather.windSpeed.toStringAsFixed(1)} km/h',
                  ),
                ],
              ),
              loading: () => const SizedBox(
                height: 48,
                child: Center(
                  child: SizedBox(
                    width: 20,
                    height: 20,
                    child: CircularProgressIndicator(strokeWidth: 2, color: Colors.white),
                  ),
                ),
              ),
              error: (_, __) => Row(
                mainAxisAlignment: MainAxisAlignment.spaceAround,
                children: const [
                  StatItem(icon: Icons.water_drop_outlined, label: 'Humidity', value: '78%'),
                  StatItem(icon: Icons.thermostat_outlined, label: 'Temp', value: '28.5°C'),
                  StatItem(icon: Icons.air, label: 'Wind', value: '11 km/h'),
                ],
              ),
            ),
          ),
        ],
      ),
    );
  }
}

class _EmptyPlansCard extends StatelessWidget {
  const _EmptyPlansCard();

  @override
  Widget build(BuildContext context) {
    return Container(
      width: double.infinity,
      padding: const EdgeInsets.all(28),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.black12),
      ),
      child: Column(
        children: const [
          Icon(Icons.eco_outlined, size: 48, color: AppColors.forestMid),
          SizedBox(height: 12),
          Text(
            'No crop plans active',
            style: TextStyle(fontSize: 15, fontWeight: FontWeight.bold),
          ),
          SizedBox(height: 6),
          Text(
            'Tap "+ Add Plan" to select a crop and track its lifecycle.',
            textAlign: TextAlign.center,
            style: TextStyle(fontSize: 12, color: AppColors.textMuted),
          ),
        ],
      ),
    );
  }
}

class _CropPlanCard extends StatelessWidget {
  final FarmerCropPlan plan;

  const _CropPlanCard({required this.plan});

  @override
  Widget build(BuildContext context) {
    final daysSinceSowing = DateTime.now().difference(plan.sowingDate).inDays;
    final dateFormat = DateFormat('MMM d, yyyy');

    return Container(
      margin: const EdgeInsets.only(bottom: 12),
      decoration: BoxDecoration(
        color: Colors.white,
        borderRadius: BorderRadius.circular(16),
        border: Border.all(color: Colors.black12),
        boxShadow: [
          BoxShadow(
            color: Colors.black.withOpacity(0.02),
            blurRadius: 6,
            offset: const Offset(0, 2),
          ),
        ],
      ),
      child: Material(
        color: Colors.transparent,
        borderRadius: BorderRadius.circular(16),
        child: InkWell(
          borderRadius: BorderRadius.circular(16),
          onTap: () => context.push('/plan/${plan.id}'),
          child: Padding(
            padding: const EdgeInsets.all(16),
            child: Row(
              children: [
                Container(
                  width: 44,
                  height: 44,
                  decoration: BoxDecoration(
                    color: AppColors.forestMid.withOpacity(0.1),
                    borderRadius: BorderRadius.circular(12),
                  ),
                  child: const Icon(Icons.eco, color: AppColors.forestMid, size: 24),
                ),
                const SizedBox(width: 14),
                Expanded(
                  child: Column(
                    crossAxisAlignment: CrossAxisAlignment.start,
                    children: [
                      Text(
                        plan.cropName.isNotEmpty ? plan.cropName : 'Crop #${plan.cropId}',
                        style: const TextStyle(fontSize: 15, fontWeight: FontWeight.bold),
                      ),
                      const SizedBox(height: 4),
                      Text(
                        'Day $daysSinceSowing  •  Sown: ${dateFormat.format(plan.sowingDate)}',
                        style: const TextStyle(fontSize: 12, color: AppColors.textMuted),
                      ),
                    ],
                  ),
                ),
                IconButton(
                  icon: const Icon(Icons.camera_alt_outlined, color: AppColors.forestMid),
                  tooltip: 'Scan this plant',
                  onPressed: () {
                    context.push(
                      '/upload/${plan.id}/${plan.cropId}?sowingDate=${plan.sowingDate.toIso8601String()}',
                    );
                  },
                ),
                const Icon(Icons.chevron_right, color: AppColors.textMuted),
              ],
            ),
          ),
        ),
      ),
    );
  }
}

/// Shown on Home until the farmer fills in farm size, location, farming
/// type and irrigation method.
class _FarmSetupBanner extends ConsumerWidget {
  const _FarmSetupBanner();

  @override
  Widget build(BuildContext context, WidgetRef ref) {
    final profile = ref.watch(farmerProfileProvider).valueOrNull;
    if (profile == null || profile.isFarmSetupComplete) {
      return const SizedBox.shrink();
    }
    return Container(
      margin: const EdgeInsets.only(bottom: 18),
      decoration: BoxDecoration(
        color: AppColors.limeAccent.withOpacity(0.45),
        borderRadius: BorderRadius.circular(14),
      ),
      child: ListTile(
        leading: const Icon(Icons.agriculture, color: Colors.black87),
        title: const Text('Set up your farm',
            style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
        subtitle: const Text(
          'Add farm size, location, farming type and irrigation.',
          style: TextStyle(fontSize: 12),
        ),
        trailing: const Icon(Icons.arrow_forward_ios, size: 14),
        onTap: () async {
          await context.push('/farm-setup');
          ref.invalidate(farmerProfileProvider);
        },
      ),
    );
  }
}
