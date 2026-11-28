from __future__ import annotations

import hashlib
import os
from pathlib import Path

from ..constants import APP_NAME


def xdg_data_home() -> Path:
    value = os.environ.get("XDG_DATA_HOME")
    if value:
        return Path(value).expanduser()
    return Path.home() / ".local" / "share"


def app_data_dir() -> Path:
    return xdg_data_home() / APP_NAME.lower()


def manifests_dir() -> Path:
    return app_data_dir() / "manifests"


def backups_dir() -> Path:
    return app_data_dir() / "backups"


def trash_dir() -> Path:
    return app_data_dir() / "trash"


def logs_dir() -> Path:
    return app_data_dir() / "logs"


def temp_dir() -> Path:
    return app_data_dir() / "tmp"


def ensure_app_dirs() -> None:
    for path in (manifests_dir(), backups_dir(), trash_dir(), logs_dir(), temp_dir()):
        path.mkdir(parents=True, exist_ok=True)


def game_key(game_dir: Path) -> str:
    """Stable, short key for a game path (used for manifests/backups)."""
    normalized = str(Path(game_dir).expanduser().resolve())
    return hashlib.sha256(normalized.encode("utf-8")).hexdigest()[:16]
