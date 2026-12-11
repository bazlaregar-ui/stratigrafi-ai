"""Tugas 5: lihat keluaran mentah LLM untuk satu catatan.
Jalankan: python coba_satu.py data/catatan/c01.txt atas_ke_bawah
"""
import json
import sys

from extract import bersihkan_json, extract_layers, panggil_llm
from prompts import buat_prompt

path = sys.argv[1] if len(sys.argv) > 1 else "data/catatan/c01.txt"
arah = sys.argv[2] if len(sys.argv) > 2 else "atas_ke_bawah"
with open(path, encoding="utf-8") as f:
    teks = f.read()

print("=== Keluaran mentah LLM ===")
print(bersihkan_json(panggil_llm(buat_prompt(teks, arah))))
print("\n=== Hasil akhir (sesuai kontrak) ===")
print(json.dumps(extract_layers(teks, arah), indent=2, ensure_ascii=False))
