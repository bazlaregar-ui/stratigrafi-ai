import os
from dotenv import load_dotenv

load_dotenv()
key = os.getenv("GEMINI_API_KEY")
model = os.getenv("MODEL_NAME")

print("API key terbaca :", "ya" if key else "TIDAK")
print("Panjang key     :", len(key) if key else 0)
print("Model           :", model)
