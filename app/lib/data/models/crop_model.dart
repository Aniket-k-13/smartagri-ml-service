import '../../core/utils/flexible_parsing.dart';

class Crop {
  final int id;
  final String name;
  final String description;
  // NEW (backend change required) — all optional so the app works before
  // the backend exposes them.
  final String season; // kharif | rabi | zaid | perennial
  final String category;
  final int? durationDays;
  final String waterNeed; // low | medium | high
  final String soilSuitability;
  final List<String> sustainabilityTips;
  final String sustainabilitySummary;

  Crop({
    required this.id,
    required this.name,
    required this.description,
    this.season = '',
    this.category = '',
    this.durationDays,
    this.waterNeed = '',
    this.soilSuitability = '',
    this.sustainabilityTips = const [],
    this.sustainabilitySummary = '',
  });

  factory Crop.fromJson(Map<String, dynamic> json) => Crop(
        id: json['id'] as int,
        name: json['name'] as String,
        description: json['description'] as String? ?? '',
        season: json['season'] as String? ?? '',
        category: json['category'] as String? ?? '',
        durationDays: json['duration_days'] as int?,
        waterNeed: json['water_need'] as String? ?? '',
        soilSuitability: json['soil_suitability'] as String? ?? '',
        sustainabilityTips: (json['sustainability_tips'] as List<dynamic>? ?? [])
            .map((e) => e.toString())
            .toList(),
        sustainabilitySummary: json['sustainability_summary'] as String? ?? '',
      );
}

class CropStage {
  final int id;
  final String stageName;
  final int dayStart;
  final int dayEnd;
  final DateTime? startDate;
  final DateTime? endDate;
  final List<StageProduct> products;
  /// NEW (optional): 1..7 growth visual this stage maps to.
  final int? visualStage;
  /// NEW (optional): what the farmer should do in this stage.
  final String description;

  CropStage({
    required this.id,
    required this.stageName,
    required this.dayStart,
    required this.dayEnd,
    this.startDate,
    this.endDate,
    required this.products,
    this.visualStage,
    this.description = '',
  });

  factory CropStage.fromJson(Map<String, dynamic> json) => CropStage(
        id: json['id'] as int,
        stageName: json['stage_name'] as String,
        dayStart: json['day_start'] as int,
        dayEnd: json['day_end'] as int,
        startDate: json['start_date'] != null
            ? DateTime.tryParse(json['start_date'] as String)
            : null,
        endDate: json['end_date'] != null
            ? DateTime.tryParse(json['end_date'] as String)
            : null,
        products: (json['products'] as List<dynamic>? ?? [])
            .map((p) => StageProduct.fromJson(p as Map<String, dynamic>))
            .toList(),
        visualStage: json['visual_stage'] as int?,
        description: json['description'] as String? ?? '',
      );
}

class StageProduct {
  final int id;
  final String name;
  final String description;
  final double? dosageAmount;
  final String dosageUnit;
  final double? perAcreAmount;

  StageProduct({
    required this.id,
    required this.name,
    required this.description,
    required this.dosageAmount,
    required this.dosageUnit,
    required this.perAcreAmount,
  });

  /// Matches apps/crops/serializers.py::StageProductPlanSerializer exactly:
  /// {id, name, description, dosage_amount, dosage_unit, per_acre_amount}
  factory StageProduct.fromJson(Map<String, dynamic> json) => StageProduct(
        id: json['id'] as int,
        name: json['name'] as String,
        description: json['description'] as String? ?? '',
        dosageAmount: parseFlexibleDouble(json['dosage_amount']),
        dosageUnit: json['dosage_unit'] as String? ?? '',
        perAcreAmount: parseFlexibleDouble(json['per_acre_amount']),
      );
}
