"""Temporary store for browser extension imports."""
from __future__ import annotations

import json
from datetime import datetime, timezone
from typing import Any

from .config import DATA_DIR

LAST_IMPORT_PATH = DATA_DIR / "last_import.json"


def save_last_import(data: dict[str, Any]) -> None:
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    payload = {
        **data,
        "imported_at": datetime.now(timezone.utc).isoformat(),
    }
    LAST_IMPORT_PATH.write_text(json.dumps(payload, indent=2), encoding="utf-8")


def get_last_import() -> dict[str, Any] | None:
    if not LAST_IMPORT_PATH.exists():
        return None
    try:
        return json.loads(LAST_IMPORT_PATH.read_text(encoding="utf-8"))
    except json.JSONDecodeError:
        return None


def clear_last_import() -> None:
    if LAST_IMPORT_PATH.exists():
        LAST_IMPORT_PATH.unlink()