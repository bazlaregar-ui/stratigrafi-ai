"""Penghubung antara app.py (milik C) dan mesin ekstraksi extract.py (milik A)."""
from extract import extract_layers

# False: hasil dikembalikan dengan lapisan PALING BAWAH di baris pertama (kontrak tim).
# Ubah ke True jika tabel di app.py menganggap baris pertama = lapisan PALING ATAS.
BALIK_URUTAN = True


def extract_layers_with_gemini(teks: str, arah: str = "atas_ke_bawah") -> list[dict]:
    hasil = extract_layers(teks, arah)
    if BALIK_URUTAN:
        hasil = list(reversed(hasil))
    return hasil
