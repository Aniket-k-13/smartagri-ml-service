import 'dart:async';
import 'package:dio/dio.dart';
import 'package:flutter/widgets.dart';
import 'package:flutter_secure_storage/flutter_secure_storage.dart';
import 'package:go_router/go_router.dart';
import '../config/app_config.dart';

/// A [GlobalKey] for the root [Navigator]. Wire this into [MaterialApp.router]
/// (or GoRouter's navigatorKey) so the API client can redirect to /login from
/// outside the widget tree when the session can no longer be refreshed.
final GlobalKey<NavigatorState> navigatorKey = GlobalKey<NavigatorState>();

/// Wraps Dio with base URL + auth header injection + silent JWT refresh.
/// Every repository should go through this — never instantiate Dio directly.
class ApiClient {
  ApiClient._internal() {
    _dio = Dio(
      BaseOptions(
        baseUrl: AppConfig.apiBaseUrl,
        connectTimeout: AppConfig.connectTimeout,
        receiveTimeout: AppConfig.receiveTimeout,
        headers: {'Accept': 'application/json'},
      ),
    );

    // Separate client for the refresh call so it never hits our own
    // interceptor (which would loop on a 401).
    _refreshDio = Dio(
      BaseOptions(
        baseUrl: AppConfig.apiBaseUrl,
        connectTimeout: AppConfig.connectTimeout,
        receiveTimeout: AppConfig.receiveTimeout,
        headers: {'Accept': 'application/json'},
      ),
    );

    _dio.interceptors.add(
      InterceptorsWrapper(
        onRequest: (options, handler) async {
          final token = await _storage.read(key: _accessKey);
          if (token != null) {
            options.headers['Authorization'] = 'Bearer $token';
          }
          handler.next(options);
        },
        onError: (error, handler) async {
          final status = error.response?.statusCode;
          final req = error.requestOptions;

          // Wrong credentials on login/refresh are not an expired session.
          final isAuthCall = req.path.contains('/accounts/login');
          if (status != 401 || isAuthCall) {
            return handler.next(error);
          }

          final refreshed = await _tryRefresh();
          if (!refreshed) {
            await _expireSession();
            return handler.next(error);
          }

          // Multipart bodies (photo uploads) are consumed after the first
          // send and cannot be replayed. The token is refreshed now, so the
          // user's next attempt succeeds.
          if (req.data is FormData || req.extra['retried'] == true) {
            return handler.next(error);
          }

          req.extra['retried'] = true;
          req.headers['Authorization'] =
              'Bearer ${await _storage.read(key: _accessKey)}';
          try {
            final response = await _dio.fetch(req);
            return handler.resolve(response);
          } on DioException catch (e) {
            return handler.next(e);
          }
        },
      ),
    );
  }

  static final ApiClient instance = ApiClient._internal();

  static const _accessKey = 'jwt_token';
  static const _refreshKey = 'jwt_refresh_token';

  late final Dio _dio;
  late final Dio _refreshDio;
  final _storage = const FlutterSecureStorage();
  Future<bool>? _refreshing;

  Dio get dio => _dio;

  Future<void> saveToken(String token) =>
      _storage.write(key: _accessKey, value: token);

  /// Persist both tokens returned by POST /api/accounts/login/.
  Future<void> saveSession({required String access, String? refresh}) async {
    await _storage.write(key: _accessKey, value: access);
    if (refresh != null) {
      await _storage.write(key: _refreshKey, value: refresh);
    }
  }

  Future<void> clearToken() async {
    await _storage.delete(key: _accessKey);
    await _storage.delete(key: _refreshKey);
  }

  /// True if any stored credentials exist (they may still be expired —
  /// the first API call will refresh or reject them).
  Future<bool> hasSession() async {
    final access = await _storage.read(key: _accessKey);
    final refresh = await _storage.read(key: _refreshKey);
    return (access != null && access.isNotEmpty) ||
        (refresh != null && refresh.isNotEmpty);
  }

  /// POST /api/accounts/login/refresh/ — shared so concurrent 401s trigger
  /// only one refresh request.
  Future<bool> _tryRefresh() {
    return _refreshing ??= _doRefresh().whenComplete(() => _refreshing = null);
  }

  Future<bool> _doRefresh() async {
    try {
      final refresh = await _storage.read(key: _refreshKey);
      if (refresh == null || refresh.isEmpty) return false;
      final res = await _refreshDio
          .post('/accounts/login/refresh/', data: {'refresh': refresh});
      final data = res.data;
      if (data is! Map || data['access'] is! String) return false;
      await _storage.write(key: _accessKey, value: data['access'] as String);
      // Present only if the backend rotates refresh tokens.
      if (data['refresh'] is String) {
        await _storage.write(key: _refreshKey, value: data['refresh'] as String);
      }
      return true;
    } catch (_) {
      return false;
    }
  }

  Future<void> _expireSession() async {
    await clearToken();
    final context = navigatorKey.currentContext;
    if (context != null && context.mounted) {
      GoRouter.of(context).go('/login');
    }
  }
}
