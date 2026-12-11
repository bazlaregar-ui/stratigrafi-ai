"""Tugas 3: uji satu panggilan API. Jalankan: python test_api.py"""
import os

from dotenv import load_dotenv
from google import genai

load_dotenv()
key = os.getenv("GEMINI_API_KEY")
model = os.getenv("MODEL_NAME")
if not key or not model:
    raise SystemExit("Isi GEMINI_API_KEY dan MODEL_NAME di file .env dulu.")

client = genai.Client(api_key=key)
resp = client.models.generate_content(
    model=model,
    contents="Sebutkan tiga jenis batuan sedimen klastik dalam satu kalimat.",
)
print(resp.text)
