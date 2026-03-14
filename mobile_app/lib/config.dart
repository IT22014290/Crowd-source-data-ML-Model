/// USB mode (adb reverse): use localhost — traffic tunnels through the USB cable.
/// WiFi mode: use your Mac's local IP, e.g. http://192.168.8.102:8000
const String kApiBaseUrl = 'http://localhost:8000';

/// Admin token — must match the value in docker-compose.yml / seed.sql
const String kAdminToken = 'super-secret-admin-token';
