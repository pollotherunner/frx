from __future__ import annotations

import subprocess
from pathlib import Path

from ..constants import ICON_PATH
from .errors import OperationError
from .manifest import save_manifest
from .models import Manifest
from .wine import find_wine_bin, is_proton_prefix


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


def create_shortcut(
    manifest: Manifest,
    wine_value: str | None = None,
    home: Path | None = None,
) -> Path:
    """Create an attach shortcut in the user's home directory.

    For Proton/Epic prefixes the shortcut must not be used to start GTA V:
    RPH would launch the Rockstar Launcher without the Epic auth arguments.
    The shortcut is meant to be run after the game is already in story mode.
    """
    prefix = Path(manifest.prefix_dir)
    if wine_value and wine_value.strip():
        wine_bin, wine_detail = find_wine_bin(wine_value)
        if wine_bin is None:
            raise OperationError(wine_detail or "Invalid Wine/Proton binary.")
        manifest.wine_bin = str(wine_bin)
    elif is_proton_prefix(prefix) and not manifest.wine_bin:
        raise OperationError(
            "This is a Proton prefix. Select the same Wine/Proton binary your "
            "runner uses (on Heroic, usually "
            "~/.config/heroic/tools/proton/GE-Proton-latest/files/bin/wine)."
        )

    home = Path(home).expanduser() if home is not None else Path.home()
    home.mkdir(parents=True, exist_ok=True)
    icons = _icons_dir()
    icons.mkdir(parents=True, exist_ok=True)
    icon_target = icons / "frx.png"
    if ICON_PATH.is_file():
        icon_target.write_bytes(ICON_PATH.read_bytes())

    game_dir = Path(manifest.game_dir)
    rph = game_dir / "RAGEPluginHook.exe"
    env_parts = []
    if (prefix / "drive_c/users/steamuser").is_dir():
        env_parts.extend(["USER=steamuser", "LOGNAME=steamuser"])
    env_parts.append(f"WINEPREFIX={_quote(str(prefix))}")
    if manifest.wine_bin:
        command = f"env {' '.join(env_parts)} {_quote(manifest.wine_bin)} {_quote(str(rph))}"
    else:
        command = f"env {' '.join(env_parts)} wine {_quote(str(rph))}"

    content = "\n".join(
        [
            "[Desktop Entry]",
            "Type=Application",
            "Name=LSPDFR (attach)",
            "Comment=Run only after GTA V is in story mode. It attaches RAGE Plugin Hook to the running game; it does not start GTA V on Epic/Heroic.",
            f"Exec={command}",
            f"Path={game_dir}",
            "Icon=frx",
            "Terminal=false",
            "Categories=Game;",
            "StartupNotify=false",
            "",
        ]
    )
    shortcut = home / "LSPDFR (attach).desktop"
    shortcut.write_text(content, encoding="utf-8")
    shortcut.chmod(0o755)
    try:
        subprocess.run(
            ["gio", "set", "-t", "string", str(shortcut), "metadata::trusted", "true"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
    except OSError:
        pass

    # Remove the old menu entry created by previous versions.
    old = _applications_dir() / "frx-lspdfr.desktop"
    try:
        old.unlink()
    except OSError:
        pass

    manifest.shortcut = str(shortcut)
    save_manifest(manifest)
    return shortcut
