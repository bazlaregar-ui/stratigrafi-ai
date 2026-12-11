"""Uji tanpa API (LLM dipalsukan). Jalankan: python test_offline.py"""
import json
import unittest
from unittest.mock import patch

import extract
from schema import HasilMentah


def mentah(*lapisan):
    return HasilMentah.model_validate({"lapisan": list(lapisan)})


def L(litologi="batupasir", **kw):
    return {"litologi": litologi, **kw}


class TestKeKontrak(unittest.TestCase):
    def test_rentang_jadi_nilai_tengah(self):
        r = extract.ke_kontrak(mentah(L(tebal_min=1, tebal_max=2)), "bawah_ke_atas")[0]
        self.assertEqual(r["ketebalan_m"], 1.5)
        self.assertTrue(r["ketebalan_ambigu"])

    def test_perkiraan_ditandai(self):
        r = extract.ke_kontrak(mentah(L(tebal_min=2, perkiraan=True)), "bawah_ke_atas")[0]
        self.assertEqual(r["ketebalan_m"], 2.0)
        self.assertTrue(r["ketebalan_ambigu"])

    def test_cm_ke_meter(self):
        r = extract.ke_kontrak(mentah(L(tebal_min=50, satuan="cm")), "bawah_ke_atas")[0]
        self.assertEqual(r["ketebalan_m"], 0.5)
        self.assertIn("satuan asli: cm", r["catatan_ai"])

    def test_ft_ke_meter(self):
        r = extract.ke_kontrak(mentah(L(tebal_min=10, satuan="ft")), "bawah_ke_atas")[0]
        self.assertEqual(r["ketebalan_m"], 3.048)

    def test_tanpa_ketebalan_pakai_default(self):
        r = extract.ke_kontrak(mentah(L()), "bawah_ke_atas")[0]
        self.assertEqual(r["ketebalan_m"], 1.0)
        self.assertTrue(r["ketebalan_ambigu"])
        self.assertIn("tidak disebut", r["catatan_ai"])

    def test_rentang_terbalik_diperbaiki(self):
        r = extract.ke_kontrak(mentah(L(tebal_min=2, tebal_max=1)), "bawah_ke_atas")[0]
        self.assertEqual(r["ketebalan_m"], 1.5)

    def test_arah_atas_ke_bawah_dibalik(self):
        h = mentah(L("batupasir", tebal_min=1), L("batulempung", tebal_min=1), L("batugamping", tebal_min=1))
        r = extract.ke_kontrak(h, "atas_ke_bawah")
        self.assertEqual([x["litologi"] for x in r], ["batugamping", "batulempung", "batupasir"])
        self.assertEqual([x["urutan"] for x in r], [1, 2, 3])

    def test_arah_bawah_ke_atas_tidak_dibalik(self):
        h = mentah(L("batupasir", tebal_min=1), L("batulempung", tebal_min=1))
        r = extract.ke_kontrak(h, "bawah_ke_atas")
        self.assertEqual([x["litologi"] for x in r], ["batupasir", "batulempung"])
        self.assertEqual([x["urutan"] for x in r], [1, 2])

    def test_arah_tidak_valid(self):
        with self.assertRaises(ValueError):
            extract.ke_kontrak(mentah(L(tebal_min=1)), "samping")

    def test_litologi_dinormalisasi(self):
        r = extract.ke_kontrak(mentah(L("  Batupasir ", tebal_min=1)), "bawah_ke_atas")[0]
        self.assertEqual(r["litologi"], "batupasir")


class TestExtractLayers(unittest.TestCase):
    def test_teks_kosong(self):
        self.assertEqual(extract.extract_layers("", "atas_ke_bawah"), [])
        self.assertEqual(extract.extract_layers("   ", "atas_ke_bawah"), [])

    def test_bukan_geologi_daftar_kosong(self):
        with patch.object(extract, "panggil_llm", return_value='{"lapisan": []}'):
            self.assertEqual(extract.extract_layers("resep nasi goreng"), [])

    def test_arah_tidak_valid(self):
        with self.assertRaises(ValueError):
            extract.extract_layers("teks", "samping")

    def test_pagar_kode_dibersihkan(self):
        isi = extract.PAGAR + 'json\n{"lapisan": [{"litologi": "serpih", "tebal_min": 3}]}\n' + extract.PAGAR
        with patch.object(extract, "panggil_llm", return_value=isi):
            r = extract.extract_layers("serpih 3 m", "bawah_ke_atas")
        self.assertEqual(r[0]["litologi"], "serpih")

    def test_retry_json_rusak_lalu_berhasil(self):
        balasan = ["ini bukan json", '{"lapisan": [{"litologi": "tuf", "tebal_min": 1}]}']
        prompt_dipakai = []

        def palsu(prompt):
            prompt_dipakai.append(prompt)
            return balasan[len(prompt_dipakai) - 1]

        with patch.object(extract, "panggil_llm", side_effect=palsu), patch("time.sleep"):
            r = extract.extract_layers("tuf 1 m", "bawah_ke_atas")
        self.assertEqual(r[0]["litologi"], "tuf")
        self.assertEqual(len(prompt_dipakai), 2)
        self.assertIn("Percobaan sebelumnya gagal", prompt_dipakai[1])

    def test_gagal_terus_melempar_runtimeerror(self):
        with patch.object(extract, "panggil_llm", return_value="sampah"), patch("time.sleep"):
            with self.assertRaises(RuntimeError):
                extract.extract_layers("tuf 1 m", "bawah_ke_atas")

    def test_galat_api_diulang_lalu_berhasil(self):
        hasil = iter([ConnectionError("putus"), '{"lapisan": [{"litologi": "napal", "tebal_min": 2}]}'])

        def palsu(prompt):
            h = next(hasil)
            if isinstance(h, Exception):
                raise h
            return h

        with patch.object(extract, "panggil_llm", side_effect=palsu), patch("time.sleep") as tidur:
            r = extract.extract_layers("napal 2 m", "bawah_ke_atas")
        self.assertEqual(r[0]["litologi"], "napal")
        tidur.assert_called()

    def test_contoh_dari_panduan_end_to_end(self):
        """Contoh catatan dari panduan: hasil harus sama dengan kunci jawabannya."""
        teks = ("Paling atas batupasir kasar abu-abu, tebal sekitar 2 m, kontak erosional "
                "dengan batulempung di bawahnya. Batulempung hitam, tebal 50 cm, kontak "
                "tegas dengan batugamping di bawahnya. Batugamping krem, tebal 1-2 m.")
        kunci = [  # urutan 1 = paling bawah
            {"urutan": 1, "litologi": "batugamping", "ketebalan_m": 1.5, "kontak_bawah": None},
            {"urutan": 2, "litologi": "batulempung", "ketebalan_m": 0.5, "kontak_bawah": "tegas"},
            {"urutan": 3, "litologi": "batupasir", "ketebalan_m": 2.0, "kontak_bawah": "erosional"}]
        balasan = json.dumps({"lapisan": [
            {"litologi": "batupasir", "tebal_min": 2, "perkiraan": True, "ukuran_butir": "pasir kasar",
             "kontak_bawah": "erosional", "warna": "abu-abu"},
            {"litologi": "batulempung", "tebal_min": 50, "satuan": "cm", "ukuran_butir": "lempung",
             "kontak_bawah": "tegas", "warna": "hitam"},
            {"litologi": "batugamping", "tebal_min": 1, "tebal_max": 2, "warna": "krem"}]})
        with patch.object(extract, "panggil_llm", return_value=balasan):
            r = extract.extract_layers(teks, "atas_ke_bawah")
        for p, k in zip(r, kunci):
            self.assertEqual(p["urutan"], k["urutan"])
            self.assertEqual(p["litologi"], k["litologi"])
            self.assertAlmostEqual(p["ketebalan_m"], k["ketebalan_m"])
            self.assertEqual(p["kontak_bawah"], k["kontak_bawah"])


if __name__ == "__main__":
    unittest.main(verbosity=2)
