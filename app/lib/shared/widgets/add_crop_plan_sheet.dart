import 'package:flutter/material.dart';
import 'package:flutter_riverpod/flutter_riverpod.dart';
import 'package:intl/intl.dart';
import '../../core/theme/app_theme.dart';
import '../../providers/crop_providers.dart';
import '../../providers/farmer_providers.dart';

/// Opens the "Start a New Crop Plan" bottom sheet. Pass [cropId] to
/// pre-select a crop (used by the crop guide's "Start this crop" button).
Future<void> showAddCropPlanSheet(BuildContext context, {int? cropId}) {
  return showModalBottomSheet(
    context: context,
    isScrollControlled: true,
    shape: const RoundedRectangleBorder(
      borderRadius: BorderRadius.vertical(top: Radius.circular(24)),
    ),
    builder: (ctx) => AddCropPlanSheet(initialCropId: cropId),
  );
}

class AddCropPlanSheet extends ConsumerStatefulWidget {
  final int? initialCropId;
  const AddCropPlanSheet({super.key, this.initialCropId});

  @override
  ConsumerState<AddCropPlanSheet> createState() => AddCropPlanSheetState();
}

class AddCropPlanSheetState extends ConsumerState<AddCropPlanSheet> {
  late int? _selectedCropId = widget.initialCropId;
  DateTime _sowingDate = DateTime.now();
  bool _isSubmitting = false;
  String? _error;

  Future<void> _submitPlan() async {
    if (_selectedCropId == null) {
      setState(() => _error = 'Please select a crop.');
      return;
    }

    setState(() {
      _isSubmitting = true;
      _error = null;
    });

    try {
      final repo = ref.read(farmerRepositoryProvider);
      await repo.createPlan(
        cropId: _selectedCropId!,
        sowingDate: _sowingDate,
      );
      ref.invalidate(farmerPlansProvider);

      if (mounted) {
        Navigator.of(context).pop();
        ScaffoldMessenger.of(context).showSnackBar(
          const SnackBar(content: Text('Crop plan created successfully!')),
        );
      }
    } catch (e) {
      if (mounted) setState(() => _error = e.toString());
    } finally {
      if (mounted) setState(() => _isSubmitting = false);
    }
  }

  @override
  Widget build(BuildContext context) {
    final cropsAsync = ref.watch(cropListProvider);
    final dateFormat = DateFormat('MMM d, yyyy');

    return Padding(
      padding: EdgeInsets.only(
        left: 20,
        right: 20,
        top: 24,
        bottom: MediaQuery.of(context).viewInsets.bottom + 24,
      ),
      child: Column(
        mainAxisSize: MainAxisSize.min,
        crossAxisAlignment: CrossAxisAlignment.stretch,
        children: [
          Row(
            mainAxisAlignment: MainAxisAlignment.spaceBetween,
            children: [
              const Text(
                'Start a New Crop Plan',
                style: TextStyle(fontSize: 18, fontWeight: FontWeight.bold),
              ),
              IconButton(
                icon: const Icon(Icons.close),
                onPressed: () => Navigator.of(context).pop(),
              ),
            ],
          ),
          const SizedBox(height: 16),
          cropsAsync.when(
            data: (crops) => DropdownButtonFormField<int>(
              value: _selectedCropId,
              decoration: const InputDecoration(
                labelText: 'Select Crop',
                border: OutlineInputBorder(),
              ),
              items: crops.map((c) {
                return DropdownMenuItem(value: c.id, child: Text(c.name));
              }).toList(),
              onChanged: (val) => setState(() => _selectedCropId = val),
            ),
            loading: () => const LinearProgressIndicator(),
            error: (err, _) => Text(
              'Could not load crops: $err',
              style: const TextStyle(color: Colors.red, fontSize: 12),
            ),
          ),
          const SizedBox(height: 16),
          ListTile(
            shape: RoundedRectangleBorder(
              borderRadius: BorderRadius.circular(8),
              side: const BorderSide(color: Colors.black26),
            ),
            title: const Text('Sowing Date', style: TextStyle(fontSize: 14)),
            subtitle: Text(
              dateFormat.format(_sowingDate),
              style: const TextStyle(fontWeight: FontWeight.bold, color: AppColors.forestMid),
            ),
            trailing: const Icon(Icons.calendar_month),
            onTap: () async {
              final picked = await showDatePicker(
                context: context,
                initialDate: _sowingDate,
                firstDate: DateTime(2020),
                lastDate: DateTime(2030),
              );
              if (picked != null) {
                setState(() => _sowingDate = picked);
              }
            },
          ),
          if (_error != null) ...[
            const SizedBox(height: 12),
            Text(_error!, style: const TextStyle(color: Colors.red, fontSize: 12)),
          ],
          const SizedBox(height: 20),
          FilledButton(
            style: FilledButton.styleFrom(
              backgroundColor: AppColors.forestMid,
              padding: const EdgeInsets.symmetric(vertical: 14),
            ),
            onPressed: _isSubmitting ? null : _submitPlan,
            child: Text(_isSubmitting ? 'Creating Plan...' : 'Confirm & Start Plan'),
          ),
        ],
      ),
    );
  }
}

