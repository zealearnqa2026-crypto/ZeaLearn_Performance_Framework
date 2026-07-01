import json
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]

def load_config():
    return json.loads((ROOT / "config" / "config.json").read_text(encoding="utf-8"))
