import 'dart:convert';
import 'package:http/http.dart' as http;
import 'package:device_info_plus/device_info_plus.dart';
import 'package:shared_preferences/shared_preferences.dart';
import 'config.dart';
import 'models.dart';

class ApiClient {
  static final ApiClient _instance = ApiClient._();
  factory ApiClient() => _instance;
  ApiClient._();

  String? _deviceId;

  Future<String> get deviceId async {
    if (_deviceId != null) return _deviceId!;
    final prefs = await SharedPreferences.getInstance();
    _deviceId = prefs.getString('device_id');
    if (_deviceId == null) {
      final info = DeviceInfoPlugin();
      final android = await info.androidInfo;
      _deviceId = android.id;
      await prefs.setString('device_id', _deviceId!);
    }
    return _deviceId!;
  }

  Future<Map<String, String>> get _headers async => {
        'Content-Type': 'application/json',
        'X-Device-ID': await deviceId,
      };

  // ── Products ──────────────────────────────────────────────────────────────

  Future<List<Product>> fetchProducts({String? category}) async {
    final uri = Uri.parse('$kApiBaseUrl/products/').replace(
      queryParameters: category != null ? {'category': category} : null,
    );
    final res = await http.get(uri, headers: await _headers);
    _check(res);
    final list = jsonDecode(res.body) as List;
    return list.map((e) => Product.fromJson(e)).toList();
  }

  // ── Availability ──────────────────────────────────────────────────────────

  Future<Availability> fetchAvailability(int productId, int storeId) async {
    final uri = Uri.parse('$kApiBaseUrl/products/$productId/availability')
        .replace(queryParameters: {'store_id': '$storeId'});
    final res = await http.get(uri, headers: await _headers);
    _check(res);
    return Availability.fromJson(jsonDecode(res.body));
  }

  // ── Votes ─────────────────────────────────────────────────────────────────

  /// Returns null on success, or an error string.
  Future<String?> submitVote({
    required int productId,
    required int storeId,
    required int vote, // 1 = YES, 0 = NO
  }) async {
    final id = await deviceId;
    final uri = Uri.parse('$kApiBaseUrl/votes/').replace(
      queryParameters: {'device_id': id},
    );
    final res = await http.post(
      uri,
      headers: await _headers,
      body: jsonEncode({
        'product_id': productId,
        'store_id': storeId,
        'vote': vote,
      }),
    );
    if (res.statusCode == 201) return null;
    if (res.statusCode == 409) return 'You already voted for this product today.';
    return 'Error: ${res.statusCode}';
  }

  // ── Admin ─────────────────────────────────────────────────────────────────

  Future<List<Product>> fetchInactiveProducts() async {
    final uri = Uri.parse('$kApiBaseUrl/admin/products/inactive');
    final res = await http.get(uri, headers: {
      ...await _headers,
      'X-Admin-Token': kAdminToken,
    });
    _check(res);
    final list = jsonDecode(res.body) as List;
    return list.map((e) => Product.fromJson(e)).toList();
  }

  /// Returns null on success, or an error string.
  Future<String?> reactivateProduct(int productId, {String? notes}) async {
    final uri = Uri.parse('$kApiBaseUrl/admin/products/$productId/reactivate');
    final res = await http.post(
      uri,
      headers: {
        ...await _headers,
        'X-Admin-Token': kAdminToken,
      },
      body: jsonEncode({'notes': notes}),
    );
    if (res.statusCode == 200) return null;
    return 'Error: ${res.statusCode}';
  }

  void _check(http.Response res) {
    if (res.statusCode >= 400) {
      throw Exception('API error ${res.statusCode}: ${res.body}');
    }
  }
}
