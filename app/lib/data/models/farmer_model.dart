import '../../core/utils/flexible_parsing.dart';
import 'crop_model.dart';

/// Matches the Farmers table from the shared DB schema:
/// id, user_id, name, phone, gps_lat, gps_lng, farm_size,
/// soil_ph, soil_n, soil_p, soil_k, soil_tested_on
class FarmerProfile {
  final int id;
  final String name;
  final String phone;
  final double? gpsLat;
  final double? gpsLng;
  final double? farmSize;
  final double? soilPh;
  final double? soilN;
  final double? soilP;
  final double? soilK;
  final DateTime? soilTestedOn;
  // NEW (backend change required): location text + farming practice.
  final String village;
  final String district;
  final String state;
  final String farmingType; // conventional | organic | natural | integrated
  final String irrigationMethod; // rainfed | drip | sprinkler | flood | canal | borewell

  /// True once the farmer has filled the farm setup form.
  bool get isFarmSetupComplete =>
      farmSize != null && farmingType.isNotEmpty && irrigationMethod.isNotEmpty;

  FarmerProfile({
    required this.id,
    required this.name,
    required this.phone,
    this.gpsLat,
    this.gpsLng,
    this.farmSize,
    this.soilPh,
    this.soilN,
    this.soilP,
    this.soilK,
    this.soilTestedOn,
    this.village = '',
    this.district = '',
    this.state = '',
    this.farmingType = '',
    this.irrigationMethod = '',
  });

  factory FarmerProfile.fromJson(Map<String, dynamic> json) => FarmerProfile(
        id: json['id'] as int,
        name: json['name'] as String? ?? '',
        phone: json['phone'] as String? ?? '',
        gpsLat: parseFlexibleDouble(json['gps_lat']),
        gpsLng: parseFlexibleDouble(json['gps_lng']),
        farmSize: parseFlexibleDouble(json['farm_size']),
        soilPh: parseFlexibleDouble(json['soil_ph']),
        soilN: parseFlexibleDouble(json['soil_n']),
        soilP: parseFlexibleDouble(json['soil_p']),
        soilK: parseFlexibleDouble(json['soil_k']),
        soilTestedOn: json['soil_tested_on'] != null
            ? DateTime.tryParse(json['soil_tested_on'] as String)
            : null,
        village: json['village'] as String? ?? '',
        district: json['district'] as String? ?? '',
        state: json['state'] as String? ?? '',
        farmingType: json['farming_type'] as String? ?? '',
        irrigationMethod: json['irrigation_method'] as String? ?? '',
      );

  /// For PUT /api/farmer/profile/ — only send fields that changed if
  /// possible; this sends everything for simplicity.
  Map<String, dynamic> toJson() => {
        // name/phone are read-only on the backend (they live on the User
        // record), so they are intentionally not sent.
        // Rounded to the DB's DecimalField precision (gps 6dp, everything else 2dp).
        if (gpsLat != null) 'gps_lat': _round(gpsLat!, 6),
        if (gpsLng != null) 'gps_lng': _round(gpsLng!, 6),
        if (farmSize != null) 'farm_size': _round(farmSize!, 2),
        if (soilPh != null) 'soil_ph': _round(soilPh!, 2),
        if (soilN != null) 'soil_n': _round(soilN!, 2),
        if (soilP != null) 'soil_p': _round(soilP!, 2),
        if (soilK != null) 'soil_k': _round(soilK!, 2),
        if (village.isNotEmpty) 'village': village,
        if (district.isNotEmpty) 'district': district,
        if (state.isNotEmpty) 'state': state,
        if (farmingType.isNotEmpty) 'farming_type': farmingType,
        if (irrigationMethod.isNotEmpty) 'irrigation_method': irrigationMethod,
      };
}

/// Matches the FarmerCropPlans table:
/// id, farmer_id, crop_id, sowing_date, status, created_at
class FarmerCropPlan {
  final int id;
  final int cropId;
  final String cropName;
  final DateTime sowingDate;
  final String status; // "active" | "completed"
  final DateTime createdAt;
  final double? landAreaAcres;
  final DateTime? expectedHarvestDate;
  /// Populated by GET /api/farmer/plans/{id}/ (empty in the list endpoint).
  final List<CropStage> stages;

  FarmerCropPlan({
    required this.id,
    required this.cropId,
    required this.cropName,
    required this.sowingDate,
    required this.status,
    required this.createdAt,
    this.landAreaAcres,
    this.expectedHarvestDate,
    this.stages = const [],
  });

  bool get isActive => status == 'active';

  factory FarmerCropPlan.fromJson(Map<String, dynamic> json) {
    // Backend may return crop as a nested object or as crop_id + crop_name
    // flattened, depending on the serializer — handle both defensively.
    final cropObj = json['crop'] as Map<String, dynamic>?;
    return FarmerCropPlan(
      id: json['id'] as int,
      cropId: cropObj != null ? cropObj['id'] as int : json['crop_id'] as int,
      cropName: cropObj != null
          ? cropObj['name'] as String
          : json['crop_name'] as String? ?? '',
      sowingDate: DateTime.parse(json['sowing_date'] as String),
      status: json['status'] as String,
      createdAt: DateTime.parse(json['created_at'] as String),
      landAreaAcres: parseFlexibleDouble(json['land_area_acres']),
      expectedHarvestDate: json['expected_harvest_date'] != null
          ? DateTime.tryParse(json['expected_harvest_date'] as String)
          : null,
      stages: (json['stages'] as List<dynamic>? ?? [])
          .map((e) => CropStage.fromJson(e as Map<String, dynamic>))
          .toList(),
    );
  }

  /// For POST /api/farmer/plans/
  static Map<String, dynamic> createPayload({
    required int cropId,
    required DateTime sowingDate,
  }) =>
      {
        'crop_id': cropId,
        'sowing_date': sowingDate.toIso8601String().split('T').first,
      };
}

double _round(double v, int places) =>
    double.parse(v.toStringAsFixed(places));
