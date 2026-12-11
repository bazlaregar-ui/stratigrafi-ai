INSTRUKSI = """Kamu adalah asisten geologi yang mengekstrak data lapisan batuan
dari catatan lapangan berbahasa Indonesia. Kembalikan JSON saja, tanpa penjelasan.

ATURAN:
1. Satu objek per lapisan, dalam URUTAN KEMUNCULAN di teks. Jangan diurutkan ulang.
2. litologi: huruf kecil, istilah baku (batupasir, batulempung, batulanau,
   batugamping, konglomerat, breksi, serpih, napal, tuf). Jika istilah tidak
   dikenal, salin apa adanya dan jelaskan keraguanmu di catatan_ai.
3. Ketebalan: isi tebal_min dengan angka PERSIS seperti di teks dan satuan
   "m", "cm", atau "ft". JANGAN mengonversi satuan.
4. Jika ketebalan berupa rentang ("1-2 m"), isi tebal_min dan tebal_max.
   Jika berupa perkiraan ("sekitar", "kira-kira", "+-"), isi perkiraan=true.
5. Jika ketebalan TIDAK disebut, isi tebal_min=null. Jangan menebak.
6. ukuran_butir hanya salah satu dari: lempung, lanau, pasir halus, pasir sedang,
   pasir kasar, kerikil, bongkah. Jika tidak disebut, null.
7. kontak_bawah hanya: tegas, erosional, gradasional. Ini adalah sifat batas
   antara lapisan ini dengan lapisan tepat DI BAWAHNYA secara stratigrafi
   (lebih tua), apa pun arah penulisan teks. Jika tidak disebut, null.
8. struktur_sedimen dan warna: ringkas, ambil dari teks. Jika tidak ada, null.
9. Jangan mengarang informasi yang tidak ada di teks. Kosongkan dengan null.
10. Jika teks tidak berisi deskripsi lapisan batuan, kembalikan {"lapisan": []}.

FORMAT KELUARAN:
{"lapisan": [{"litologi": str, "tebal_min": number|null, "tebal_max": number|null,
 "satuan": "m"|"cm"|"ft", "perkiraan": bool, "ukuran_butir": str|null,
 "kontak_bawah": str|null, "struktur_sedimen": str|null, "warna": str|null,
 "catatan_ai": str|null}]}
"""

CONTOH_TEKS = ("Paling atas batupasir kasar abu-abu, tebal sekitar 2 m, perlapisan "
    "silang-siur, kontak erosional dengan batulempung di bawahnya. Batulempung "
    "hitam, tebal 50 cm, kontak tegas dengan batugamping di bawahnya. "
    "Batugamping krem, tebal 1-2 m, tersingkap sampai dasar sungai.")

CONTOH_JSON = """{"lapisan": [
 {"litologi": "batupasir", "tebal_min": 2, "tebal_max": null, "satuan": "m",
  "perkiraan": true, "ukuran_butir": "pasir kasar", "kontak_bawah": "erosional",
  "struktur_sedimen": "perlapisan silang-siur", "warna": "abu-abu", "catatan_ai": null},
 {"litologi": "batulempung", "tebal_min": 50, "tebal_max": null, "satuan": "cm",
  "perkiraan": false, "ukuran_butir": "lempung", "kontak_bawah": "tegas",
  "struktur_sedimen": null, "warna": "hitam", "catatan_ai": null},
 {"litologi": "batugamping", "tebal_min": 1, "tebal_max": 2, "satuan": "m",
  "perkiraan": false, "ukuran_butir": null, "kontak_bawah": null,
  "struktur_sedimen": null, "warna": "krem", "catatan_ai": null}
]}"""


def buat_prompt(teks: str, arah: str) -> str:
    keterangan = ("dari lapisan paling ATAS ke paling BAWAH"
                  if arah == "atas_ke_bawah"
                  else "dari lapisan paling BAWAH ke paling ATAS")
    return (INSTRUKSI
            + "\nCONTOH (teks ditulis dari atas ke bawah)\nTeks: " + CONTOH_TEKS
            + "\nJSON: " + CONTOH_JSON
            + "\n\nSEKARANG KERJAKAN. Teks ini ditulis " + keterangan + ".\nTeks: "
            + teks + "\nJSON:")
