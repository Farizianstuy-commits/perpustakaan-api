import unittest

from app.exceptions import StokHabisError, ValidationError
from app.models import Buku, BukuCetak, BukuDigital


class TestEncapsulation(unittest.TestCase):
    def test_judul_kosong_ditolak(self):
        with self.assertRaises(ValidationError):
            BukuCetak(1, "   ", "Penulis", 1, 100)

    def test_stok_negatif_ditolak(self):
        with self.assertRaises(ValidationError):
            BukuCetak(1, "Judul", "Penulis", -1, 100)

    def test_stok_bukan_integer_ditolak(self):
        with self.assertRaises(ValidationError):
            BukuCetak(1, "Judul", "Penulis", "tiga", 100)

    def test_bool_ditolak_sebagai_stok(self):
        with self.assertRaises(ValidationError):
            BukuCetak(1, "Judul", "Penulis", True, 100)

    def test_atribut_private_tidak_bisa_diakses_langsung(self):
        buku = BukuCetak(1, "Judul", "Penulis", 1, 100)
        with self.assertRaises(AttributeError):
            _ = buku.__stok  # name mangling melindungi atribut


class TestInheritanceDanPolymorphism(unittest.TestCase):
    def test_turunan_adalah_buku(self):
        self.assertIsInstance(BukuCetak(1, "A", "B", 1, 10), Buku)
        self.assertIsInstance(BukuDigital(2, "A", "B", 1.5), Buku)

    def test_pinjam_cetak_mengurangi_stok(self):
        buku = BukuCetak(1, "A", "B", 2, 10)
        buku.pinjam()
        self.assertEqual(buku.stok, 1)

    def test_pinjam_cetak_stok_habis(self):
        buku = BukuCetak(1, "A", "B", 0, 10)
        with self.assertRaises(StokHabisError):
            buku.pinjam()

    def test_pinjam_digital_tidak_mengurangi_stok(self):
        buku = BukuDigital(1, "A", "B", 2.0)
        buku.pinjam()
        buku.pinjam()
        self.assertTrue(buku.tersedia)

    def test_denda_berbeda_per_tipe(self):
        self.assertEqual(BukuCetak(1, "A", "B", 1, 10).hitung_denda(3), 3000)
        self.assertEqual(BukuDigital(2, "A", "B", 1.0).hitung_denda(3), 0)

    def test_denda_hari_negatif_ditolak(self):
        with self.assertRaises(ValidationError):
            BukuCetak(1, "A", "B", 1, 10).hitung_denda(-1)

    def test_deskripsi_berbeda_per_tipe(self):
        self.assertIn("halaman", BukuCetak(1, "A", "B", 1, 10).deskripsi())
        self.assertIn("MB", BukuDigital(2, "A", "B", 1.0).deskripsi())


if __name__ == "__main__":
    unittest.main()
