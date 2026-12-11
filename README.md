# LibTrack - Sistem Manajemen Perpustakaan

Aplikasi web
mata kuliah Komputasi Awan dan Terdistribusi.
Data **hardcoded di memori** (`backend/data.py`), tanpa database. Komunikasi front-end -> back-end memakai HTTP + JSON.

## Struktur

- `backend/` : Flask REST API (`app.py`, `config.py`, `data.py`)
- `frontend/` : HTML + CSS + JavaScript (SPA, tanpa build)
- `deploy/` : skrip bash untuk EC2 (`setup_ec2.sh`, `libtrack-info.sh`)

## Menjalankan lokal

```bash
# Back-end (http://localhost:5000)
cd backend
python -m venv venv && source venv/bin/activate      # Windows: venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                  # sesuaikan nilainya bila perlu
python app.py

# Front-end (http://localhost:8080)
cd frontend
cp js/config.example.js js/config.js                  # atur API_BASE
python -m http.server 8080                            # atau: npm install && npm start
```

Login demo (Petugas, hanya pada development): `admin@libtrack.com` / `admin123`.
Pengujian: `pip install -r requirements-dev.txt && pytest` (dari folder `backend`).

## Penerapan Twelve-Factor App

| Faktor | Penerapan pada proyek |
| ------ | --------------------- |
| I. Codebase | Satu repositori Git untuk seluruh sistem. Lingkungan development, staging, dan production dibangun dari kode yang sama; perbedaannya hanya pada konfigurasi. |
| II. Dependencies | Back-end: `backend/requirements.txt` (versi dikunci) dipasang di virtualenv. Front-end: `frontend/package.json`. Tidak ada paket yang diandalkan dari sistem secara implisit. |
| III. Config | Semua nilai yang berbeda antar-lingkungan dibaca dari environment variable lewat `backend/config.py`. Contoh nilai ada di `backend/.env.example`; berkas `.env` dan `frontend/js/config.js` tidak di-commit. |

Variabel konfigurasi back-end:

| Variabel | Fungsi | Bawaan (development) |
| -------- | ------ | -------------------- |
| `APP_ENV` | `development`, `staging`, atau `production` | `development` |
| `SECRET_KEY` | Kunci penandatangan token (wajib, min. 32 karakter pada production) | dibangkitkan untuk dev |
| `PORT`, `HOST` | Alamat dengar server | `5000`, `0.0.0.0` |
| `CORS_ORIGINS` | Daftar origin front-end, dipisah koma | `*` |
| `LOAN_DAYS`, `FINE_PER_DAY` | Lama pinjam (hari) dan denda per hari | `7`, `1000` |
| `TOKEN_MAX_AGE_HOURS` | Masa berlaku token | `8` |
| `ADMIN_NAME`, `ADMIN_EMAIL`, `ADMIN_PASSWORD` | Akun Petugas awal (wajib pada production) | akun demo |

Pada production, aplikasi menolak berjalan bila `SECRET_KEY`, `ADMIN_EMAIL`, atau `ADMIN_PASSWORD` belum diatur.

## Endpoint utama

| Method                   | Endpoint                            | Fungsi                                        |
| ------------------------ | ----------------------------------- | --------------------------------------------- |
| POST                     | /api/auth/register, /api/auth/login | Daftar / masuk (token bertanda tangan)        |
| GET                      | /api/dashboard                      | Ringkasan statistik                           |
| GET/POST, GET/PUT/DELETE | /api/books, /api/books/<id>         | CRUD buku (`?q=` cari)                        |
| GET/POST, GET/PUT/DELETE | /api/members, /api/members/<id>     | CRUD anggota                                  |
| GET                      | /api/members/<id>/loans             | Riwayat pinjam anggota                        |
| GET/POST, GET/PUT/DELETE | /api/loans, /api/loans/<id>         | CRUD peminjaman                               |
| POST                     | /api/loans/borrow                   | Pinjam (Book + Member + Loan)                 |
| POST                     | /api/loans/<id>/return              | Kembalikan + denda Rp1.000/hari (Loan + Book) |
| GET                      | /api/loans/overdue                  | Laporan keterlambatan                         |
| GET                      | /health                             | Health check untuk Load Balancer              |

Semua endpoint `/api/*` butuh header `Authorization: Bearer <token>`; operasi tulis hanya untuk peran Petugas.

## Deploy ke Vercel (2 Project: Front-end & Back-end)

- **Project Back-end** (Root Directory: `backend`):
  - Untuk mode production ketat, atur Environment Variables: `APP_ENV=production`, `SECRET_KEY` (min. 32 karakter), `ADMIN_EMAIL`, `ADMIN_PASSWORD`, dan `CORS_ORIGINS` (URL front-end Vercel).
- **Project Front-end** (Root Directory: `frontend`):
  - `frontend/vercel.json` menjalankan `npm run build` yang membentuk `js/config.js` dari environment variable `API_BASE` dan menyajikan direktori `.`.
  - Atur Environment Variable: `API_BASE` = URL back-end Vercel (mis. `https://libtrack-api-phi.vercel.app`).

## Deploy ke EC2 (Ubuntu)

Jalankan sebagai root (atau tempel ke _User Data_) dengan konfigurasi dari environment:

```bash
sudo REPO_URL=https://github.com/wibotron/libtrack.git \
     ADMIN_EMAIL=petugas@contoh.com ADMIN_PASSWORD='<kata-sandi-kuat>' \
     bash deploy/setup_ec2.sh
```

`SECRET_KEY` dibangkitkan acak bila tidak diberikan dan disimpan di `/etc/libtrack.env` (izin 600). Bila memakai lebih dari satu instance di belakang load balancer, berikan `SECRET_KEY` yang sama pada semuanya. Opsional: `API_BASE` (alamat API untuk front-end) dan `CORS_ORIGINS`.
