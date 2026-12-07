# LibTrack - Sistem Manajemen Perpustakaan

Aplikasi web
mata kuliah Komputasi Awan dan Terdistribusi.
Data **hardcoded di memori** (`backend/data.py`), tanpa database. Komunikasi front-end -> back-end memakai HTTP + JSON.

## Struktur

- `backend/` : Flask REST API (`app.py`, `data.py`)
- `frontend/` : HTML + CSS + JavaScript (SPA, tanpa build)
- `deploy/` : skrip bash untuk EC2 (`setup_ec2.sh`, `libtrack-info.sh`)

## Menjalankan lokal

```bash
cd backend && pip install -r requirements.txt && python app.py      # http://localhost:5000
cd frontend && python -m http.server 8080                           # http://localhost:8080
```

Login demo (Petugas): `admin@libtrack.com` / `admin123`. Akun baru bisa dibuat lewat halaman Register.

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

## Deploy ke EC2 (Ubuntu)

Ubah `REPO_URL` di `deploy/setup_ec2.sh`, lalu jalankan sebagai root (atau tempel ke _User Data_). Set `SECRET_KEY` sama di semua instance bila memakai lebih dari satu server.
