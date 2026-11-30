"""Logika bisnis perpustakaan.

Struktur data yang dipakai:
- dict  : self._buku            -> {id: objek Buku}
- list  : self._riwayat         -> daftar catatan transaksi
- dict  : self._pinjaman_aktif  -> {(id_buku, peminjam): jumlah}
"""

from datetime import datetime, timezone

from app.exceptions import (
    BukuTidakDitemukanError,
    ConflictError,
    PinjamanTidakDitemukanError,
    ValidationError,
)
from app.models import (
    BukuCetak,
    BukuDigital,
    validasi_bilangan_bulat,
    validasi_teks,
)

TIPE_VALID = ("cetak", "digital")

# Field yang boleh diubah lewat PUT untuk masing-masing tipe buku.
FIELD_BOLEH_DIUBAH = {
    "cetak": ("judul", "penulis", "stok", "halaman"),
    "digital": ("judul", "penulis", "ukuran_mb"),
}


class Perpustakaan:
    def __init__(self):
        self._buku = {}
        self._riwayat = []
        self._pinjaman_aktif = {}
        self._id_terakhir = 0

    # ------------------------------------------------------------------
    # CRUD buku
    # ------------------------------------------------------------------
    def tambah_buku(self, data):
        tipe = data.get("tipe", "cetak")
        if tipe not in TIPE_VALID:
            raise ValidationError(
                f"Field 'tipe' harus salah satu dari: {', '.join(TIPE_VALID)}"
            )

        id_baru = self._id_terakhir + 1
        if tipe == "cetak":
            buku = BukuCetak(
                id_baru,
                data.get("judul"),
                data.get("penulis"),
                data.get("stok"),
                data.get("halaman"),
            )
        else:
            buku = BukuDigital(
                id_baru,
                data.get("judul"),
                data.get("penulis"),
                data.get("ukuran_mb"),
            )

        # ID baru hanya "dipakai" jika objek berhasil dibuat tanpa error.
        self._id_terakhir = id_baru
        self._buku[id_baru] = buku
        return buku

    def semua_buku(self, kata_kunci=None, tipe=None):
        if tipe is not None and tipe not in TIPE_VALID:
            raise ValidationError(
                f"Parameter 'tipe' harus salah satu dari: {', '.join(TIPE_VALID)}"
            )

        hasil = []
        for buku in self._buku.values():
            if tipe and buku.TIPE != tipe:
                continue
            if kata_kunci:
                kata = kata_kunci.lower()
                if kata not in buku.judul.lower() and kata not in buku.penulis.lower():
                    continue
            hasil.append(buku)
        return hasil

    def ambil_buku(self, id_buku):
        buku = self._buku.get(id_buku)
        if buku is None:
            raise BukuTidakDitemukanError(f"Buku dengan id {id_buku} tidak ditemukan")
        return buku

    def ubah_buku(self, id_buku, data):
        buku = self.ambil_buku(id_buku)

        if not data:
            raise ValidationError("Body request tidak boleh kosong")

        boleh = FIELD_BOLEH_DIUBAH[buku.TIPE]
        tidak_dikenal = [f for f in data if f not in boleh]
        if tidak_dikenal:
            raise ValidationError(
                f"Field tidak bisa diubah: {', '.join(tidak_dikenal)}. "
                f"Field yang diizinkan: {', '.join(boleh)}"
            )

        # Simpan nilai lama agar perubahan bersifat "semua atau tidak sama sekali".
        nilai_lama = {field: getattr(buku, field) for field in data}
        try:
            for field, nilai in data.items():
                setattr(buku, field, nilai)
        except ValidationError:
            for field, nilai in nilai_lama.items():
                setattr(buku, field, nilai)
            raise
        return buku

    def hapus_buku(self, id_buku):
        buku = self.ambil_buku(id_buku)
        for (id_pinjam, _peminjam), jumlah in self._pinjaman_aktif.items():
            if id_pinjam == id_buku and jumlah > 0:
                raise ConflictError(
                    "Buku tidak bisa dihapus karena masih ada yang meminjam"
                )
        del self._buku[id_buku]
        return buku

    # ------------------------------------------------------------------
    # Transaksi peminjaman
    # ------------------------------------------------------------------
    def pinjam(self, id_buku, peminjam):
        peminjam = validasi_teks(peminjam, "peminjam")
        buku = self.ambil_buku(id_buku)
        buku.pinjam()  # bisa melempar StokHabisError

        kunci = (id_buku, peminjam)
        self._pinjaman_aktif[kunci] = self._pinjaman_aktif.get(kunci, 0) + 1
        return self._catat("pinjam", buku, peminjam, denda=0)

    def kembalikan(self, id_buku, peminjam, hari_terlambat=0):
        peminjam = validasi_teks(peminjam, "peminjam")
        hari_terlambat = validasi_bilangan_bulat(
            hari_terlambat, "hari_terlambat", minimum=0
        )
        buku = self.ambil_buku(id_buku)

        kunci = (id_buku, peminjam)
        if self._pinjaman_aktif.get(kunci, 0) <= 0:
            raise PinjamanTidakDitemukanError(
                f"'{peminjam}' tidak memiliki pinjaman aktif untuk buku '{buku.judul}'"
            )

        denda = buku.hitung_denda(hari_terlambat)  # polimorfisme
        buku.kembalikan()

        self._pinjaman_aktif[kunci] -= 1
        if self._pinjaman_aktif[kunci] == 0:
            del self._pinjaman_aktif[kunci]
        return self._catat("kembali", buku, peminjam, denda=denda)

    def riwayat(self):
        return list(self._riwayat)

    def statistik(self):
        per_tipe = {tipe: 0 for tipe in TIPE_VALID}
        total_stok_cetak = 0
        for buku in self._buku.values():
            per_tipe[buku.TIPE] += 1
            if buku.TIPE == "cetak":
                total_stok_cetak += buku.stok

        return {
            "total_judul": len(self._buku),
            "judul_per_tipe": per_tipe,
            "total_stok_cetak": total_stok_cetak,
            "pinjaman_aktif": sum(self._pinjaman_aktif.values()),
            "total_denda": sum(item["denda"] for item in self._riwayat),
        }

    # ------------------------------------------------------------------
    def _catat(self, aksi, buku, peminjam, denda):
        catatan = {
            "no": len(self._riwayat) + 1,
            "aksi": aksi,
            "id_buku": buku.id,
            "judul": buku.judul,
            "peminjam": peminjam,
            "denda": denda,
            "waktu": datetime.now(timezone.utc).isoformat(timespec="seconds"),
        }
        self._riwayat.append(catatan)
        return catatan


def buat_data_contoh(perpustakaan):
    """Isi data awal agar aplikasi langsung bisa didemokan."""
    perpustakaan.tambah_buku(
        {"tipe": "cetak", "judul": "Pemrograman Python Dasar",
         "penulis": "Budi Santoso", "stok": 3, "halaman": 250}
    )
    perpustakaan.tambah_buku(
        {"tipe": "digital", "judul": "Belajar Docker untuk Pemula",
         "penulis": "Siti Rahma", "ukuran_mb": 12.5}
    )
    perpustakaan.tambah_buku(
        {"tipe": "cetak", "judul": "Algoritma dan Struktur Data",
         "penulis": "Andi Wijaya", "stok": 1, "halaman": 410}
    )
