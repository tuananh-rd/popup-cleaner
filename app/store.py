"""Lưu cấu hình, danh sách tin cậy và nhật ký hành động (JSON trong thư mục người dùng)."""
from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass, field, asdict
from pathlib import Path


def data_dir() -> Path:
    d = Path(os.environ.get("POPUP_CLEANER_HOME") or Path.home() / ".popup-cleaner")
    d.mkdir(parents=True, exist_ok=True)
    return d


@dataclass
class Config:
    adb_path: str = ""
    ai_key: str = ""
    ai_model: str = "claude-sonnet-5-5"
    backup_apk: bool = True
    whitelist: list[str] = field(default_factory=list)

    @classmethod
    def load(cls) -> "Config":
        p = data_dir() / "config.json"
        if p.exists():
            try:
                raw = json.loads(p.read_text(encoding="utf-8"))
                return cls(**{k: v for k, v in raw.items() if k in cls.__dataclass_fields__})
            except (OSError, ValueError, TypeError):
                pass
        return cls()

    def save(self) -> None:
        (data_dir() / "config.json").write_text(
            json.dumps(asdict(self), ensure_ascii=False, indent=2), encoding="utf-8")


class ActionLog:
    """Nhật ký: mỗi dòng {ts, action, package, ok, message}."""

    def __init__(self) -> None:
        self.path = data_dir() / "log.json"

    def entries(self) -> list[dict]:
        if not self.path.exists():
            return []
        try:
            return json.loads(self.path.read_text(encoding="utf-8"))
        except (OSError, ValueError):
            return []

    def add(self, action: str, package: str, ok: bool, message: str = "") -> dict:
        items = self.entries()
        entry = {"ts": time.strftime("%Y-%m-%d %H:%M:%S"), "action": action,
                 "package": package, "ok": ok, "message": message}
        items.append(entry)
        self.path.write_text(json.dumps(items[-500:], ensure_ascii=False, indent=2), encoding="utf-8")
        return entry
