from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

load_dotenv()


@dataclass(frozen=True)
class Config:
    bot_token: str
    db_path: Path
    admin_ids: frozenset[int]
    report_hide_threshold: int = 3


def _parse_admin_ids(raw: str) -> frozenset[int]:
    ids: set[int] = set()
    for part in raw.split(","):
        cleaned = part.strip()
        if cleaned.isdigit():
            ids.add(int(cleaned))
    return frozenset(ids)


def load_config() -> Config:
    token = os.getenv("BOT_TOKEN", "").strip()
    if not token:
        raise RuntimeError(
            "BOT_TOKEN табылмады! .env файлына @BotFather берген токенді жазыңыз."
        )

    db_path = Path(os.getenv("DB_PATH", "data/sezym.db"))
    admin_ids = _parse_admin_ids(os.getenv("ADMIN_IDS", ""))
    threshold_raw = os.getenv("REPORT_HIDE_THRESHOLD", "3").strip()
    threshold = int(threshold_raw) if threshold_raw.isdigit() else 3

    return Config(
        bot_token=token,
        db_path=db_path,
        admin_ids=admin_ids,
        report_hide_threshold=max(1, threshold),
    )
