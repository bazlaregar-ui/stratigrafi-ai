"""Interpretasi singkat litolog (berbasis aturan).

Modul ini menerima daftar lapisan (format kontrak tim: urutan 1 = lapisan paling
bawah, ketebalan dalam meter) dan menghasilkan:
  1. statistik deskriptif (jumlah, total, rata-rata tebal, komposisi litologi),
  2. tren ukuran butir ke arah atas (menghalus / mengkasar),
  3. poin-poin interpretasi geologi, dan
  4. ringkasan dugaan lingkungan pengendapan awal.

Interpretasi disusun dengan aturan yang bisa ditelusuri, bukan dengan model AI,
sehingga hasilnya konsisten dan tidak bergantung pada koneksi internet. Seluruh
kesimpulan bersifat INDIKASI AWAL dan perlu dikonfirmasi dengan data lapangan lain.
"""

# =====================================================================
# 1. KONFIGURASI: kamus ukuran butir dan pengelompokan litologi
# =====================================================================
RANK_BUTIR = {            # makin besar = makin kasar
    "lempung": 1, "lanau": 2, "pasir halus": 3, "pasir sedang": 4,
    "pasir kasar": 5, "kerikil": 6, "bongkah": 7,
}
RANK_LITOLOGI = {         # dugaan ukuran butir bila kolom ukuran_butir kosong
    "batulempung": 1, "serpih": 1, "batulanau": 2,
    "batupasir": 4, "konglomerat": 6, "breksi": 6,
}
KLASTIK = set(RANK_LITOLOGI)
KARBONAT = {"batugamping"}
CAMPURAN = {"napal"}
PIROKLASTIK = {"tuf"}
LITOLOGI_DIKENAL = KLASTIK | KARBONAT | CAMPURAN | PIROKLASTIK
HALUS = {"batulempung", "serpih", "batulanau"}
AMBANG_TREN = 0.5         # |r| minimum agar tren dianggap jelas


def _f(x, d=1):
    """Format angka dengan koma desimal (gaya Indonesia)."""
    return f"{x:.{d}f}".replace(".", ",")


# =====================================================================
# 2. PERSIAPAN DATA: bersihkan dan hitung posisi tiap lapisan
# =====================================================================
def _siapkan(layers):
    bersih = []
    for i, l in enumerate(layers or []):
        try:
            tebal = float(l.get("ketebalan_m"))
        except (TypeError, ValueError):
            continue
        nama = str(l.get("litologi") or "").strip().lower()
        if tebal <= 0 or not nama:
            continue
        urut = l.get("urutan")
        bersih.append({
            "urutan": urut if isinstance(urut, (int, float)) else i + 1,
            "litologi": nama,
            "tebal": tebal,
            "butir": (str(l.get("ukuran_butir") or "").strip().lower() or None),
            "kontak": (str(l.get("kontak_bawah") or "").strip().lower() or None),
            "struktur": str(l.get("struktur_sedimen") or "").strip().lower(),
            "warna": str(l.get("warna") or "").strip().lower(),
            "ambigu": bool(l.get("ketebalan_ambigu", False)),
        })
    bersih.sort(key=lambda x: x["urutan"])
    tinggi = 0.0
    for l in bersih:                       # posisi stratigrafi dari dasar (m)
        l["tengah"] = tinggi + l["tebal"] / 2
        tinggi += l["tebal"]
    return bersih


def _rank(l):
    """Peringkat ukuran butir (dari kolom ukuran_butir, atau dugaan litologi)."""
    r = RANK_BUTIR.get(l["butir"])
    if r is not None:
        return r, False
    r = RANK_LITOLOGI.get(l["litologi"])
    return (r, True) if r is not None else (None, False)


# =====================================================================
# 3. STATISTIK DESKRIPTIF
# =====================================================================
def hitung_statistik(L):
    total = sum(l["tebal"] for l in L)
    per_litologi = {}
    for l in L:
        d = per_litologi.setdefault(l["litologi"], {"tebal_m": 0.0, "jumlah": 0})
        d["tebal_m"] += l["tebal"]
        d["jumlah"] += 1
    komposisi = sorted(
        ({"litologi": n, "jumlah": d["jumlah"], "tebal_m": d["tebal_m"],
          "persen": 100 * d["tebal_m"] / total} for n, d in per_litologi.items()),
        key=lambda x: -x["tebal_m"])

    def persen(kelompok):
        return 100 * sum(l["tebal"] for l in L if l["litologi"] in kelompok) / total

    urut_tebal = sorted(l["tebal"] for l in L)
    n = len(urut_tebal)
    median = urut_tebal[n // 2] if n % 2 else (urut_tebal[n // 2 - 1] + urut_tebal[n // 2]) / 2
    tertebal = max(L, key=lambda l: l["tebal"])
    tertipis = min(L, key=lambda l: l["tebal"])
    return {
        "jumlah_lapisan": n,
        "total_tebal_m": total,
        "rata_tebal_m": total / n,
        "median_tebal_m": median,
        "tertebal": (tertebal["litologi"], tertebal["tebal"]),
        "tertipis": (tertipis["litologi"], tertipis["tebal"]),
        "komposisi": komposisi,
        "persen_klastik": persen(KLASTIK),
        "persen_karbonat": persen(KARBONAT),
        "persen_campuran": persen(CAMPURAN),
        "persen_piroklastik": persen(PIROKLASTIK),
    }


# =====================================================================
# 4. TREN UKURAN BUTIR (korelasi Pearson antara posisi dan peringkat butir)
# =====================================================================
def _korelasi(xs, ys):
    n = len(xs)
    mx, my = sum(xs) / n, sum(ys) / n
    sxx = sum((x - mx) ** 2 for x in xs)
    syy = sum((y - my) ** 2 for y in ys)
    if sxx == 0 or syy == 0:
        return 0.0
    return sum((x - mx) * (y - my) for x, y in zip(xs, ys)) / (sxx * syy) ** 0.5


def hitung_tren_butir(L):
    titik, asumsi = [], 0
    for l in L:
        if l["litologi"] not in KLASTIK:
            continue
        r, dugaan = _rank(l)
        if r is None:
            continue
        asumsi += int(dugaan)
        titik.append((l["tengah"], r))
    n = len(titik)
    if n < 3 or len({r for _, r in titik}) < 2:
        return {"label": "tidak_cukup_data", "r": None, "n": n, "asumsi": asumsi}
    r = _korelasi([p for p, _ in titik], [k for _, k in titik])
    if r >= AMBANG_TREN:
        label = "mengkasar"
    elif r <= -AMBANG_TREN:
        label = "menghalus"
    else:
        label = "tidak_jelas"
    return {"label": label, "r": r, "n": n, "asumsi": asumsi}


# =====================================================================
# 5. KONTAK ANTAR LAPISAN
# =====================================================================
def _analisis_kontak(L):
    jumlah = {"erosional": 0, "gradasional": 0, "tegas": 0}
    dasar_alur = []          # lapisan kasar yang berkontak erosional di atas material lebih halus
    for i, l in enumerate(L):
        if l["kontak"] in jumlah:
            jumlah[l["kontak"]] += 1
        if l["kontak"] == "erosional":
            r_ini, _ = _rank(l)
            if r_ini is None or r_ini < 4:
                continue
            if i == 0:                      # lapisan paling bawah: tidak ada pembanding di bawahnya
                dasar_alur.append(l["litologi"])
            else:
                r_bawah, _ = _rank(L[i - 1])
                if r_bawah is not None and r_ini > r_bawah:
                    dasar_alur.append(l["litologi"])
    return jumlah, dasar_alur


# =====================================================================
# 6. DUGAAN LINGKUNGAN PENGENDAPAN (indikasi awal)
# =====================================================================
def _dugaan_lingkungan(stat, tren, n_erosional, ada_silang):
    klastik, karbonat = stat["persen_klastik"], stat["persen_karbonat"]
    campuran = stat["persen_campuran"]
    if karbonat >= 50:
        return "paparan karbonat laut dangkal dengan suplai sedimen klastik rendah"
    if tren["label"] == "menghalus" and klastik >= 60:
        if n_erosional >= 1 or ada_silang:
            return "sistem fluvial (pengisian alur sungai) atau urutan transgresif"
        return "urutan menghalus ke atas, misalnya akibat transgresi atau pengisian alur"
    if tren["label"] == "mengkasar" and klastik >= 60:
        return "urutan mengkasar ke atas, misalnya progradasi delta atau garis pantai (regresif)"
    if klastik >= 20 and (karbonat + campuran) >= 20:
        return "lingkungan transisi atau laut dangkal dengan suplai sedimen klastik yang berubah-ubah"
    return None


# =====================================================================
# 7. FUNGSI UTAMA
# =====================================================================
def interpretasi_litlog(layers):
    """Hasilkan statistik dan interpretasi singkat dari daftar lapisan.

    Args:
        layers: daftar dict dengan kunci urutan (1 = paling bawah), litologi,
            ketebalan_m, dan opsional ukuran_butir, kontak_bawah,
            struktur_sedimen, warna, ketebalan_ambigu.

    Returns:
        dict berisi kunci: kosong (bool), statistik, tren_butir, ringkasan,
        poin (daftar pasangan (aspek, kalimat)), dan peringatan (daftar teks).
    """
    L = _siapkan(layers)
    if not L:
        return {"kosong": True, "statistik": None, "tren_butir": None,
                "ringkasan": "Belum ada lapisan valid untuk diinterpretasikan.",
                "poin": [], "peringatan": []}

    stat = hitung_statistik(L)
    tren = hitung_tren_butir(L)
    kontak, dasar_alur = _analisis_kontak(L)
    teks_struktur = " ".join(l["struktur"] for l in L)
    ada_silang = "silang" in teks_struktur
    poin, peringatan = [], []

    # --- komposisi ---
    dom = stat["komposisi"][0]
    kal = f"Litologi dominan adalah {dom['litologi']} ({_f(dom['persen'], 0)}% dari total tebal)."
    if stat["persen_klastik"] >= 80:
        kal += " Kolom didominasi endapan klastik, menandakan suplai material rombakan dari daratan."
    elif stat["persen_karbonat"] >= 50:
        kal += " Dominasi batuan karbonat menandakan kondisi laut relatif jernih dengan suplai klastik rendah."
    elif stat["persen_klastik"] >= 20 and (stat["persen_karbonat"] + stat["persen_campuran"]) >= 20:
        kal += (" Perselingan klastik dan karbonat/napal menandakan suplai sedimen klastik yang berubah-ubah "
                "(misalnya akibat perubahan muka laut atau jarak ke sumber).")
    poin.append(("Komposisi", kal))

    # --- tren butir ---
    lbl, r = tren["label"], tren["r"]
    if lbl == "menghalus":
        kal = (f"Ukuran butir menghalus ke atas (r = {_f(r, 2)}), pola yang umum pada pengisian alur "
               "sungai atau urutan transgresif.")
    elif lbl == "mengkasar":
        kal = (f"Ukuran butir mengkasar ke atas (r = {_f(r, 2)}), pola yang umum pada progradasi "
               "delta atau garis pantai (regresif).")
    elif lbl == "tidak_jelas":
        kal = (f"Tidak tampak tren ukuran butir tunggal (r = {_f(r, 2)}); kemungkinan perselingan "
               "atau perubahan fasies yang berulang.")
    else:
        kal = ("Tren ukuran butir belum dapat ditentukan (dibutuhkan sedikitnya 3 lapisan klastik "
               "dengan ukuran butir berbeda).")
    if tren["asumsi"]:
        kal += f" {tren['asumsi']} lapisan memakai dugaan ukuran butir dari nama litologinya."
    poin.append(("Tren ukuran butir", kal))

    # --- kontak ---
    if kontak["erosional"]:
        kal = (f"Terdapat {kontak['erosional']} kontak erosional, indikasi bidang erosi atau jeda "
               "pengendapan (hiatus).")
        if dasar_alur:
            kal += (f" Kontak erosional di dasar lapisan kasar ({', '.join(sorted(set(dasar_alur)))}) "
                    "khas untuk dasar endapan alur (channel).")
        poin.append(("Kontak", kal))
    if kontak["gradasional"]:
        poin.append(("Kontak", f"Terdapat {kontak['gradasional']} kontak gradasional, menandakan "
                               "peralihan kondisi pengendapan yang bertahap."))

    # --- litologi khusus ---
    ada = {l["litologi"] for l in L}
    kasar_khusus = sorted(ada & {"konglomerat", "breksi"})
    if kasar_khusus:
        poin.append(("Energi pengendapan", f"Hadirnya {' dan '.join(kasar_khusus)} menandakan energi "
                     "pengendapan tinggi dan/atau sumber sedimen yang dekat."))
    if "tuf" in ada:
        poin.append(("Vulkanisme", "Lapisan tuf menandakan pengaruh aktivitas vulkanik (jatuhan atau "
                                   "aliran piroklastik)."))
    if any(l["litologi"] in HALUS and ("hitam" in l["warna"] or "gelap" in l["warna"]) for l in L):
        poin.append(("Kondisi redoks", "Material halus berwarna gelap dapat menandakan kondisi reduktif atau "
                                       "kaya bahan organik; perlu dikonfirmasi (misalnya kandungan karbon)."))

    # --- struktur sedimen ---
    struktur = []
    if ada_silang:
        struktur.append("perlapisan silang-siur menunjukkan transport oleh arus searah (aliran sungai atau arus pasang surut)")
    if "laminasi" in teks_struktur:
        struktur.append("laminasi menunjukkan pengendapan pada energi rendah hingga sedang")
    if "fosil" in teks_struktur:
        struktur.append("kehadiran fosil menunjukkan kemungkinan lingkungan laut atau payau; jenis fosil perlu diidentifikasi")
    if struktur:
        poin.append(("Struktur sedimen", "; ".join(struktur).capitalize() + "."))

    # --- dugaan lingkungan ---
    dugaan = _dugaan_lingkungan(stat, tren, kontak["erosional"], ada_silang)
    if dugaan:
        poin.append(("Dugaan lingkungan", f"Indikasi awal mengarah ke {dugaan}."))
    else:
        poin.append(("Dugaan lingkungan", "Belum dapat disimpulkan dari data yang tersedia; "
                                          "tambahkan ukuran butir, kontak, dan struktur sedimen."))

    # --- peringatan kualitas data ---
    n_amb = sum(l["ambigu"] for l in L)
    if n_amb:
        peringatan.append(f"{n_amb} dari {len(L)} lapisan memiliki ketebalan perkiraan, sehingga statistik tebal bersifat perkiraan.")
    asing = sorted(ada - LITOLOGI_DIKENAL)
    if asing:
        peringatan.append("Litologi di luar daftar tidak ikut ditafsirkan: " + ", ".join(asing) + ".")
    if len(L) < 3:
        peringatan.append("Kurang dari 3 lapisan: interpretasi sangat terbatas.")

    # --- ringkasan ---
    tren_kata = {"menghalus": "menghalus ke atas", "mengkasar": "mengkasar ke atas",
                 "tidak_jelas": "tanpa tren butir yang jelas",
                 "tidak_cukup_data": "dengan tren butir yang belum dapat ditentukan"}[lbl]
    ringkasan = (f"Kolom setebal {_f(stat['total_tebal_m'])} m terdiri dari {stat['jumlah_lapisan']} lapisan, "
                 f"didominasi {dom['litologi']} ({_f(dom['persen'], 0)}%), {tren_kata}. ")
    ringkasan += (f"Indikasi awal mengarah ke {dugaan}. " if dugaan
                  else "Lingkungan pengendapan belum dapat disimpulkan dari data ini. ")
    ringkasan += "Ini adalah interpretasi awal berbasis aturan yang perlu dikonfirmasi dengan data lapangan lain."

    return {"kosong": False, "statistik": stat, "tren_butir": tren,
            "ringkasan": ringkasan, "poin": poin, "peringatan": peringatan}


# =====================================================================
# 8. FORMAT TEKS (untuk unduhan)
# =====================================================================
def teks_interpretasi(hasil):
    """Ubah hasil interpretasi menjadi teks polos (untuk berkas unduhan)."""
    baris = ["INTERPRETASI SINGKAT LITOLOG", "=" * 30, "", hasil["ringkasan"], ""]
    if hasil["statistik"]:
        s = hasil["statistik"]
        baris += ["STATISTIK DESKRIPTIF",
                  f"- Jumlah lapisan   : {s['jumlah_lapisan']}",
                  f"- Total tebal      : {_f(s['total_tebal_m'], 2)} m",
                  f"- Rata-rata tebal  : {_f(s['rata_tebal_m'], 2)} m",
                  f"- Median tebal     : {_f(s['median_tebal_m'], 2)} m",
                  f"- Lapisan tertebal : {s['tertebal'][0]} ({_f(s['tertebal'][1], 2)} m)",
                  f"- Lapisan tertipis : {s['tertipis'][0]} ({_f(s['tertipis'][1], 2)} m)",
                  "", "KOMPOSISI LITOLOGI (menurut ketebalan)"]
        baris += [f"- {k['litologi']}: {_f(k['tebal_m'], 2)} m ({_f(k['persen'], 1)}%), {k['jumlah']} lapisan"
                  for k in s["komposisi"]]
        baris.append("")
    if hasil["poin"]:
        baris.append("POIN INTERPRETASI")
        baris += [f"- {a}: {k}" for a, k in hasil["poin"]]
        baris.append("")
    if hasil["peringatan"]:
        baris.append("CATATAN KUALITAS DATA")
        baris += [f"- {p}" for p in hasil["peringatan"]]
    return "\n".join(baris)
