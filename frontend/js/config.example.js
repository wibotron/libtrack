// Salin menjadi config.js (berkas itu tidak masuk repositori) lalu sesuaikan per lingkungan.
//   Lokal (development)      : "http://localhost:5000"
//   Server dengan Nginx proxy: ""  (same-origin, Nginx meneruskan /api ke backend)
//   Lingkungan lain          : alamat dasar API, mis. "https://api.contoh.com"
window.API_BASE = "http://localhost:5000";
