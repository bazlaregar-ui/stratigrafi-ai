"""Pola arsir, warna, dan lebar balok. Sesuaikan dengan simbol dari diktat kuliah."""

POLA = {
    "batupasir":   {"hatch": "..",  "warna": "#F2E3A1"},
    "batulanau":   {"hatch": ".-",  "warna": "#DCD6B8"},
    "batulempung": {"hatch": "--",  "warna": "#C9D3C1"},
    "serpih":      {"hatch": "---", "warna": "#9AA5A0"},
    "napal":       {"hatch": "-+",  "warna": "#C8DDD2"},
    "batugamping": {"hatch": "+",   "warna": "#BFE0F0"},
    "konglomerat": {"hatch": "oo",  "warna": "#E8C9A0"},
    "breksi":      {"hatch": "**",  "warna": "#E3B7A0"},
    "tuf":         {"hatch": "xx",  "warna": "#D9C7E3"},
}

POLA_DEFAULT = {"hatch": "", "warna": "#D0D0D0"}

# Skala ukuran butir -> lebar balok (makin kasar makin lebar)
SKALA_BUTIR = [
    ("lempung", 0.40),
    ("lanau", 0.50),
    ("pasir halus", 0.60),
    ("pasir sedang", 0.70),
    ("pasir kasar", 0.80),
    ("kerikil", 0.90),
    ("bongkah", 1.00),
]

LEBAR = dict(SKALA_BUTIR)
LEBAR_DEFAULT = 0.70


def dikenal(litologi) -> bool:
    return (litologi or "").strip().lower() in POLA


def pola_untuk(litologi) -> dict:
    return POLA.get((litologi or "").strip().lower(), POLA_DEFAULT)


def lebar_untuk(ukuran_butir) -> float:
    return LEBAR.get((ukuran_butir or "").strip().lower(), LEBAR_DEFAULT)