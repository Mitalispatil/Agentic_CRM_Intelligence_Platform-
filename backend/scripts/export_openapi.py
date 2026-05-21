import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.main import app

out = Path(__file__).resolve().parents[2] / "docs" / "openapi.json"
out.parent.mkdir(parents=True, exist_ok=True)
schema = app.openapi()
out.write_text(json.dumps(schema, indent=2), encoding="utf-8")
print(f"Exported OpenAPI to {out}")
