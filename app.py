import io
import json
import matplotlib.pyplot as plt
import streamlit as st

try:
    from gemini_extractor import extract_layers_with_gemini as _extract_gemini
except ImportError:
    _extract_gemini = None

try:
    from gemini_extractor import BALIK_URUTAN as _TABEL_ATAS_DULU
except ImportError:
    _TABEL_ATAS_DULU = False

try:
    from plot import plot_column as _plot_b, save_figure as _save_b
except Exception:
    _plot_b = None
    _save_b = None

try:
    from interpretasi import interpretasi_litlog, teks_interpretasi
except Exception:
    interpretasi_litlog = None
    teks_interpretasi = None

from mock import extract_layers as _extract_mock

KONTAK = ["tegas", "erosional", "gradasional"]
BUTIR = [
    "lempung",
    "lanau",
    "pasir halus",
    "pasir sedang",
    "pasir kasar",
    "kerikil",
    "bongkah",
]
KOLOM = [
    "no",
    "litologi",
    "ketebalan_m",
    "ukuran_butir",
    "kontak_bawah",
    "struktur_sedimen",
    "warna",
    "ketebalan_ambigu",
    "catatan",
]
MAKS_KARAKTER = 6000

st.set_page_config(page_title="Kolom Stratigrafi Otomatis", layout="wide")
st.title("Kolom Stratigrafi Otomatis")
st.caption(
    "Tempel catatan lapangan, periksa hasil ekstraksi, lalu unduh data atau grafik kolom stratigrafinya."
)


def _normalisasi_baris(raw_layers: list[dict]) -> list[dict]:
    """Menyelaraskan dict hasil ekstraksi/editan ke struktur kolom tabel."""
    bersih: list[dict] = []
    for idx, item in enumerate(raw_layers, start=1):
        litologi = str(item.get("litologi") or "").strip()
        try:
            tebal = float(item.get("ketebalan_m") or 0.0)
        except (TypeError, ValueError):
            tebal = 0.0

        ukuran = item.get("ukuran_butir")
        if ukuran not in BUTIR:
            ukuran = None

        kontak = item.get("kontak_bawah")
        if kontak not in KONTAK:
            kontak = None

        bersih.append(
            {
                "no": idx,
                "litologi": litologi,
                "ketebalan_m": max(0.0, tebal),
                "ukuran_butir": ukuran,
                "kontak_bawah": kontak,
                "struktur_sedimen": str(item.get("struktur_sedimen") or "").strip(),
                "warna": str(item.get("warna") or "").strip(),
                "ketebalan_ambigu": bool(item.get("ketebalan_ambigu", False)),
                "catatan": str(item.get("catatan") or item.get("catatan_ai") or "").strip(),
            }
        )
    return bersih


@st.cache_data(show_spinner=False)
def ekstrak_cached(teks: str, arah: str) -> tuple[list[dict], str]:
    """Ekstraksi dengan cache agar teks dan arah yang sama tidak memanggil API berulang."""
    if _extract_gemini is not None:
        try:
            hasil = _extract_gemini(teks, arah=arah)
            return _normalisasi_baris(hasil), "GEMINI"
        except Exception:
            hasil_mock = _extract_mock(teks, arah=arah)
            return _normalisasi_baris(hasil_mock), "MOCK_FALLBACK"

    hasil_mock = _extract_mock(teks, arah=arah)
    return _normalisasi_baris(hasil_mock), "MOCK"


def tabel_ke_layers(rows: list[dict]) -> list[dict]:
    """Ubah data tabel hasil editan menjadi daftar dict lapisan yang valid."""
    valid_layers: list[dict] = []
    for row in rows:
        litologi = str(row.get("litologi") or "").strip().lower()
        try:
            tebal = float(row.get("ketebalan_m") or 0.0)
        except (TypeError, ValueError):
            tebal = 0.0

        if not litologi or tebal <= 0:
            continue

        valid_layers.append(
            {
                "no": len(valid_layers) + 1,
                "litologi": litologi,
                "ketebalan_m": tebal,
                "ukuran_butir": row.get("ukuran_butir") or None,
                "kontak_bawah": row.get("kontak_bawah") or None,
                "struktur_sedimen": str(row.get("struktur_sedimen") or "").strip(),
                "warna": str(row.get("warna") or "").strip(),
                "ketebalan_ambigu": bool(row.get("ketebalan_ambigu", False)),
                "catatan": str(row.get("catatan") or "").strip(),
            }
        )
    return valid_layers


def buat_plot_sementara(layers: list[dict], judul: str):
    """Plot ketebalan lapisan sementara dengan urutan #1 di bawah agar tidak terpotong."""
    urutan_tampil = list(reversed(layers))
    tinggi_fig = max(4.0, len(urutan_tampil) * 0.85)
    fig, ax = plt.subplots(figsize=(7.5, tinggi_fig))

    label_y = [
        f"#{item['no']} {item['litologi'].title()} ({item['ketebalan_m']:.2f} m)"
        for item in urutan_tampil
    ]
    nilai_x = [item["ketebalan_m"] for item in urutan_tampil]

    bars = ax.barh(label_y, nilai_x, height=0.55)
    ax.bar_label(bars, fmt="%.2f m", padding=4)
    ax.set_xlim(0, max(nilai_x) * 1.18 if nilai_x else 1.0)
    ax.set_xlabel("Ketebalan (m)")
    ax.set_ylabel("Lapisan")
    ax.set_title(
        judul.strip() if judul.strip() else "Kolom Ketebalan Lapisan (Sementara)",
        pad=10,
    )
    ax.spines["top"].set_visible(False)
    ax.spines["right"].set_visible(False)
    fig.subplots_adjust(left=0.32, right=0.95, top=0.88, bottom=0.14)
    return fig


def layers_untuk_plot(layers: list[dict]) -> list[dict]:
    """Ubah baris tabel ke format plot B: urutan 1 = lapisan PALING BAWAH."""
    urut = list(reversed(layers)) if _TABEL_ATAS_DULU else list(layers)
    hasil = []
    for i, item in enumerate(urut, start=1):
        d = dict(item)
        d["urutan"] = i
        d["struktur_sedimen"] = d.get("struktur_sedimen") or None
        d["warna"] = d.get("warna") or None
        d["catatan_ai"] = d.get("catatan") or None
        hasil.append(d)
    return hasil


def gambar_kolom(layers: list[dict], judul: str):
    """Gambar kolom stratigrafi (plot B). Jika gagal, pakai grafik sementara."""
    if _plot_b is None:
        return buat_plot_sementara(layers, judul), "Plot kolom stratigrafi (plot.py) belum ditemukan; memakai grafik sementara."
    try:
        return _plot_b(layers_untuk_plot(layers), judul=judul.strip()), ""
    except Exception as e:
        return buat_plot_sementara(layers, judul), f"Plot kolom stratigrafi gagal ({type(e).__name__}: {e}); memakai grafik sementara."


def figure_ke_bytes(fig, fmt: str) -> bytes:
    if _save_b is not None:
        try:
            return _save_b(fig, fmt)
        except Exception:
            pass
    buf = io.BytesIO()
    fig.savefig(buf, format=fmt, bbox_inches="tight")
    buf.seek(0)
    return buf.getvalue()


def layers_ke_csv_bytes(layers: list[dict]) -> bytes:
    lines = [",".join(KOLOM)]
    for item in layers:
        vals = []
        for col in KOLOM:
            val = item.get(col)
            text = "" if val is None else str(val).replace('"', '""')
            vals.append(f'"{text}"')
        lines.append(",".join(vals))
    return "\n".join(lines).encode("utf-8")


def tampilkan_interpretasi(layers: list[dict]) -> None:
    """Tampilkan statistik deskriptif dan interpretasi singkat litolog."""
    import pandas as pd

    st.subheader("4. Interpretasi singkat")
    if interpretasi_litlog is None:
        st.info("Modul interpretasi (interpretasi.py) belum tersedia.")
        return
    try:
        hasil = interpretasi_litlog(layers_untuk_plot(layers))
    except Exception as e:
        st.warning(f"Interpretasi gagal dibuat ({type(e).__name__}).")
        return
    if hasil["kosong"]:
        st.info(hasil["ringkasan"])
        return

    st.caption(
        "Interpretasi awal berbasis aturan dari data pada tabel di atas. "
        "Perlu dikonfirmasi dengan data lapangan lain."
    )
    st.info(hasil["ringkasan"])

    s = hasil["statistik"]
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Jumlah lapisan", s["jumlah_lapisan"])
    c2.metric("Total tebal (m)", f"{s['total_tebal_m']:.2f}")
    c3.metric("Rata-rata tebal (m)", f"{s['rata_tebal_m']:.2f}")
    c4.metric("Lapisan tertebal", f"{s['tertebal'][0]} ({s['tertebal'][1]:.2f} m)")

    st.markdown("**Komposisi litologi (menurut ketebalan)**")
    tabel = pd.DataFrame(
        [
            {
                "Litologi": k["litologi"],
                "Jumlah lapisan": k["jumlah"],
                "Tebal (m)": round(k["tebal_m"], 2),
                "Persen (%)": round(k["persen"], 1),
            }
            for k in s["komposisi"]
        ]
    ).set_index("Litologi")
    st.table(tabel)

    st.markdown("**Poin interpretasi**")
    for aspek, kalimat in hasil["poin"]:
        st.markdown(f"- **{aspek}:** {kalimat}")
    for peringatan in hasil["peringatan"]:
        st.warning(peringatan)

    st.download_button(
        "Unduh interpretasi (TXT)",
        teks_interpretasi(hasil).encode("utf-8"),
        "interpretasi.txt",
        "text/plain",
    )


# 1. Input
st.subheader("1. Catatan lapangan")
teks = st.text_area(
    "Tempel catatan lapangan di sini",
    height=200,
    max_chars=MAKS_KARAKTER,
    placeholder="Contoh: Paling atas batupasir kasar abu-abu, tebal sekitar 2 m...",
)
arah_label = st.radio(
    "Urutan penulisan di catatan",
    ["Dari atas ke bawah", "Dari bawah ke atas"],
    horizontal=True,
)
arah = "atas_ke_bawah" if arah_label == "Dari atas ke bawah" else "bawah_ke_atas"
judul = st.text_input("Judul kolom (opsional)")

if st.button("Proses", type="primary"):
    if not teks.strip():
        st.warning("Tempel catatan lapangan terlebih dahulu.")
    else:
        try:
            with st.spinner("Mengekstrak lapisan..."):
                hasil, sumber = ekstrak_cached(teks, arah)
        except Exception:
            st.error("Terjadi kesalahan saat memproses catatan. Silakan coba lagi.")
        else:
            if sumber == "MOCK":
                st.warning("Mode MOCK: menampilkan data contoh, bukan hasil ekstraksi AI.")
            elif sumber == "MOCK_FALLBACK":
                st.warning(
                    "Ekstraksi Gemini belum aktif atau gagal; sementara memakai data contoh (MOCK)."
                )

            if not hasil:
                st.info("Tidak ada lapisan batuan yang ditemukan di teks ini.")
                st.session_state.pop("tabel", None)
            else:
                st.session_state["tabel"] = hasil
                st.session_state["versi"] = st.session_state.get("versi", 0) + 1

def _rows_ke_kolom_dict(rows: list[dict]) -> dict[str, list]:
    return {col: [row.get(col) for row in rows] for col in KOLOM}


def _kolom_dict_ke_rows(data_dict: dict[str, list]) -> list[dict]:
    if not data_dict:
        return []
    panjang = max((len(v) for v in data_dict.values()), default=0)
    rows: list[dict] = []
    for i in range(panjang):
        row = {col: data_dict.get(col, [None] * panjang)[i] for col in KOLOM}
        rows.append(row)
    return rows


# 2. Tabel konfirmasi
layers: list[dict] = []
if "tabel" in st.session_state:
    st.subheader("2. Periksa dan koreksi hasil")
    st.caption(
        "Anda bisa mengedit sel, menambah baris, atau menghapus baris sebelum membuat grafik. "
        + (
            "Baris pertama = lapisan paling ATAS."
            if _TABEL_ATAS_DULU
            else "Baris pertama = lapisan paling BAWAH."
        )
    )
    versi = st.session_state.get("versi", 0)
    try:
        editan_raw = st.data_editor(
            _rows_ke_kolom_dict(st.session_state["tabel"]),
            key=f"editor_{versi}",
            num_rows="dynamic",
            column_config={
                "no": st.column_config.NumberColumn("No", min_value=1, step=1),
                "litologi": st.column_config.TextColumn("Litologi"),
                "ketebalan_m": st.column_config.NumberColumn(
                    "Tebal (m)", min_value=0.0, step=0.1, format="%.2f"
                ),
                "ukuran_butir": st.column_config.SelectboxColumn(
                    "Ukuran butir", options=BUTIR
                ),
                "kontak_bawah": st.column_config.SelectboxColumn(
                    "Kontak bawah", options=KONTAK
                ),
                "struktur_sedimen": st.column_config.TextColumn("Struktur sedimen"),
                "warna": st.column_config.TextColumn("Warna"),
                "ketebalan_ambigu": st.column_config.CheckboxColumn("Perkiraan?"),
                "catatan": st.column_config.TextColumn("Catatan"),
            },
            use_container_width=True,
        )
        editan_rows = (
            _kolom_dict_ke_rows(editan_raw)
            if isinstance(editan_raw, dict)
            else editan_raw
        )
        layers = tabel_ke_layers(editan_rows)
    except Exception:
        st.warning(
            "Tabel interaktif (data_editor) diblokir kebijakan keamanan Windows. "
            "Menampilkan mode edit per baris sebagai cadangan."
        )
        current_rows = list(st.session_state["tabel"])
        edited_fallback: list[dict] = []

        for idx, r in enumerate(current_rows):
            with st.expander(f"Lapisan #{idx + 1} — {r.get('litologi') or 'Baru'}", expanded=(idx == 0)):
                c_lit, c_tebal, c_amb = st.columns([2, 1, 1])
                lit = c_lit.text_input("Litologi", value=str(r.get("litologi") or ""), key=f"lit_{versi}_{idx}")
                tebal = c_tebal.number_input(
                    "Tebal (m)",
                    min_value=0.0,
                    step=0.1,
                    value=float(r.get("ketebalan_m") or 0.0),
                    format="%.2f",
                    key=f"tebal_{versi}_{idx}",
                )
                amb = c_amb.checkbox(
                    "Perkiraan?",
                    value=bool(r.get("ketebalan_ambigu", False)),
                    key=f"amb_{versi}_{idx}",
                )

                c_butir, c_kontak, c_warna = st.columns(3)
                butir_val = r.get("ukuran_butir")
                butir_idx = (BUTIR.index(butir_val) + 1) if butir_val in BUTIR else 0
                butir_pilih = c_butir.selectbox(
                    "Ukuran butir",
                    [None] + BUTIR,
                    index=butir_idx,
                    key=f"butir_{versi}_{idx}",
                )

                kontak_val = r.get("kontak_bawah")
                kontak_idx = (KONTAK.index(kontak_val) + 1) if kontak_val in KONTAK else 0
                kontak_pilih = c_kontak.selectbox(
                    "Kontak bawah",
                    [None] + KONTAK,
                    index=kontak_idx,
                    key=f"kontak_{versi}_{idx}",
                )

                warna = c_warna.text_input(
                    "Warna",
                    value=str(r.get("warna") or ""),
                    key=f"warna_{versi}_{idx}",
                )

                c_str, c_cat = st.columns(2)
                struktur = c_str.text_input(
                    "Struktur sedimen",
                    value=str(r.get("struktur_sedimen") or ""),
                    key=f"str_{versi}_{idx}",
                )
                catatan = c_cat.text_input(
                    "Catatan",
                    value=str(r.get("catatan") or ""),
                    key=f"cat_{versi}_{idx}",
                )

                edited_fallback.append(
                    {
                        "no": idx + 1,
                        "litologi": lit,
                        "ketebalan_m": tebal,
                        "ukuran_butir": butir_pilih,
                        "kontak_bawah": kontak_pilih,
                        "struktur_sedimen": struktur,
                        "warna": warna,
                        "ketebalan_ambigu": amb,
                        "catatan": catatan,
                    }
                )

        if st.button("+ Tambah Baris Lapisan", key=f"add_row_{versi}"):
            edited_fallback.append(
                {
                    "no": len(edited_fallback) + 1,
                    "litologi": "",
                    "ketebalan_m": 1.0,
                    "ukuran_butir": None,
                    "kontak_bawah": None,
                    "struktur_sedimen": "",
                    "warna": "",
                    "ketebalan_ambigu": False,
                    "catatan": "",
                }
            )
            st.session_state["tabel"] = edited_fallback
            st.rerun()

        st.session_state["tabel"] = edited_fallback
        layers = tabel_ke_layers(edited_fallback)

# 3. Plot dan unduhan
if "tabel" in st.session_state:
    st.subheader("3. Kolom stratigrafi")
    if not layers:
        st.info("Belum ada lapisan valid. Isi litologi dan ketebalan (> 0).")
    else:
        if any(item.get("ketebalan_ambigu") for item in layers):
            st.info(
                "Beberapa lapisan ditandai ketebalan perkiraan. Periksa kembali sebelum mengunduh."
            )
        try:
            fig, info_plot = gambar_kolom(layers, judul)
            if info_plot:
                st.warning(info_plot)
            st.pyplot(fig)

            c1, c2, c3, c4 = st.columns(4)
            c1.download_button(
                "Unduh PNG",
                figure_ke_bytes(fig, "png"),
                "kolom_stratigrafi.png",
                "image/png",
            )
            c2.download_button(
                "Unduh PDF",
                figure_ke_bytes(fig, "pdf"),
                "kolom_stratigrafi.pdf",
                "application/pdf",
            )
            c3.download_button(
                "Unduh JSON",
                json.dumps(layers, ensure_ascii=False, indent=2),
                "lapisan.json",
                "application/json",
            )
            c4.download_button(
                "Unduh CSV",
                layers_ke_csv_bytes(layers),
                "lapisan.csv",
                "text/csv",
            )
            plt.close(fig)
        except Exception:
            st.error("Gagal menggambar kolom. Periksa kembali nilai pada tabel.")

        tampilkan_interpretasi(layers)