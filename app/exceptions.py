"""Exception kustom aplikasi.

Setiap exception membawa status_code HTTP sehingga lapisan API
cukup menerjemahkannya menjadi respons JSON yang informatif.
"""


class AppError(Exception):
    """Kelas dasar untuk semua error yang sudah kita antisipasi."""

    status_code = 500


class ValidationError(AppError):
    """Input dari client tidak valid (400 Bad Request)."""

    status_code = 400


class BukuTidakDitemukanError(AppError):
    """Buku dengan ID tertentu tidak ada (404 Not Found)."""

    status_code = 404


class ConflictError(AppError):
    """Operasi bertentangan dengan kondisi data saat ini (409 Conflict)."""

    status_code = 409


class StokHabisError(ConflictError):
    """Buku cetak tidak punya stok untuk dipinjam."""


class PinjamanTidakDitemukanError(ConflictError):
    """Peminjam tidak memiliki pinjaman aktif untuk buku tersebut."""
