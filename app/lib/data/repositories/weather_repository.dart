import 'package:dio/dio.dart';
import '../models/weather_model.dart';

class WeatherRepository {
  final _dio = Dio(BaseOptions(
    connectTimeout: const Duration(seconds: 5),
    receiveTimeout: const Duration(seconds: 5),
  ));

  /// Calls Open-Meteo (free open-source weather API, no key required).
  Future<WeatherData> fetchWeather({
    required double latitude,
    required double longitude,
  }) async {
    try {
      final url =
          'https://api.open-meteo.com/v1/forecast?latitude=$latitude&longitude=$longitude&current=temperature_2m,relative_humidity_2m,wind_speed_10m';
      final res = await _dio.get(url);
      if (res.statusCode == 200 && res.data is Map<String, dynamic>) {
        return WeatherData.fromJson(res.data as Map<String, dynamic>);
      }
      return WeatherData.fallback();
    } catch (_) {
      return WeatherData.fallback();
    }
  }
}
