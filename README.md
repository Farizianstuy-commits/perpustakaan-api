# 📚 Perpustakaan Mini API

Proyek tugas: **Fundamental Pemrograman, OOP, Arsitektur REST API, dan Containerization (Docker)**.

## Identitas Mahasiswa

| | |
|---|---|
| Nama | `Fariz Athallah Ilham` |
| NPM | `2371020130` |
| Kelas | `7.A` |

## Tautan Pengumpulan

- Repositori GitHub : `https://github.com/Farizianstuy-commits/perpustakaan-api`
- Video Tutorial (Google Drive, akses *Anyone with the link – Viewer*) : ``

---

## Deskripsi Aplikasi

Aplikasi manajemen perpustakaan sederhana. Petugas dapat mengelola data buku (cetak dan digital),
mencatat peminjaman dan pengembalian, menghitung denda keterlambatan, serta melihat riwayat dan statistik.
Aplikasi terdiri dari **Backend REST API (Flask/Python)** dan **Client web** (HTML + JavaScript `fetch`)
yang berkomunikasi menggunakan **JSON**.

## Arsitektur (Client-Server)

```
┌───────────────────┐   HTTP request (JSON)    ┌────────────────────────────────────┐
│  Client (Browser) │ ───────────────────────► │  Server Flask  (app/main.py)       │
│  app/static/      │                          │   ├─ routes + error handler        │
│  index.html       │ ◄─────────────────────── │   ├─ services.py (logika bisnis)   │
└───────────────────┘   HTTP response (JSON)   │   └─ models.py  (kelas OOP)        │
                                               └────────────────────────────────────┘
                                        semuanya berjalan di dalam 1 container Docker
```

Data disimpan **sementara di memori** (dictionary dan list), sehingga data kembali ke data contoh
setiap kali aplikasi dijalankan ulang.

## Struktur Repositori

```
perpustakaan-api/
├── app/
│   ├── __init__.py
│   ├── exceptions.py     # exception kustom + status code HTTP
│   ├── models.py         # Buku, BukuCetak, BukuDigital (OOP)
│   ├── services.py       # logika bisnis (dict, list, loop, validasi)
│   ├── main.py           # REST API Flask + error handling terpusat
│   └── static/index.html # client web
├── tests/                # unit test (unittest)
├── Dockerfile
├── docker-compose.yml
├── .dockerignore
├── requirements.txt
└── README.md
```

## Penerapan Materi

| Materi | Lokasi |
|---|---|
| Variabel, tipe data, operator, if-else, for | `app/services.py`, `app/models.py` |
| Function / method terstruktur | seluruh modul |
| Struktur data (dict, list, tuple) | `Perpustakaan._buku`, `_riwayat`, `_pinjaman_aktif` di `services.py` |
| **Encapsulation** | atribut private `__judul`, `__stok`, dst. + `@property` dan setter ber-validasi di `models.py` |
| **Inheritance** | `BukuCetak` dan `BukuDigital` mewarisi `Buku` |
| **Polymorphism** | `pinjam()`, `kembalikan()`, `hitung_denda()`, `deskripsi()` berbeda perilaku per jenis buku |
| REST API + JSON | `app/main.py` |
| Error handling (try-except + validasi + status code) | `models.py`, `services.py` (`ubah_buku`), `main.py` (`parse_id`, `daftarkan_error_handler`), dan `index.html` (`try/catch` pada `fetch`) |
| Docker | `Dockerfile`, `docker-compose.yml` |

---

## Menjalankan Aplikasi

### Opsi 1 — Docker (disarankan)

```bash
docker build -t perpustakaan-api .
docker run --rm -p 5000:5000 --name perpustakaan-api perpustakaan-api
```

Buka **http://localhost:5000** di browser.

Atau dengan Docker Compose:

```bash
docker compose up --build
```

### Opsi 2 — Tanpa Docker (lokal)

```bash
python -m venv .venv
# Windows : .venv\Scripts\activate
# Linux/Mac: source .venv/bin/activate
pip install -r requirements.txt
python -m app.main
```

Buka **http://localhost:5000**.

### Menjalankan Unit Test

```bash
python -m unittest discover -v
```

---

## Dokumentasi Endpoint

Semua request/response berformat JSON. Prefix: `/api`.

| Method | Endpoint | Fungsi | Status sukses |
|---|---|---|---|
| GET | `/health` | Cek server hidup | 200 |
| GET | `/api/buku?q=&tipe=` | Daftar buku (cari / filter) | 200 |
| POST | `/api/buku` | Tambah buku | 201 |
| GET | `/api/buku/{id}` | Detail buku | 200 |
| PUT | `/api/buku/{id}` | Ubah buku | 200 |
| DELETE | `/api/buku/{id}` | Hapus buku | 200 |
| POST | `/api/buku/{id}/pinjam` | Pinjam buku | 201 |
| POST | `/api/buku/{id}/kembali` | Kembalikan buku (+ denda) | 200 |
| GET | `/api/riwayat` | Riwayat transaksi | 200 |
| GET | `/api/statistik` | Ringkasan statistik | 200 |
| GET | `/api/simulasi-error` | **Khusus demo**: memicu error 500 | 500 |

### Contoh Request

> Pengguna Windows PowerShell: gunakan `curl.exe`, atau cukup pakai antarmuka web.

```bash
# Tambah buku cetak
curl -X POST http://localhost:5000/api/buku -H "Content-Type: application/json" \
  -d '{"tipe":"cetak","judul":"Clean Code","penulis":"Robert Martin","stok":2,"halaman":464}'

# Tambah buku digital
curl -X POST http://localhost:5000/api/buku -H "Content-Type: application/json" \
  -d '{"tipe":"digital","judul":"Panduan Git","penulis":"Dewi","ukuran_mb":4.2}'

# Pinjam
curl -X POST http://localhost:5000/api/buku/1/pinjam -H "Content-Type: application/json" \
  -d '{"peminjam":"Ani"}'

# Kembalikan, terlambat 3 hari (denda buku cetak Rp1.000/hari)
curl -X POST http://localhost:5000/api/buku/1/kembali -H "Content-Type: application/json" \
  -d '{"peminjam":"Ani","hari_terlambat":3}'
```

### Format Error (seragam)

```json
{ "error": { "kode": 400, "pesan": "Field 'judul' wajib diisi dengan teks yang tidak kosong" } }
```

| Status | Kapan terjadi | Contoh |
|---|---|---|
| 400 Bad Request | Input kosong / tipe data salah / JSON rusak / ID bukan angka | `POST /api/buku` dengan `{}`; `GET /api/buku/abc` |
| 404 Not Found | Buku atau endpoint tidak ada | `GET /api/buku/999` |
| 405 Method Not Allowed | Method HTTP salah | `DELETE /api/buku` |
| 409 Conflict | Stok habis, kembali tanpa pinjam, hapus buku yang masih dipinjam | pinjam buku stok 0 |
| 500 Internal Server Error | Error tak terduga (pesan internal tidak dibocorkan) | `GET /api/simulasi-error` |

## Catatan Teknis

- Gunicorn dijalankan dengan **1 worker + 4 thread** karena data disimpan di memori. Jika memakai banyak
  worker, setiap worker punya data sendiri dan hasilnya tidak konsisten.
- Endpoint `/api/simulasi-error` hanya untuk keperluan demonstrasi tugas.
