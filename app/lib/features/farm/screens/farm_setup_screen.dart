import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:go_router/go_router.dart';
import 'package:geolocator/geolocator.dart';
import '../../../core/network/api_helpers.dart';
import '../../../core/theme/app_theme.dart';
import '../../../providers/farmer_providers.dart';
import '../../../shared/widgets/app_back_button.dart';

const farmingTypes = <String, String>{
  'conventional': 'Conventional',
  'organic': 'Organic',
  'natural': 'Natural / Zero-budget',
  'integrated': 'Integrated (IPM)',
};

const irrigationMethods = <String, String>{
  'rainfed': 'Rain-fed (no irrigation)',
  'drip': 'Drip',
  'sprinkler': 'Sprinkler',
  'flood': 'Flood / Furrow',
  'canal': 'Canal',
  'borewell': 'Borewell / Tube well',
};

/// Farm setup: size, location, farming type and irrigation method.
/// Saved with PUT /api/farmer/profile/ (partial update).
class FarmSetupScreen extends ConsumerStatefulWidget {
  const FarmSetupScreen({super.key});

  @override
  ConsumerState<FarmSetupScreen> createState() => _FarmSetupScreenState();
}

class _FarmSetupScreenState extends ConsumerState<FarmSetupScreen> {
  final _sizeCtrl = TextEditingController();
  final _villageCtrl = TextEditingController();
  final _districtCtrl = TextEditingController();
  final _stateCtrl = TextEditingController();
  double? _lat;
  double? _lng;
  String? _farmingType;
  String? _irrigation;
  bool _saving = false;
  bool _locating = false;
  bool _loaded = false;
  String? _error;

  @override
  void dispose() {
    _sizeCtrl.dispose();
    _villageCtrl.dispose();
    _districtCtrl.dispose();
    _stateCtrl.dispose();
    super.dispose();
  }

  Future<void> _useGps() async {
    setState(() => _locating = true);
    try {
      var perm = await Geolocator.checkPermission();
      if (perm == LocationPermission.denied) {
        perm = await Geolocator.requestPermission();
      }
      if (perm == LocationPermission.denied ||
          perm == LocationPermission.deniedForever) {
        throw 'Location permission denied';
      }
      final pos = await Geolocator.getCurrentPosition();
      setState(() {
        _lat = pos.latitude;
        _lng = pos.longitude;
      });
    } catch (e) {
      if (mounted) {
        ScaffoldMessenger.of(context)
            .showSnackBar(SnackBar(content: Text('Could not get location: $e')));
      }
    } finally {
      if (mounted) setState(() => _locating = false);
    }
  }

  Future<void> _save() async {
    final size = double.tryParse(_sizeCtrl.text.trim());
    if (size == null || size <= 0) {
      setState(() => _error = 'Enter your farm size in acres.');
      return;
    }
    if (_villageCtrl.text.trim().isEmpty && _lat == null) {
      setState(() => _error = 'Enter your village/place or use GPS.');
      return;
    }
    if (_farmingType == null || _irrigation == null) {
      setState(() => _error = 'Choose a farming type and irrigation method.');
      return;
    }
    setState(() {
      _saving = true;
      _error = null;
    });
    try {
      await ref.read(farmerRepositoryProvider).updateFarmSetup({
        'farm_size': double.parse(size.toStringAsFixed(2)),
        if (_lat != null) 'gps_lat': double.parse(_lat!.toStringAsFixed(6)),
        if (_lng != null) 'gps_lng': double.parse(_lng!.toStringAsFixed(6)),
        'village': _villageCtrl.text.trim(),
        'district': _districtCtrl.text.trim(),
        'state': _stateCtrl.text.trim(),
        'farming_type': _farmingType,
        'irrigation_method': _irrigation,
      });
      ref.invalidate(farmerProfileProvider);
      ref.invalidate(weatherProvider);
      if (!mounted) return;
      ScaffoldMessenger.of(context)
          .showSnackBar(const SnackBar(content: Text('Farm details saved')));
      if (context.canPop()) {
        context.pop();
      } else {
        context.go('/home');
      }
    } catch (e) {
      if (mounted) setState(() => _error = extractApiErrorMessage(e));
    } finally {
      if (mounted) setState(() => _saving = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    // Pre-fill once from the existing profile.
    ref.watch(farmerProfileProvider).whenData((p) {
      if (_loaded) return;
      _loaded = true;
      _sizeCtrl.text = p.farmSize?.toString() ?? '';
      _villageCtrl.text = p.village;
      _districtCtrl.text = p.district;
      _stateCtrl.text = p.state;
      _lat = p.gpsLat;
      _lng = p.gpsLng;
      _farmingType = farmingTypes.containsKey(p.farmingType) ? p.farmingType : null;
      _irrigation =
          irrigationMethods.containsKey(p.irrigationMethod) ? p.irrigationMethod : null;
    });

    return Scaffold(
      backgroundColor: AppColors.surfaceWhite,
      appBar: AppBar(
        leading: const AppBackButton(color: Colors.white),
        title: const Text('Farm setup'),
        backgroundColor: AppColors.forestMid,
        foregroundColor: Colors.white,
      ),
      body: ListView(
        padding: const EdgeInsets.all(20),
        children: [
          const Text(
            'Tell us about your farm so plans, reminders and weather match your land.',
            style: TextStyle(color: AppColors.textMuted, fontSize: 13),
          ),
          const SizedBox(height: 20),
          TextField(
            controller: _sizeCtrl,
            keyboardType: const TextInputType.numberWithOptions(decimal: true),
            decoration: const InputDecoration(
              labelText: 'Farm size (acres)',
              prefixIcon: Icon(Icons.square_foot),
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 16),
          const Text('Location', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          TextField(
            controller: _villageCtrl,
            decoration: const InputDecoration(
              labelText: 'Village / place',
              prefixIcon: Icon(Icons.home_work_outlined),
              border: OutlineInputBorder(),
            ),
          ),
          const SizedBox(height: 10),
          Row(children: [
            Expanded(
              child: TextField(
                controller: _districtCtrl,
                decoration: const InputDecoration(
                    labelText: 'District', border: OutlineInputBorder()),
              ),
            ),
            const SizedBox(width: 10),
            Expanded(
              child: TextField(
                controller: _stateCtrl,
                decoration: const InputDecoration(
                    labelText: 'State', border: OutlineInputBorder()),
              ),
            ),
          ]),
          const SizedBox(height: 8),
          OutlinedButton.icon(
            onPressed: _locating ? null : _useGps,
            icon: const Icon(Icons.my_location, size: 18),
            label: Text(_lat != null
                ? 'GPS set (${_lat!.toStringAsFixed(3)}, ${_lng!.toStringAsFixed(3)}) - update'
                : (_locating ? 'Locating...' : 'Use my current GPS location')),
          ),
          const SizedBox(height: 20),
          const Text('Type of farming', style: TextStyle(fontWeight: FontWeight.bold)),
          const SizedBox(height: 8),
          Wrap(
            spacing: 8,
            runSpacing: 8,
            children: farmingTypes.entries
                .map((e) => ChoiceChip(
                      label: Text(e.value),
                      selected: _farmingType == e.key,
                      selectedColor: AppColors.limeAccent,
                      onSelected: (_) => setState(() => _farmingType = e.key),
                    ))
                .toList(),
          ),
          const SizedBox(height: 20),
          DropdownButtonFormField<String>(
            value: _irrigation,
            decoration: const InputDecoration(
              labelText: 'Irrigation method',
              prefixIcon: Icon(Icons.water_drop_outlined),
              border: OutlineInputBorder(),
            ),
            items: irrigationMethods.entries
                .map((e) => DropdownMenuItem(value: e.key, child: Text(e.value)))
                .toList(),
            onChanged: (v) => setState(() => _irrigation = v),
          ),
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(_error!, style: const TextStyle(color: Colors.red, fontSize: 12)),
          ],
          const SizedBox(height: 24),
          FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: AppColors.forestMid,
              padding: const EdgeInsets.symmetric(vertical: 14),
            ),
            onPressed: _saving ? null : _save,
            child: Text(_saving ? 'Saving...' : 'Save farm details'),
          ),
        ],
      ),
    );
  }
}
