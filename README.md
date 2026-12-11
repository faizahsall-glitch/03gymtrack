# GYMTRACK (Flask + SQLite)

Prototype aplikasi GYMTRACK: crowd tracking, status kebersihan/ketersediaan alat, check-in, Muscle Points,
reward voucher, dan dashboard owner. Data tersimpan di `gymtrack.db` (dibuat otomatis).

## Jalankan di VS Code
    pip install -r requirements.txt
    python main.py
Buka http://localhost:5000

## Struktur
- `main.py`            route Flask (halaman + API JSON)
- `database/db.py`     skema SQLite + data contoh
- `models/`            query database per tabel
- `services/`          logika bisnis (kepadatan, check-in, poin, status alat)
- `templates/`, `static/`  tampilan (liquid glass)

Reset data: hentikan server, hapus `gymtrack.db`, jalankan lagi.
Semua nama gym dan angka di data awal adalah contoh.

## Deploy (Render.com, gratis)
1. Upload folder ini ke repo GitHub.
2. Render > New > Web Service > pilih repo.
3. Name: gymtrackkel3 | Build: pip install -r requirements.txt | Start: gunicorn main:app --workers 1
4. Deploy. Link publik: https://gymtrackkel3.onrender.com (jika nama masih tersedia)
Catatan: di paket gratis, data SQLite bisa reset saat server restart/tidur.
