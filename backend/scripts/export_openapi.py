"""Writes backend/openapi.json. Run from backend/: uv run python -m scripts.export_openapi"""

import json

from app.config import BACKEND_DIR
from app.main import app

if __name__ == "__main__":
    target = BACKEND_DIR / "openapi.json"
    target.write_text(json.dumps(app.openapi(), indent=2) + "\n")
    print(f"Wrote {target}")
