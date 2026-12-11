from typing import Optional, Literal
from pydantic import BaseModel, Field


# ---- Apa yang diminta dari LLM (mentah, belum dikonversi) ----
class LapisanMentah(BaseModel):
    litologi: str
    tebal_min: Optional[float] = Field(default=None, gt=0)
    tebal_max: Optional[float] = Field(default=None, gt=0)
    satuan: Literal["m", "cm", "ft"] = "m"
    perkiraan: bool = False
    ukuran_butir: Optional[str] = None
    kontak_bawah: Optional[str] = None
    struktur_sedimen: Optional[str] = None
    warna: Optional[str] = None
    catatan_ai: Optional[str] = None


class HasilMentah(BaseModel):
    lapisan: list[LapisanMentah]


# ---- Kontrak final (dipakai B dan C) ----
class Lapisan(BaseModel):
    urutan: int = Field(ge=1)
    litologi: str
    ketebalan_m: float = Field(gt=0)
    ukuran_butir: Optional[str] = None
    kontak_bawah: Optional[str] = None
    struktur_sedimen: Optional[str] = None
    warna: Optional[str] = None
    ketebalan_ambigu: bool = False
    catatan_ai: Optional[str] = None
