"""Ekstraksi catatan lapangan -> daftar lapisan sesuai kontrak (milik Orang A)."""
import json
import os
import time

from dotenv import load_dotenv
from pydantic import ValidationError

from prompts import buat_prompt
from schema import HasilMentah, Lapisan

load_dotenv()

FAKTOR = {"m": 1.0, "cm": 0.01, "ft": 0.3048}
TEBAL_DEFAULT_M = 1.0   # dipakai jika ketebalan tidak disebut di catatan
PAGAR = chr(96) * 3     # tiga tanda backtick
_client = None


# ---------------- Panggilan LLM ----------------
def _get_client():
    global _client
    if _client is None:
        from google import genai   # diimpor di sini agar uji offline tidak butuh paket
        key = os.getenv("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY belum diatur di file .env")
        _client = genai.Client(api_key=key)
    return _client


def panggil_llm(prompt: str) -> str:
    from google.genai import types
    model = os.getenv("MODEL_NAME")
    if not model:
        raise RuntimeError("MODEL_NAME belum diatur di file .env")
    resp = _get_client().models.generate_content(
        model=model,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json", temperature=0),
    )
    return resp.text


def bersihkan_json(teks: str) -> str:
    """Buang pagar kode (json) jika LLM membungkus keluarannya."""
    teks = (teks or "").strip()
    if teks.startswith(PAGAR):
        teks = teks.replace(PAGAR + "json", "").replace(PAGAR, "")
    return teks.strip()


def ekstrak_mentah(teks: str, arah: str, maks_coba: int = 3) -> HasilMentah:
    prompt_dasar = buat_prompt(teks, arah)
    prompt = prompt_dasar
    galat = None
    for percobaan in range(1, maks_coba + 1):
        try:
            keluaran = bersihkan_json(panggil_llm(prompt))
            return HasilMentah.model_validate(json.loads(keluaran))
        except (json.JSONDecodeError, ValidationError) as e:
            # JSON rusak: beri tahu LLM kesalahannya pada percobaan berikutnya
            galat = e
            prompt = (prompt_dasar + "\n\nPercobaan sebelumnya gagal karena: "
                      + str(e)[:300] + "\nPerbaiki dan kembalikan JSON valid saja.")
        except Exception as e:
            # Galat API (jaringan, kuota, server): tunggu lalu coba lagi
            galat = e
            time.sleep(2 ** percobaan)
    raise RuntimeError(f"Ekstraksi gagal setelah {maks_coba} percobaan: {galat}")


# ---------------- Normalisasi ke kontrak ----------------
def ke_kontrak(hasil: HasilMentah, arah: str) -> list[dict]:
    """Ubah keluaran mentah LLM menjadi daftar sesuai kontrak (urutan 1 = bawah)."""
    if arah not in ("atas_ke_bawah", "bawah_ke_atas"):
        raise ValueError("arah harus 'atas_ke_bawah' atau 'bawah_ke_atas'")

    daftar = []
    for l in hasil.lapisan:
        catatan = [l.catatan_ai] if l.catatan_ai else []
        faktor = FAKTOR[l.satuan]
        t_min, t_max = l.tebal_min, l.tebal_max
        if t_min is None and t_max is not None:      # hanya batas atas yang disebut
            t_min, t_max = t_max, None
        if t_min is not None and t_max is not None and t_max < t_min:
            t_min, t_max = t_max, t_min               # rentang terbalik

        if t_min is None:                             # ketebalan tidak disebut
            nilai, ambigu = TEBAL_DEFAULT_M, True
            catatan.append("ketebalan tidak disebut, default 1.0 m")
        elif t_max is not None:                       # rentang -> nilai tengah
            nilai = (t_min + t_max) / 2 * faktor
            ambigu = True
            catatan.append(f"rentang {t_min:g}-{t_max:g} {l.satuan}")
        else:
            nilai = t_min * faktor
            ambigu = l.perkiraan

        if l.satuan != "m" and t_min is not None:
            catatan.append(f"satuan asli: {l.satuan}")

        daftar.append({
            "litologi": l.litologi.strip().lower(),
            "ketebalan_m": round(nilai, 3),
            "ukuran_butir": l.ukuran_butir,
            "kontak_bawah": l.kontak_bawah,
            "struktur_sedimen": l.struktur_sedimen,
            "warna": l.warna,
            "ketebalan_ambigu": ambigu,
            "catatan_ai": "; ".join(catatan) if catatan else None,
        })

    if arah == "atas_ke_bawah":      # teks dari atas -> balik agar 1 = paling bawah
        daftar.reverse()
    for i, d in enumerate(daftar, start=1):
        d["urutan"] = i
    return daftar


# ---------------- Fungsi publik ----------------
def extract_layers(teks: str, arah: str = "atas_ke_bawah") -> list[dict]:
    """Ekstrak lapisan batuan dari catatan lapangan.

    Args:
        teks: catatan lapangan (teks bebas, bahasa Indonesia).
        arah: 'atas_ke_bawah' atau 'bawah_ke_atas' (urutan penulisan di teks).

    Returns:
        Daftar dict sesuai kontrak. urutan 1 = lapisan paling bawah,
        ketebalan_m dalam meter. Daftar kosong jika tidak ada lapisan.

    Raises:
        ValueError: jika arah tidak valid.
        RuntimeError: jika ekstraksi gagal setelah beberapa percobaan.
    """
    if arah not in ("atas_ke_bawah", "bawah_ke_atas"):
        raise ValueError("arah harus 'atas_ke_bawah' atau 'bawah_ke_atas'")
    if not teks or not teks.strip():
        return []
    hasil = ekstrak_mentah(teks, arah)
    daftar = ke_kontrak(hasil, arah)
    return [Lapisan(**d).model_dump() for d in daftar]   # validasi kontrak final
