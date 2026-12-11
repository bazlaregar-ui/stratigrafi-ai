"""Uji interpretasi.py tanpa API. Jalankan: python test_interpretasi.py"""
import unittest

from interpretasi import interpretasi_litlog, teks_interpretasi


def lap(urutan, litologi, tebal, **kw):
    return {"urutan": urutan, "litologi": litologi, "ketebalan_m": tebal, **kw}


FLUVIAL = [  # menghalus ke atas dengan dasar erosional
    lap(1, "konglomerat", 0.8, ukuran_butir="kerikil", kontak_bawah="erosional"),
    lap(2, "batupasir", 2.0, ukuran_butir="pasir kasar", struktur_sedimen="perlapisan silang-siur"),
    lap(3, "batupasir", 1.5, ukuran_butir="pasir halus"),
    lap(4, "batulanau", 1.0, ukuran_butir="lanau"),
    lap(5, "batulempung", 2.0, ukuran_butir="lempung", warna="hitam"),
]
PROGRADASI = list(reversed([dict(l) for l in FLUVIAL]))
for i, l in enumerate(PROGRADASI, start=1):
    l["urutan"] = i
    l["kontak_bawah"] = None
KARBONAT = [lap(1, "batulempung", 1.0), lap(2, "napal", 2.0), lap(3, "batugamping", 12.0, struktur_sedimen="fosil moluska")]
DEMO3 = [lap(1, "batugamping", 1.5, ketebalan_ambigu=True), lap(2, "batulempung", 0.5, kontak_bawah="tegas"),
         lap(3, "batupasir", 2.0, ukuran_butir="pasir kasar", kontak_bawah="erosional", ketebalan_ambigu=True)]


class TestInterpretasi(unittest.TestCase):
    def poin(self, h, aspek):
        return " ".join(k for a, k in h["poin"] if a == aspek)

    def test_fluvial_menghalus_erosional(self):
        h = interpretasi_litlog(FLUVIAL)
        self.assertEqual(h["tren_butir"]["label"], "menghalus")
        self.assertIn("menghalus ke atas", h["ringkasan"])
        self.assertIn("fluvial", self.poin(h, "Dugaan lingkungan"))
        self.assertIn("dasar endapan alur", self.poin(h, "Kontak"))
        self.assertIn("silang-siur", self.poin(h, "Struktur sedimen"))
        self.assertIn("Kondisi redoks", [a for a, _ in h["poin"]])

    def test_progradasi_mengkasar(self):
        h = interpretasi_litlog(PROGRADASI)
        self.assertEqual(h["tren_butir"]["label"], "mengkasar")
        self.assertIn("progradasi", self.poin(h, "Dugaan lingkungan"))

    def test_karbonat_dominan(self):
        h = interpretasi_litlog(KARBONAT)
        self.assertIn("karbonat", self.poin(h, "Dugaan lingkungan"))
        self.assertIn("fosil", self.poin(h, "Struktur sedimen"))

    def test_data_sedikit_tidak_memaksa_tren(self):
        h = interpretasi_litlog(DEMO3)
        self.assertEqual(h["tren_butir"]["label"], "tidak_cukup_data")
        self.assertTrue(any("perkiraan" in p for p in h["peringatan"]))
        self.assertEqual(h["statistik"]["jumlah_lapisan"], 3)
        self.assertAlmostEqual(h["statistik"]["total_tebal_m"], 4.0)

    def test_statistik_dan_komposisi(self):
        s = interpretasi_litlog(FLUVIAL)["statistik"]
        self.assertAlmostEqual(s["total_tebal_m"], 7.3)
        self.assertAlmostEqual(sum(k["persen"] for k in s["komposisi"]), 100.0)
        self.assertEqual(s["komposisi"][0]["litologi"], "batupasir")   # 3,5 m
        self.assertEqual(s["tertebal"][0], "batupasir")

    def test_input_kosong_atau_tidak_valid(self):
        for data in ([], None, [lap(1, "", 1.0)], [lap(1, "batupasir", 0)], [lap(1, "batupasir", None)],
                     [lap(1, "batupasir", "abc")]):
            h = interpretasi_litlog(data)
            self.assertTrue(h["kosong"])
            self.assertIn("Belum ada lapisan valid", h["ringkasan"])

    def test_litologi_tak_dikenal_diperingatkan(self):
        h = interpretasi_litlog([lap(1, "serpih gampingan", 3.0), lap(2, "batupasir", 1.0)])
        self.assertTrue(any("serpih gampingan" in p for p in h["peringatan"]))

    def test_urutan_diurutkan_dan_koma_desimal(self):
        acak = [FLUVIAL[3], FLUVIAL[0], FLUVIAL[4], FLUVIAL[2], FLUVIAL[1]]
        h = interpretasi_litlog(acak)
        self.assertEqual(h["tren_butir"]["label"], "menghalus")
        self.assertIn("7,3 m", h["ringkasan"])

    def test_teks_unduhan(self):
        t = teks_interpretasi(interpretasi_litlog(FLUVIAL))
        self.assertIn("STATISTIK DESKRIPTIF", t)
        self.assertIn("POIN INTERPRETASI", t)
        teks_interpretasi(interpretasi_litlog([]))   # tidak boleh error


if __name__ == "__main__":
    unittest.main(verbosity=2)
