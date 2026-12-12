class WeatherData {
  final double temperature;
  final int humidity;
  final double windSpeed;

  const WeatherData({
    required this.temperature,
    required this.humidity,
    required this.windSpeed,
  });

  factory WeatherData.fromJson(Map<String, dynamic> json) {
    final current = json['current'] as Map<String, dynamic>? ?? {};
    return WeatherData(
      temperature: (current['temperature_2m'] as num?)?.toDouble() ?? 28.0,
      humidity: (current['relative_humidity_2m'] as num?)?.toInt() ?? 75,
      windSpeed: (current['wind_speed_10m'] as num?)?.toDouble() ?? 12.0,
    );
  }

  factory WeatherData.fallback() => const WeatherData(
        temperature: 28.5,
        humidity: 78,
        windSpeed: 11.0,
      );
}
