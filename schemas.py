from pydantic import BaseModel, Field


class LayerItem(BaseModel):
    no: int = Field(..., ge=1, description="Nomor urut lapisan")
    litologi: str = Field(..., min_length=1, description="Jenis litologi batuan")
    ketebalan_m: float = Field(..., ge=0.0, description="Ketebalan lapisan dalam meter")
    warna: str = Field(default="", description="Warna segar atau lapuk batuan")
    struktur_sedimen: str = Field(default="", description="Struktur sedimen yang teramati")
    catatan: str = Field(default="", description="Catatan tambahan lapangan")