"""
Simple configuration manager for S7R-d[PPS].
Persists JSON config in APP_DIR/config.json and provides convenient get/set.
"""

import json
from pathlib import Path
from typing import Any, Dict

APP_DIR = Path.home() / ".s7rd_control_center"
CONFIG_FILE = APP_DIR / "config.json"
APP_DIR.mkdir(parents=True, exist_ok=True)

DEFAULTS: Dict[str, Any] = {
    "show_splash": True,
    "last_device": None,
    "premium_base_url": "http://127.0.0.1:5000",
}


class ConfigManager:
    def __init__(self, path: Path = CONFIG_FILE):
        self.path = path
        self._data: Dict[str, Any] = {}
        self._load()

    def _load(self):
        if self.path.exists():
            try:
                with open(self.path, "r", encoding="utf-8") as f:
                    self._data = json.load(f)
            except Exception:
                self._data = {}
        for k, v in DEFAULTS.items():
            self._data.setdefault(k, v)

    def save(self):
        try:
            with open(self.path, "w", encoding="utf-8") as f:
                json.dump(self._data, f, indent=2)
        except Exception:
            pass

    def get(self, key: str, default: Any = None) -> Any:
        return self._data.get(key, DEFAULTS.get(key, default))

    def set(self, key: str, value: Any):
        self._data[key] = value
        self.save()

    def as_dict(self) -> Dict[str, Any]:
        return dict(self._data)
