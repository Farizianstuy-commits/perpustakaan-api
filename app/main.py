"""Lapisan API (Backend) - RESTful API dengan format JSON."""

from flask import Flask, jsonify, request, send_from_directory
from werkzeug.exceptions import HTTPException

from app.exceptions import AppError, ValidationError
from app.services import Perpustakaan, buat_data_contoh


def ambil_json():
    """Ambil body JSON; pastikan berupa object (dictionary)."""
    data = request.get_json(silent=True)
    if not isinstance(data, dict):
        raise ValidationError(
            "Body request harus berupa JSON object yang valid "
            "(gunakan header Content-Type: application/json)"
        )
    return data


def parse_id(teks):
    """Ubah ID dari URL menjadi int positif, atau lempar ValidationError."""
    try:
        nilai = int(teks)
    except (TypeError, ValueError):
        raise ValidationError("ID buku harus berupa angka bulat") from None
    if nilai <= 0:
        raise ValidationError("ID buku harus lebih besar dari 0")
    return nilai


PESAN_HTTP = {
    404: "Endpoint atau sumber daya tidak ditemukan",
    405: "Metode HTTP tidak diizinkan untuk endpoint ini",
    415: "Format data tidak didukung, gunakan application/json",
}


def respons_error(kode, pesan):
    """Bentuk respons error JSON yang seragam di seluruh API."""
    return jsonify({"error": {"kode": kode, "pesan": pesan}}), kode


def daftarkan_error_handler(app):
    @app.errorhandler(AppError)
    def tangani_error_aplikasi(err):
        # Error yang sudah diantisipasi: 400, 404, 409
        return respons_error(err.status_code, str(err))

    @app.errorhandler(HTTPException)
    def tangani_error_http(err):
        # Error bawaan Flask/Werkzeug: URL tidak ada, method salah, dst.
        return respons_error(err.code, PESAN_HTTP.get(err.code, err.description))

    @app.errorhandler(Exception)
    def tangani_error_tak_terduga(err):
        # Jaring pengaman terakhir agar server tidak crash dan detail
        # internal tidak bocor ke client.
        app.logger.exception("Error tak terduga: %s", err)
        return respons_error(500, "Terjadi kesalahan internal pada server")


def create_app(dengan_data_contoh=True):
    app = Flask(__name__, static_folder="static")
    app.json.ensure_ascii = False
    app.json.sort_keys = False

    daftarkan_error_handler(app)

    perpustakaan = Perpustakaan()
    if dengan_data_contoh:
        buat_data_contoh(perpustakaan)

    # ---------------------------- Halaman & health ----------------------
    @app.get("/")
    def halaman_utama():
        return send_from_directory(app.static_folder, "index.html")

    @app.get("/health")
    def health():
        return jsonify({"status": "ok"})

    # ---------------------------- Endpoint buku -------------------------
    @app.get("/api/buku")
    def daftar_buku():
        hasil = perpustakaan.semua_buku(
            kata_kunci=request.args.get("q"), tipe=request.args.get("tipe")
        )
        return jsonify({"jumlah": len(hasil), "data": [b.to_dict() for b in hasil]})

    @app.post("/api/buku")
    def tambah_buku():
        buku = perpustakaan.tambah_buku(ambil_json())
        return jsonify({"pesan": "Buku berhasil ditambahkan", "data": buku.to_dict()}), 201

    @app.get("/api/buku/<id_buku>")
    def detail_buku(id_buku):
        buku = perpustakaan.ambil_buku(parse_id(id_buku))
        data = buku.to_dict()
        data["deskripsi"] = buku.deskripsi()
        return jsonify({"data": data})

    @app.put("/api/buku/<id_buku>")
    def ubah_buku(id_buku):
        buku = perpustakaan.ubah_buku(parse_id(id_buku), ambil_json())
        return jsonify({"pesan": "Buku berhasil diubah", "data": buku.to_dict()})

    @app.delete("/api/buku/<id_buku>")
    def hapus_buku(id_buku):
        buku = perpustakaan.hapus_buku(parse_id(id_buku))
        return jsonify({"pesan": f"Buku '{buku.judul}' berhasil dihapus"})

    # ---------------------------- Transaksi -----------------------------
    @app.post("/api/buku/<id_buku>/pinjam")
    def pinjam_buku(id_buku):
        data = ambil_json()
        catatan = perpustakaan.pinjam(parse_id(id_buku), data.get("peminjam"))
        return jsonify({"pesan": "Peminjaman berhasil dicatat", "data": catatan}), 201

    @app.post("/api/buku/<id_buku>/kembali")
    def kembalikan_buku(id_buku):
        data = ambil_json()
        catatan = perpustakaan.kembalikan(
            parse_id(id_buku),
            data.get("peminjam"),
            data.get("hari_terlambat", 0),
        )
        return jsonify({"pesan": "Pengembalian berhasil dicatat", "data": catatan})

    @app.get("/api/riwayat")
    def riwayat():
        data = perpustakaan.riwayat()
        return jsonify({"jumlah": len(data), "data": data})

    @app.get("/api/statistik")
    def statistik():
        return jsonify({"data": perpustakaan.statistik()})

    # Khusus demo video: memicu error tak terduga untuk memperlihatkan 500.
    @app.get("/api/simulasi-error")
    def simulasi_error():
        raise RuntimeError("Simulasi error untuk demonstrasi")

    return app


app = create_app()


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5000)
