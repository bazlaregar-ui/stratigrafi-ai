# Stratigrafi AI

Aplikasi berbasis Streamlit untuk mengolah catatan lapangan geologi menjadi tabel lapisan yang bisa disunting, menampilkan visualisasi kolom stratigrafi, serta mengekspor hasil ke format PNG, PDF, JSON, dan CSV.

## Struktur Utama Proyek
- `app.py`: Antarmuka utama aplikasi Streamlit (input catatan, koreksi lapisan, visualisasi, dan unduhan).
- `schemas.py`: Skema/struktur data lapisan stratigrafi.
- `cek_data_uji.py`: Skrip validasi set data uji (`c01`–`c10`).
- `data/catatan/`: Berkas catatan lapangan uji (`c01.txt`–`c10.txt`).
- `data/kunci_jawaban/`: Berkas kunci jawaban uji (`c01.json`–`c10.json`).

## Cara Menjalankan
1. Aktifkan lingkungan virtual (`venv`) di terminal:
   ```powershell
   .\venv\Scripts\Activate.ps1
   ```
   2. Jalankan skrip validasi data uji:
```powershell
python cek_data_uji.py
```
3. Jalankan aplikasi Streamlit:
```powershell
python -m streamlit run app.py
```
## Catatan Proyek
- Modul pendukung dan data uji yang ada di proyek antara lain `gemini_extractor.py`, `mock.py`, `cek_data_uji.py`, serta berkas contoh di `sample_json/` dan `eval/`.
- Jika modul akhir (`extract.py` dan `plot.py`) sudah tersedia, sesuaikan impor serta pemanggilannya di `app.py` lalu uji ulang alur aplikasi.