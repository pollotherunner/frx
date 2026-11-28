from __future__ import annotations

from pathlib import Path

from ..constants import ICON_PATH
from .manifest import save_manifest
from .models import Manifest


def _applications_dir() -> Path:
    import os

    base = os.environ.get("XDG_DATA_HOME")
    root = Path(base).expanduser() if base else Path.home() / ".local" / "share"
    return root / "applications"


def _icons_dir() -> Path:
    import os

    base = os.environ.get("XDG_DATA_HOME")
    root = Path(base).expanduser() if base else Path.home() / ".local" / "share"
    return root / "icons" / "hicolor" / "512x512" / "apps"


def _quote(value: str) -> str:
    return '"' + value.replace("\\", "\\\\").replace('"', '\\"') + '"'


def create_shortcut(manifest: Manifest) -> Path:
    applications = _applications_dir()
    applications.mkdir(parents=True, exist_ok=True)
    icons = _icons_dir()
    icons.mkdir(parents=True, exist_ok=True)
    icon_target = icons / "frx.png"
    if ICON_PATH.is_file():
        icon_target.write_bytes(ICON_PATH.read_bytes())

    game_dir = Path(manifest.game_dir)
    rph = game_dir / "RAGEPluginHook.exe"
    prefix = Path(manifest.prefix_dir)
    if manifest.wine_bin:
        command = (
            f"env WINEPREFIX={_quote(str(prefix))} WINE={_quote(manifest.wine_bin)} "
            f"{_quote(str(rph))}"
        )
    else:
        command = f"env WINEPREFIX={_quote(str(prefix))} wine {_quote(str(rph))}"

    content = "\n".join(
        [
            "[Desktop Entry]",
            "Type=Application",
            "Name=GTA V + LSPDFR",
            "Comment=Starts RAGE Plugin Hook in the selected prefix. Launch GTA V first and enter story mode.",
            f"Exec={command}",
            f"Path={game_dir}",
            "Icon=frx",
            "Terminal=false",
            "Categories=Game;",
            "StartupNotify=false",
            "",
        ]
    )
    shortcut = applications / "frx-lspdfr.desktop"
    shortcut.write_text(content, encoding="utf-8")
    shortcut.chmod(0o755)
    manifest.shortcut = str(shortcut)
    save_manifest(manifest)
    return shortcut
