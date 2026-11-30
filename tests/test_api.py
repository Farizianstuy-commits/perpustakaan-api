import unittest

from app.main import create_app

BUKU_CETAK = {"tipe": "cetak", "judul": "Buku Uji", "penulis": "Penguji", "stok": 1, "halaman": 100}


class ApiTestCase(unittest.TestCase):
    def setUp(self):
        self.client = create_app(dengan_data_contoh=False).test_client()

    def tambah(self, data=None):
        return self.client.post("/api/buku", json=data or BUKU_CETAK)


class TestSkenarioNormal(ApiTestCase):
    def test_health(self):
        res = self.client.get("/health")
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json(), {"status": "ok"})

    def test_halaman_utama(self):
        self.assertEqual(self.client.get("/").status_code, 200)

    def test_tambah_dan_ambil_buku(self):
        res = self.tambah()
        self.assertEqual(res.status_code, 201)
        id_buku = res.get_json()["data"]["id"]
        detail = self.client.get(f"/api/buku/{id_buku}")
        self.assertEqual(detail.status_code, 200)
        self.assertEqual(detail.get_json()["data"]["judul"], "Buku Uji")

    def test_tambah_buku_digital(self):
        res = self.tambah({"tipe": "digital", "judul": "E", "penulis": "P", "ukuran_mb": 3.5})
        self.assertEqual(res.status_code, 201)
        self.assertIsNone(res.get_json()["data"]["stok"])

    def test_pencarian_dan_filter(self):
        self.tambah()
        self.tambah({"tipe": "digital", "judul": "Docker", "penulis": "P", "ukuran_mb": 1})
        self.assertEqual(self.client.get("/api/buku?q=docker").get_json()["jumlah"], 1)
        self.assertEqual(self.client.get("/api/buku?tipe=cetak").get_json()["jumlah"], 1)

    def test_ubah_buku(self):
        self.tambah()
        res = self.client.put("/api/buku/1", json={"judul": "Judul Baru"})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["data"]["judul"], "Judul Baru")

    def test_hapus_buku(self):
        self.tambah()
        self.assertEqual(self.client.delete("/api/buku/1").status_code, 200)
        self.assertEqual(self.client.get("/api/buku/1").status_code, 404)

    def test_pinjam_lalu_kembali_dengan_denda(self):
        self.tambah()
        self.assertEqual(self.client.post("/api/buku/1/pinjam", json={"peminjam": "Ani"}).status_code, 201)
        res = self.client.post("/api/buku/1/kembali", json={"peminjam": "Ani", "hari_terlambat": 2})
        self.assertEqual(res.status_code, 200)
        self.assertEqual(res.get_json()["data"]["denda"], 2000)
        self.assertEqual(self.client.get("/api/riwayat").get_json()["jumlah"], 2)
        self.assertEqual(self.client.get("/api/statistik").get_json()["data"]["total_denda"], 2000)


class TestSkenarioGagal(ApiTestCase):
    def assertError(self, res, kode):
        self.assertEqual(res.status_code, kode)
        self.assertEqual(res.get_json()["error"]["kode"], kode)
        self.assertTrue(res.get_json()["error"]["pesan"])

    def test_400_body_kosong(self):
        self.assertError(self.client.post("/api/buku", json={}), 400)

    def test_400_judul_kosong(self):
        self.assertError(self.tambah({**BUKU_CETAK, "judul": ""}), 400)

    def test_400_tipe_data_salah(self):
        self.assertError(self.tambah({**BUKU_CETAK, "stok": "banyak"}), 400)

    def test_400_tipe_buku_tidak_dikenal(self):
        self.assertError(self.tambah({**BUKU_CETAK, "tipe": "audio"}), 400)

    def test_400_json_rusak(self):
        res = self.client.post("/api/buku", data="{rusak", content_type="application/json")
        self.assertError(res, 400)

    def test_400_id_bukan_angka(self):
        self.assertError(self.client.get("/api/buku/abc"), 400)

    def test_400_peminjam_kosong(self):
        self.tambah()
        self.assertError(self.client.post("/api/buku/1/pinjam", json={"peminjam": ""}), 400)

    def test_400_field_tidak_boleh_diubah(self):
        self.tambah()
        self.assertError(self.client.put("/api/buku/1", json={"id": 99}), 400)

    def test_ubah_gagal_tidak_mengubah_data(self):
        self.tambah()
        self.client.put("/api/buku/1", json={"judul": "Baru", "stok": -5})
        self.assertEqual(self.client.get("/api/buku/1").get_json()["data"]["judul"], "Buku Uji")

    def test_400_filter_tipe_salah(self):
        self.assertError(self.client.get("/api/buku?tipe=audio"), 400)

    def test_404_buku_tidak_ada(self):
        self.assertError(self.client.get("/api/buku/999"), 404)

    def test_404_endpoint_tidak_ada(self):
        self.assertError(self.client.get("/tidak-ada"), 404)

    def test_405_method_salah(self):
        self.assertError(self.client.delete("/api/buku"), 405)

    def test_409_stok_habis(self):
        self.tambah()
        self.client.post("/api/buku/1/pinjam", json={"peminjam": "Ani"})
        self.assertError(self.client.post("/api/buku/1/pinjam", json={"peminjam": "Budi"}), 409)

    def test_409_kembali_tanpa_pinjam(self):
        self.tambah()
        self.assertError(self.client.post("/api/buku/1/kembali", json={"peminjam": "Ani"}), 409)

    def test_409_hapus_buku_masih_dipinjam(self):
        self.tambah()
        self.client.post("/api/buku/1/pinjam", json={"peminjam": "Ani"})
        self.assertError(self.client.delete("/api/buku/1"), 409)

    def test_500_error_tak_terduga(self):
        res = self.client.get("/api/simulasi-error")
        self.assertError(res, 500)
        self.assertNotIn("RuntimeError", res.get_json()["error"]["pesan"])


if __name__ == "__main__":
    unittest.main()
