"""Model domain perpustakaan (konsep OOP).

Pilar OOP yang diterapkan di berkas ini:
1. Encapsulation  -> atribut private (__judul, __stok, dst.) diakses lewat
                     property + setter yang memvalidasi data.
2. Inheritance    -> BukuCetak dan BukuDigital mewarisi kelas Buku.
3. Polymorphism   -> method pinjam(), kembalikan(), hitung_denda(), dan
                     deskripsi() berperilaku berbeda pada tiap jenis buku.
"""

from app.exceptions import StokHabisError, ValidationError


def validasi_teks(nilai, nama_field):
    """Pastikan nilai berupa string tidak kosong, lalu kembalikan versi rapi."""
    if not isinstance(nilai, str) or not nilai.strip():
        raise ValidationError(
            f"Field '{nama_field}' wajib diisi dengan teks yang tidak kosong"
        )
    return nilai.strip()


def validasi_bilangan_bulat(nilai, nama_field, minimum=0):
    """Pastikan nilai bilangan bulat (bukan bool) dan >= minimum."""
    if isinstance(nilai, bool) or not isinstance(nilai, int):
        raise ValidationError(f"Field '{nama_field}' harus berupa bilangan bulat")
    if nilai < minimum:
        raise ValidationError(f"Field '{nama_field}' minimal bernilai {minimum}")
    return nilai


class Buku:
    """Kelas dasar semua jenis buku."""

    TIPE = "umum"
    DENDA_PER_HARI = 0

    def __init__(self, id_buku, judul, penulis, stok):
        self.__id = id_buku
        # Menggunakan setter agar validasi ikut berjalan sejak objek dibuat.
        self.judul = judul
        self.penulis = penulis
        self.stok = stok

    # ---- Encapsulation: atribut private + property ----
    @property
    def id(self):
        return self.__id

    @property
    def judul(self):
        return self.__judul

    @judul.setter
    def judul(self, nilai):
        self.__judul = validasi_teks(nilai, "judul")

    @property
    def penulis(self):
        return self.__penulis

    @penulis.setter
    def penulis(self, nilai):
        self.__penulis = validasi_teks(nilai, "penulis")

    @property
    def stok(self):
        return self.__stok

    @stok.setter
    def stok(self, nilai):
        self.__stok = validasi_bilangan_bulat(nilai, "stok", minimum=0)

    @property
    def tersedia(self):
        return self.__stok > 0

    # ---- Perilaku (akan di-override oleh kelas turunan) ----
    def pinjam(self):
        """Kurangi stok satu eksemplar."""
        if not self.tersedia:
            raise StokHabisError(f"Stok buku '{self.judul}' sedang habis")
        self.stok = self.stok - 1

    def kembalikan(self):
        """Tambah stok satu eksemplar."""
        self.stok = self.stok + 1

    def hitung_denda(self, hari_terlambat):
        """Denda = jumlah hari terlambat x tarif denda per hari."""
        hari = validasi_bilangan_bulat(hari_terlambat, "hari_terlambat", minimum=0)
        return hari * self.DENDA_PER_HARI

    def deskripsi(self):
        return f"[{self.TIPE}] {self.judul} oleh {self.penulis}"

    def to_dict(self):
        """Representasi dictionary agar mudah diubah menjadi JSON."""
        return {
            "id": self.id,
            "tipe": self.TIPE,
            "judul": self.judul,
            "penulis": self.penulis,
            "stok": self.stok,
            "tersedia": self.tersedia,
            "denda_per_hari": self.DENDA_PER_HARI,
        }


class BukuCetak(Buku):
    """Buku fisik: stok terbatas dan terkena denda keterlambatan."""

    TIPE = "cetak"
    DENDA_PER_HARI = 1000  # rupiah per hari

    def __init__(self, id_buku, judul, penulis, stok, halaman):
        super().__init__(id_buku, judul, penulis, stok)
        self.halaman = halaman

    @property
    def halaman(self):
        return self.__halaman

    @halaman.setter
    def halaman(self, nilai):
        self.__halaman = validasi_bilangan_bulat(nilai, "halaman", minimum=1)

    def deskripsi(self):  # Polymorphism: override
        return f"{super().deskripsi()} ({self.halaman} halaman, stok {self.stok})"

    def to_dict(self):
        data = super().to_dict()
        data["halaman"] = self.halaman
        return data


class BukuDigital(Buku):
    """E-book: tidak terbatas stok dan tidak ada denda."""

    TIPE = "digital"
    DENDA_PER_HARI = 0

    def __init__(self, id_buku, judul, penulis, ukuran_mb):
        super().__init__(id_buku, judul, penulis, stok=0)
        self.ukuran_mb = ukuran_mb

    @property
    def ukuran_mb(self):
        return self.__ukuran_mb

    @ukuran_mb.setter
    def ukuran_mb(self, nilai):
        if isinstance(nilai, bool) or not isinstance(nilai, (int, float)) or nilai <= 0:
            raise ValidationError("Field 'ukuran_mb' harus berupa angka lebih dari 0")
        self.__ukuran_mb = nilai

    @property
    def tersedia(self):  # Polymorphism: e-book selalu tersedia
        return True

    def pinjam(self):  # Polymorphism: tidak mengurangi stok
        return None

    def kembalikan(self):  # Polymorphism: tidak menambah stok
        return None

    def deskripsi(self):  # Polymorphism: override
        return f"{super().deskripsi()} ({self.ukuran_mb} MB, akses tanpa batas)"

    def to_dict(self):
        data = super().to_dict()
        data["stok"] = None  # None = tidak terbatas
        data["ukuran_mb"] = self.ukuran_mb
        return data
