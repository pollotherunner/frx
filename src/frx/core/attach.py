from __future__ import annotations

import os
import subprocess
from pathlib import Path

from .errors import OperationError
from .processes import game_processes
from .wine import find_wine_bin, is_proton_prefix


def check_attach_ready(game_dir: Path, prefix: Path, wine_value: str | None) -> tuple[Path, Path]:
    game_dir = Path(game_dir).expanduser().resolve()
    prefix = Path(prefix).expanduser().resolve()
    rph = game_dir / "RAGEPluginHook.exe"
    if not rph.is_file():
        raise OperationError("RAGEPluginHook.exe was not found in the game folder.")

    processes = game_processes(game_dir, prefix)
    names = {process.name.lower() for process in processes if process.name}
    if "gta5_be.exe" in names:
        raise OperationError(
            "BattlEye is running (GTA5_BE.exe). Close GTA V, open the Rockstar "
            "Games Launcher, disable BattlEye in Settings > General, then launch "
            "GTA V through Heroic again."
        )
    if "gta5.exe" not in names:
        raise OperationError(
            "GTA V is not running. Launch it through Heroic, enter story mode, "
            "then click Attach RPH."
        )
    if "ragepluginhook.exe" in names:
        raise OperationError("RAGE Plugin Hook is already running. Close it before attaching again.")

    wine_bin, wine_detail = find_wine_bin(wine_value)
    if wine_bin is None:
        raise OperationError(wine_detail or "Wine/Proton binary not found.")
    if is_proton_prefix(prefix) and not (wine_value and wine_value.strip()):
        raise OperationError(
            "This is a Proton prefix. Select the same Wine/Proton binary your "
            "runner uses before attaching."
        )
    return wine_bin, rph


def attach_rph(game_dir: Path, prefix: Path, wine_value: str | None) -> int:
    """Start RAGEPluginHook.exe against an already-running GTA V."""
    wine_bin, rph = check_attach_ready(game_dir, prefix, wine_value)
    game_dir = Path(game_dir).expanduser().resolve()
    prefix = Path(prefix).expanduser().resolve()

    env = os.environ.copy()
    env["WINEPREFIX"] = str(prefix)
    env.setdefault("WINEDEBUG", "-all")
    if (prefix / "drive_c/users/steamuser").is_dir():
        env["USER"] = "steamuser"
        env["LOGNAME"] = "steamuser"

    process = subprocess.Popen(
        [str(wine_bin), str(rph)],
        cwd=str(game_dir),
        env=env,
        start_new_session=True,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.DEVNULL,
    )
    return process.pid
