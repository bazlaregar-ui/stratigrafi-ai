"""Uji run_batch dan evaluate dengan LLM palsu, di folder sementara.
Aman dijalankan kapan saja: tidak menyentuh data/ maupun eval/hasil milik proyekmu."""
import io
import json
import os
import sys
import tempfile
from contextlib import redirect_stdout
from unittest.mock import patch

PROYEK = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, PROYEK)
import extract  # noqa: E402
from eval import evaluate, run_batch  # noqa: E402

TEKS = ("Paling atas batupasir kasar, tebal sekitar 2 m, kontak erosional. Batulempung "
        "hitam, tebal 50 cm, kontak tegas. Batugamping krem, tebal 1-2 m.")
KUNCI = {"arah": "atas_ke_bawah", "tag": ["rentang", "satuan_cm"], "lapisan": [
    {"urutan": 1, "litologi": "batugamping", "ketebalan_m": 1.5, "kontak_bawah": None},
    {"urutan": 2, "litologi": "batulempung", "ketebalan_m": 0.5, "kontak_bawah": "tegas"},
    {"urutan": 3, "litologi": "batupasir", "ketebalan_m": 2.0, "kontak_bawah": "erosional"}]}

# LLM palsu: ketebalan batupasir salah (4 m, seharusnya 2), kontak batulempung salah
BALASAN = json.dumps({"lapisan": [
    {"litologi": "batupasir", "tebal_min": 4, "kontak_bawah": "erosional"},
    {"litologi": "batulempung", "tebal_min": 50, "satuan": "cm", "kontak_bawah": "gradasional"},
    {"litologi": "batugamping", "tebal_min": 1, "tebal_max": 2}]})

asal = os.getcwd()
with tempfile.TemporaryDirectory() as tmp:
    os.chdir(tmp)
    try:
        os.makedirs("data/catatan"); os.makedirs("data/kunci_jawaban")
        with open("data/catatan/t01.txt", "w", encoding="utf-8") as f:
            f.write(TEKS)
        with open("data/kunci_jawaban/t01.json", "w", encoding="utf-8") as f:
            json.dump(KUNCI, f)
        with patch.object(extract, "panggil_llm", return_value=BALASAN):
            run_batch.main(jeda_detik=0)
        buf = io.StringIO()
        with redirect_stdout(buf):
            evaluate.main()
        out = buf.getvalue()
    finally:
        os.chdir(asal)

print(out)
assert "litologi : 100.0 %" in out
assert "ketebalan: 66.7 %" in out        # 2 dari 3 benar
assert "kontak   : 50.0 %" in out        # 1 dari 2 benar
print("UJI EVALUASI OFFLINE LOLOS")
