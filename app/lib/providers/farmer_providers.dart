import 'package:flutter_riverpod/flutter_riverpod.dart';
import '../data/models/farmer_model.dart';
import '../data/models/survey_submission_model.dart';
import '../data/models/weather_model.dart';
import '../data/repositories/farmer_repository.dart';
import '../data/repositories/auth_repository.dart';
import '../data/repositories/survey_repository.dart';
import '../data/repositories/weather_repository.dart';

final farmerRepositoryProvider = Provider((ref) => FarmerRepository());
final authRepositoryProvider = Provider((ref) => AuthRepository());
final surveyRepositoryProvider = Provider((ref) => SurveyRepository());
final weatherRepositoryProvider = Provider((ref) => WeatherRepository());

final farmerProfileProvider = FutureProvider<FarmerProfile>((ref) {
  return ref.read(farmerRepositoryProvider).fetchProfile();
});

final farmerPlansProvider = FutureProvider<List<FarmerCropPlan>>((ref) {
  return ref.read(farmerRepositoryProvider).fetchPlans();
});

final farmerPlanDetailProvider = FutureProvider.family<FarmerCropPlan, int>((ref, planId) {
  return ref.read(farmerRepositoryProvider).fetchPlanDetail(planId);
});

final currentUserProvider = FutureProvider<CurrentUser>((ref) {
  return ref.read(authRepositoryProvider).getCurrentUser();
});

final weatherProvider = FutureProvider<WeatherData>((ref) async {
  final profileAsync = await ref.watch(farmerProfileProvider.future);
  final lat = profileAsync.gpsLat ?? 18.520430;
  final lng = profileAsync.gpsLng ?? 73.856744;
  return ref.read(weatherRepositoryProvider).fetchWeather(
        latitude: lat,
        longitude: lng,
      );
});


/// The farmer's own scans with ML result + supervisor review. Empty until
/// the backend exposes GET /api/survey/my-submissions/.
final mySubmissionsProvider = FutureProvider.autoDispose<List<MySubmission>>((ref) {
  return ref.read(surveyRepositoryProvider).fetchMySubmissions();
});
