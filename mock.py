import json
import json
from pathlib import Path
from pydantic import ValidationError
from schemas import LayerItem

SAMPLE_PATH = Path("data/sample_json/contoh_realistis.json")


def extract_layers(teks: str, arah: str = "atas_ke_bawah") -> list[dict]:
    """Mengembalikan data tiruan lapisan stratigrafi yang telah divalidasi skemanya."""
    if not SAMPLE_PATH.exists():
        return []

    with SAMPLE_PATH.open("r", encoding="utf-8") as f:
        raw_layers = json.load(f)

    if not isinstance(raw_layers, list):
        return []

    items = [dict(item) for item in raw_layers if isinstance(item, dict)]

    if arah == "bawah_ke_atas":
        items.reverse()

    validated_items: list[dict] = []
    for idx, item in enumerate(items, start=1):
        item["no"] = idx
        try:
            validated = LayerItem.model_validate(item)
            validated_items.append(validated.model_dump())
        except ValidationError:
            continue

    return validated_items