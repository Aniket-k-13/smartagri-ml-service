
class PlantObservation {
  final String imagePath;
  final String plantType;
  final DateTime plantedOn;
  final String soilType;
  final String soilCondition;
  final String temperature;
  final String weatherCondition;
  final String fertilizerUsed;
  final double? latitude;
  final double? longitude;
  final DateTime capturedAt;
  final String? healthStatus;

  const PlantObservation({
    required this.imagePath,
    required this.plantType,
    required this.plantedOn,
    required this.soilType,
    required this.soilCondition,
    required this.temperature,
    required this.weatherCondition,
    required this.fertilizerUsed,
    required this.latitude,
    required this.longitude,
    required this.capturedAt,
    this.healthStatus,
  });

  factory PlantObservation.fromJson(Map<String, dynamic> json) => PlantObservation(
        imagePath: json['image_path'] as String? ?? '',
        plantType: json['plant_type'] as String? ?? '',
        plantedOn: json['planted_on'] != null
            ? DateTime.parse(json['planted_on'] as String)
            : DateTime.now(),
        soilType: json['soil_type'] as String? ?? '',
        soilCondition: json['soil_condition'] as String? ?? '',
        temperature: json['temperature'] as String? ?? '',
        weatherCondition: json['weather_condition'] as String? ?? '',
        fertilizerUsed: json['fertilizer_used'] as String? ?? '',
        latitude: (json['latitude'] as num?)?.toDouble(),
        longitude: (json['longitude'] as num?)?.toDouble(),
        capturedAt: json['captured_at'] != null
            ? DateTime.parse(json['captured_at'] as String)
            : DateTime.now(),
        healthStatus: json['health_status'] as String?,
      );

  Map<String, dynamic> toJson() => {
        'image_path': imagePath,
        'plant_type': plantType,
        'planted_on': plantedOn.toIso8601String(),
        'soil_type': soilType,
        'soil_condition': soilCondition,
        'temperature': temperature,
        'weather_condition': weatherCondition,
        'fertilizer_used': fertilizerUsed,
        'latitude': latitude,
        'longitude': longitude,
        'captured_at': capturedAt.toIso8601String(),
        if (healthStatus != null) 'health_status': healthStatus,
      };
}
