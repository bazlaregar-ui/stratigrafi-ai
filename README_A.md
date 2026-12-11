# Paket kode Orang A (Mesin AI)

Salin SEMUA isi folder ini ke folder utama repo (sejajar dengan folder venv).
.env TIDAK termasuk: buat sendiri berisi GEMINI_API_KEY dan MODEL_NAME.
Folder data/ dikelola Orang C; paket ini tidak membawa data uji.

Urutan pemakaian:
1. python cek_env.py          -> key dan model terbaca
2. python test_api.py         -> koneksi LLM jalan (jika 404: ganti MODEL_NAME)
3. python test_offline.py     -> 18 uji tanpa API, harus OK semua
4. python test_eval_offline.py -> uji skrip evaluasi (aman, memakai folder sementara)
5. python coba_satu.py <file_catatan.txt> atas_ke_bawah   -> uji nyata 1 catatan
6. Setelah data uji dari C lengkap: python eval/run_batch.py lalu python eval/evaluate.py
