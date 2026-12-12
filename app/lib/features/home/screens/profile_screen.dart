import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:geolocator/geolocator.dart';
import '../../../core/theme/app_theme.dart';
import '../../../data/models/farmer_model.dart';
import '../../../providers/farmer_providers.dart';
import '../../../providers/notification_providers.dart';
import '../../../shared/widgets/app_back_button.dart';
import '../../farm/screens/farm_setup_screen.dart';

class ProfileScreen extends ConsumerStatefulWidget {
  /// Called by the back arrow (Home passes a callback that returns to the Home tab).
  final VoidCallback? onBack;
  const ProfileScreen({super.key, this.onBack});

  @override
  ConsumerState<ProfileScreen> createState() => _ProfileScreenState();
}

class _ProfileScreenState extends ConsumerState<ProfileScreen> {
  bool _isEditing = false;
  bool _isSaving = false;
  String? _errorMessage;

  final _farmSizeController = TextEditingController();
  final _soilPhController = TextEditingController();
  final _soilNController = TextEditingController();
  final _soilPController = TextEditingController();
  final _soilKController = TextEditingController();
  final _latController = TextEditingController();
  final _lngController = TextEditingController();

  void _populateControllers(FarmerProfile profile) {
    _farmSizeController.text = profile.farmSize?.toString() ?? '';
    _soilPhController.text = profile.soilPh?.toString() ?? '';
    _soilNController.text = profile.soilN?.toString() ?? '';
    _soilPController.text = profile.soilP?.toString() ?? '';
    _soilKController.text = profile.soilK?.toString() ?? '';
    _latController.text = profile.gpsLat?.toString() ?? '';
    _lngController.text = profile.gpsLng?.toString() ?? '';
  }

  Future<void> _fetchCurrentLocation() async {
    try {
      LocationPermission permission = await Geolocator.checkPermission();
      if (permission == LocationPermission.denied) {
        permission = await Geolocator.requestPermission();
        if (permission == LocationPermission.denied) return;
      }
      final pos = await Geolocator.getCurrentPosition(
        desiredAccuracy: LocationAccuracy.high,
      );
      setState(() {
        _latController.text = pos.latitude.toStringAsFixed(6);
        _lngController.text = pos.longitude.toStringAsFixed(6);
      });
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context).showSnackBar(
          SnackBar(content: Text('Failed to get location: $e')),
        );
      }
    }
  }

  Future<void> _saveProfile(FarmerProfile currentProfile) async {
    setState(() {
      _isSaving = true;
      _errorMessage = null;
    });

    try {
      final updated = FarmerProfile(
        id: currentProfile.id,
        name: currentProfile.name,
        phone: currentProfile.phone,
        farmSize: double.tryParse(_farmSizeController.text.trim()),
        soilPh: double.tryParse(_soilPhController.text.trim()),
        soilN: double.tryParse(_soilNController.text.trim()),
        soilP: double.tryParse(_soilPController.text.trim()),
        soilK: double.tryParse(_soilKController.text.trim()),
        gpsLat: double.tryParse(_latController.text.trim()),
        gpsLng: double.tryParse(_lngController.text.trim()),
        soilTestedOn: currentProfile.soilTestedOn,
      );

      final repo = ref.read(farmerRepositoryProvider);
      await repo.updateProfile(updated);
      ref.invalidate(farmerProfileProvider);

      if (mounted) {
        setState(() => _isEditing = false);
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Profile updated successfully!')),
        );
      }
    } catch (e) {
      if (mounted) {
        setState(() => _errorMessage = e.toString());
      }
    } finally {
      if (mounted) setState(() => _isSaving = false);
    }
  }

  Future<void> _handleLogout() async {
    final confirm = await showDialog<bool>(
      context: context,
      builder: (ctx) => AlertDialog(
        title: const Text('Log out'),
        content: const Text('Are you sure you want to log out of your account?'),
        actions: [
          TextButton(
            onPressed: () => Navigator.of(ctx).pop(false),
            child: const Text('Cancel'),
          ),
          FilledButton(
            style: FilledButton.styleFrom(backgroundColor: Colors.red),
            onPressed: () => Navigator.of(ctx).pop(true),
            child: const Text('Log out'),
          ),
        ],
      ),
    );

    if (confirm == true && mounted) {
      final authRepo = ref.read(authRepositoryProvider);
      await authRepo.logout();
      // These providers are not autoDispose: without invalidating them, the next
      // person to log in on this device would briefly see the previous user's
      // name, profile and crop plans.
      ref.invalidate(currentUserProvider);
      ref.invalidate(farmerProfileProvider);
      ref.invalidate(farmerPlansProvider);
      ref.invalidate(unreadNotificationCountProvider);
      if (mounted) context.go('/login');
    }
  }

  @override
  void dispose() {
    _farmSizeController.dispose();
    _soilPhController.dispose();
    _soilNController.dispose();
    _soilPController.dispose();
    _soilKController.dispose();
    _latController.dispose();
    _lngController.dispose();
    super.dispose();
  }

  @override
  Widget build(BuildContext context) {
    final profileAsync = ref.watch(farmerProfileProvider);
    final userAsync = ref.watch(currentUserProvider);

    return Scaffold(
      backgroundColor: AppColors.surfaceWhite,
      appBar: AppBar(
        leading: AppBackButton(color: Colors.white, onPressed: widget.onBack),
        title: const Text('Farmer Profile'),
        backgroundColor: AppColors.forestMid,
        foregroundColor: Colors.white,
        actions: [
          if (!_isEditing)
            IconButton(
              icon: const Icon(Icons.edit_outlined),
              tooltip: 'Edit Profile',
              onPressed: () {
                profileAsync.whenData((p) => _populateControllers(p));
                setState(() => _isEditing = true);
              },
            )
          else
            IconButton(
              icon: const Icon(Icons.close),
              tooltip: 'Cancel',
              onPressed: () => setState(() => _isEditing = false),
            ),
        ],
      ),
      body: profileAsync.when(
        data: (profile) {
          final userName = userAsync.maybeWhen(
            data: (u) => '${u.firstName} ${u.lastName}'.trim().isNotEmpty
                ? '${u.firstName} ${u.lastName}'.trim()
                : (profile.name.isNotEmpty ? profile.name : u.email),
            orElse: () => profile.name.isNotEmpty ? profile.name : 'Farmer',
          );
          final userPhone = userAsync.maybeWhen(
            data: (u) => u.email,
            orElse: () => profile.phone,
          );

          return RefreshIndicator(
            onRefresh: () async {
              ref.invalidate(farmerProfileProvider);
              ref.invalidate(currentUserProvider);
            },
            child: SingleChildScrollView(
              padding: const EdgeInsets.all(16),
              child: Column(
                crossAxisAlignment: CrossAxisAlignment.stretch,
                children: [
                  // Profile Header
                  Center(
                    child: Column(
                      children: [
                        CircleAvatar(
                          radius: 36,
                          backgroundColor: AppColors.forestMid.withOpacity(0.15),
                          child: const Icon(Icons.person, size: 40, color: AppColors.forestMid),
                        ),
                        const SizedBox(height: 10),
                        Text(
                          userName,
                          style: const TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
                        ),
                        if (userPhone.isNotEmpty)
                          Text(
                            userPhone,
                            style: const TextStyle(color: AppColors.textMuted, fontSize: 13),
                          ),
                      ],
                    ),
                  ),
                  const SizedBox(height: 24),

                  if (_errorMessage != null)
                    Container(
                      padding: const EdgeInsets.all(12),
                      margin: const EdgeInsets.only(bottom: 16),
                      decoration: BoxDecoration(
                        color: Colors.red.shade50,
                        borderRadius: BorderRadius.circular(8),
                      ),
                      child: Text(
                        _errorMessage!,
                        style: const TextStyle(color: Colors.red, fontSize: 12),
                      ),
                    ),

                  // Farm Info Section
                  _SectionHeader(title: 'Farm Details', icon: Icons.landscape_outlined),
                  const SizedBox(height: 8),
                  Card(
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(16),
                      side: const BorderSide(color: Colors.black12),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        children: [
                          if (!_isEditing) ...[
                            _InfoRow(
                              label: 'Farm Size',
                              value: profile.farmSize != null ? '${profile.farmSize} acres' : 'Not specified',
                              icon: Icons.square_foot,
                            ),
                            const Divider(height: 20),
                            _InfoRow(
                              label: 'GPS Coordinates',
                              value: (profile.gpsLat != null && profile.gpsLng != null)
                                  ? '${profile.gpsLat!.toStringAsFixed(4)}, ${profile.gpsLng!.toStringAsFixed(4)}'
                                  : 'Not set',
                              icon: Icons.location_on_outlined,
                            ),
                            const Divider(height: 20),
                            _InfoRow(
                              label: 'Place',
                              value: [profile.village, profile.district, profile.state]
                                      .where((e) => e.isNotEmpty)
                                      .join(', ')
                                      .isEmpty
                                  ? 'Not set'
                                  : [profile.village, profile.district, profile.state]
                                      .where((e) => e.isNotEmpty)
                                      .join(', '),
                              icon: Icons.home_work_outlined,
                            ),
                            const Divider(height: 20),
                            _InfoRow(
                              label: 'Farming Type',
                              value: farmingTypes[profile.farmingType] ?? 'Not set',
                              icon: Icons.agriculture,
                            ),
                            const Divider(height: 20),
                            _InfoRow(
                              label: 'Irrigation',
                              value: irrigationMethods[profile.irrigationMethod] ?? 'Not set',
                              icon: Icons.water_drop_outlined,
                            ),
                            const SizedBox(height: 8),
                            Align(
                              alignment: Alignment.centerRight,
                              child: TextButton.icon(
                                onPressed: () async {
                                  await context.push('/farm-setup');
                                  ref.invalidate(farmerProfileProvider);
                                },
                                icon: const Icon(Icons.edit_location_alt_outlined, size: 18),
                                label: const Text('Edit farm setup'),
                              ),
                            ),
                          ] else ...[
                            TextField(
                              controller: _farmSizeController,
                              keyboardType: const TextInputType.numberWithOptions(decimal: true),
                              decoration: const InputDecoration(
                                labelText: 'Farm Size (acres)',
                                hintText: 'e.g. 5.5',
                              ),
                            ),
                            const SizedBox(height: 12),
                            Row(
                              children: [
                                Expanded(
                                  child: TextField(
                                    controller: _latController,
                                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                                    decoration: const InputDecoration(labelText: 'Latitude'),
                                  ),
                                ),
                                const SizedBox(width: 8),
                                Expanded(
                                  child: TextField(
                                    controller: _lngController,
                                    keyboardType: const TextInputType.numberWithOptions(decimal: true),
                                    decoration: const InputDecoration(labelText: 'Longitude'),
                                  ),
                                ),
                              ],
                            ),
                            const SizedBox(height: 8),
                            TextButton.icon(
                              onPressed: _fetchCurrentLocation,
                              icon: const Icon(Icons.my_location, size: 16),
                              label: const Text('Use current GPS location'),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ),

                  const SizedBox(height: 20),

                  // Soil Parameters Section
                  _SectionHeader(title: 'Soil Health Parameters', icon: Icons.biotech_outlined),
                  const SizedBox(height: 8),
                  Card(
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(16),
                      side: const BorderSide(color: Colors.black12),
                    ),
                    child: Padding(
                      padding: const EdgeInsets.all(16),
                      child: Column(
                        children: [
                          if (!_isEditing) ...[
                            _InfoRow(
                              label: 'Soil pH',
                              value: profile.soilPh?.toString() ?? 'Not tested',
                              icon: Icons.opacity,
                            ),
                            const Divider(height: 16),
                            _InfoRow(
                              label: 'Nitrogen (N)',
                              value: profile.soilN != null ? '${profile.soilN} kg/ha' : '—',
                              icon: Icons.eco_outlined,
                            ),
                            const Divider(height: 16),
                            _InfoRow(
                              label: 'Phosphorus (P)',
                              value: profile.soilP != null ? '${profile.soilP} kg/ha' : '—',
                              icon: Icons.eco_outlined,
                            ),
                            const Divider(height: 16),
                            _InfoRow(
                              label: 'Potassium (K)',
                              value: profile.soilK != null ? '${profile.soilK} kg/ha' : '—',
                              icon: Icons.eco_outlined,
                            ),
                          ] else ...[
                            TextField(
                              controller: _soilPhController,
                              keyboardType: const TextInputType.numberWithOptions(decimal: true),
                              decoration: const InputDecoration(
                                labelText: 'Soil pH (0 - 14)',
                                hintText: 'e.g. 6.5',
                              ),
                            ),
                            const SizedBox(height: 12),
                            TextField(
                              controller: _soilNController,
                              keyboardType: const TextInputType.numberWithOptions(decimal: true),
                              decoration: const InputDecoration(labelText: 'Nitrogen (N) kg/ha'),
                            ),
                            const SizedBox(height: 12),
                            TextField(
                              controller: _soilPController,
                              keyboardType: const TextInputType.numberWithOptions(decimal: true),
                              decoration: const InputDecoration(labelText: 'Phosphorus (P) kg/ha'),
                            ),
                            const SizedBox(height: 12),
                            TextField(
                              controller: _soilKController,
                              keyboardType: const TextInputType.numberWithOptions(decimal: true),
                              decoration: const InputDecoration(labelText: 'Potassium (K) kg/ha'),
                            ),
                          ],
                        ],
                      ),
                    ),
                  ),

                  const SizedBox(height: 24),

                  if (_isEditing)
                    FilledButton(
                      style: FilledButton.styleFrom(
                        backgroundColor: AppColors.forestMid,
                        padding: const EdgeInsets.symmetric(vertical: 14),
                        shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                      ),
                      onPressed: _isSaving ? null : () => _saveProfile(profile),
                      child: Text(_isSaving ? 'Saving...' : 'Save Profile Changes'),
                    ),

                  const SizedBox(height: 16),

                  // Records & Activity Section
                  _SectionHeader(title: 'Records & Activity', icon: Icons.history_edu_outlined),
                  const SizedBox(height: 8),
                  Card(
                    elevation: 0,
                    shape: RoundedRectangleBorder(
                      borderRadius: BorderRadius.circular(16),
                      side: const BorderSide(color: Colors.black12),
                    ),
                    child: ListTile(
                      contentPadding: const EdgeInsets.symmetric(horizontal: 16, vertical: 4),
                      leading: const CircleAvatar(
                        backgroundColor: AppColors.limeAccent,
                        child: Icon(Icons.photo_library_outlined, color: Colors.black87),
                      ),
                      title: const Text('Survey History', style: TextStyle(fontWeight: FontWeight.bold, fontSize: 14)),
                      subtitle: const Text('View saved plant scans & ML recommendations', style: TextStyle(fontSize: 12)),
                      trailing: const Icon(Icons.arrow_forward_ios, size: 16),
                      onTap: () => context.push('/history'),
                    ),
                  ),

                  const SizedBox(height: 24),

                  // Logout Button
                  OutlinedButton.icon(
                    style: OutlinedButton.styleFrom(
                      foregroundColor: Colors.red,
                      side: const BorderSide(color: Colors.red),
                      padding: const EdgeInsets.symmetric(vertical: 14),
                      shape: RoundedRectangleBorder(borderRadius: BorderRadius.circular(12)),
                    ),
                    onPressed: _handleLogout,
                    icon: const Icon(Icons.logout),
                    label: const Text('Log Out'),
                  ),
                ],
              ),
            ),
          );
        },
        loading: () => const Center(child: CircularProgressIndicator()),
        error: (err, _) => Center(
          child: Column(
            mainAxisAlignment: MainAxisAlignment.center,
            children: [
              Text('Failed to load profile: $err'),
              const SizedBox(height: 12),
              ElevatedButton(
                onPressed: () => ref.invalidate(farmerProfileProvider),
                child: const Text('Retry'),
              ),
            ],
          ),
        ),
      ),
    );
  }
}

class _SectionHeader extends StatelessWidget {
  final String title;
  final IconData icon;

  const _SectionHeader({required this.title, required this.icon});

  @override
  Widget build(BuildContext context) {
    return Row(
      children: [
        Icon(icon, size: 18, color: AppColors.forestMid),
        const SizedBox(width: 8),
        Text(
          title,
          style: const TextStyle(fontWeight: FontWeight.bold, fontSize: 14),
        ),
      ],
    );
  }
}

class _InfoRow extends StatelessWidget {
  final String label;
  final String value;
  final IconData icon;

  const _InfoRow({
    required this.label,
    required this.value,
    required this.icon,
  });

  @override
  Widget build(BuildContext context) {
    return Row(
      mainAxisAlignment: MainAxisAlignment.spaceBetween,
      children: [
        Row(
          children: [
            Icon(icon, size: 16, color: AppColors.textMuted),
            const SizedBox(width: 8),
            Text(label, style: const TextStyle(color: AppColors.textMuted, fontSize: 13)),
          ],
        ),
        Text(
          value,
          style: const TextStyle(fontWeight: FontWeight.w500, fontSize: 13),
        ),
      ],
    );
  }
}
