from __future__ import annotations

import json
from pathlib import Path

from .models import Manifest
from .paths import game_key, manifests_dir


def manifest_path(game_dir: Path) -> Path:
    return manifests_dir() / f"{game_key(game_dir)}.json"


def game_manifest_path(game_dir: Path) -> Path:
    return Path(game_dir).expanduser() / "lspdfr" / ".frx-manifest.json"


def save_manifest(manifest: Manifest) -> list[Path]:
    manifests_dir().mkdir(parents=True, exist_ok=True)
    data = json.dumps(manifest.to_dict(), indent=2, ensure_ascii=False)
    written: list[Path] = []
    primary = manifest_path(Path(manifest.game_dir))
    primary.write_text(data, encoding="utf-8")
    written.append(primary)
    try:
        copy = game_manifest_path(Path(manifest.game_dir))
        copy.parent.mkdir(parents=True, exist_ok=True)
        copy.write_text(data, encoding="utf-8")
        written.append(copy)
    except OSError:
        pass
    return written


def load_manifest(game_dir: Path) -> Manifest | None:
    primary = manifest_path(game_dir)
    candidates = [primary, game_manifest_path(game_dir)]
    for candidate in candidates:
        if candidate.is_file():
            try:
                data = json.loads(candidate.read_text(encoding="utf-8"))
                return Manifest.from_dict(data)
            except (OSError, ValueError, KeyError):
                continue
    return None


def load_installed_manifest(game_dir: Path) -> Manifest | None:
    """Return the manifest only when the core installed files are present."""
    manifest = load_manifest(game_dir)
    if manifest is None:
        return None
    root = Path(game_dir).expanduser()
    if not (root / "RAGEPluginHook.exe").is_file():
        return None
    if not (root / "Plugins" / "LSPD First Response.dll").is_file():
        return None
    return manifest


def list_manifests() -> list[Manifest]:
    found: list[Manifest] = []
    if not manifests_dir().is_dir():
        return found
    for path in sorted(manifests_dir().glob("*.json")):
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
            manifest = Manifest.from_dict(data)
        except (OSError, ValueError, KeyError):
            continue
        if Path(manifest.game_dir).is_dir():
            found.append(manifest)
    found.sort(key=lambda item: item.installed_at, reverse=True)
    return found


def delete_manifest_files(manifest: Manifest) -> None:
    for path in (manifest_path(Path(manifest.game_dir)), game_manifest_path(Path(manifest.game_dir))):
        try:
            path.unlink()
        except OSError:
            pass
