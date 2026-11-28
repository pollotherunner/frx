from __future__ import annotations

import re
from pathlib import Path

import pefile

from ..constants import EXPECTED_GAME_BUILD
from .models import GameInfo


def read_pe_version(path: Path) -> tuple[int, int, int, int] | None:
    try:
        pe = pefile.PE(str(path))
    except Exception:
        return None
    try:
        fixed = getattr(pe, "VS_FIXEDFILEINFO", None)
        if fixed:
            info = fixed[0]
            ms, ls = info.FileVersionMS, info.FileVersionLS
            return (ms >> 16, ms & 0xFFFF, ls >> 16, ls & 0xFFFF)
        # Fallback to the string table.
        for fileinfo in getattr(pe, "FileInfo", []) or []:
            for entry in fileinfo:
                if entry.Key != b"StringFileInfo":
                    continue
                for table in entry.StringTable:
                    raw = table.entries.get(b"FileVersion")
                    if not raw:
                        continue
                    match = re.search(rb"(\d+)\.(\d+)\.(\d+)\.(\d+)", raw)
                    if match:
                        return tuple(int(part) for part in match.groups())  # type: ignore[return-value]
    finally:
        pe.close()
    return None


def _version_from_versioninfo_txt(path: Path) -> tuple[int, int, int, int] | None:
    text = path.read_text(errors="replace")
    for line in text.splitlines():
        if line.lower().startswith("gta5.exe"):
            match = re.search(r"(\d+)\.(\d+)\.(\d+)\.(\d+)", line)
            if match:
                return tuple(int(part) for part in match.groups())  # type: ignore[return-value]
    return None


def inspect_game(game_dir: Path) -> GameInfo:
    game_dir = Path(game_dir).expanduser()
    info = GameInfo(path=game_dir)

    if not game_dir.exists() or not game_dir.is_dir():
        info.error = "The GTA V folder does not exist."
        return info

    legacy_exe = game_dir / "GTA5.exe"
    enhanced_exe = game_dir / "GTA5_Enhanced.exe"

    if legacy_exe.is_file():
        info.edition = "legacy"
        info.exe = legacy_exe
    elif enhanced_exe.is_file():
        info.edition = "enhanced"
        info.exe = enhanced_exe
        info.warnings.append(
            "This is the GTA V Enhanced folder. LSPDFR 0.4.9 (Build 9695) is for "
            "GTA V Legacy."
        )
    else:
        info.error = "Could not find GTA5.exe or GTA5_Enhanced.exe in this folder."
        return info

    if (game_dir / "EOSSDK-Win64-Shipping.dll").is_file() or (
        game_dir / "Rockstar-Games-Epic.exe"
    ).is_file():
        info.platform = "epic"
    elif (game_dir / "steam_api64.dll").is_file() or (game_dir / "steam_appid.txt").is_file():
        info.platform = "steam"
    elif (game_dir / "PlayGTAV.exe").is_file():
        info.platform = "rockstar"

    info.writable = _is_writable_dir(game_dir)
    if not info.writable:
        info.warnings.append("The game folder is not writable.")

    version = read_pe_version(info.exe) if info.exe else None
    if version is None:
        versioninfo = game_dir / "versioninfo.txt"
        if versioninfo.is_file():
            version = _version_from_versioninfo_txt(versioninfo)
    info.version = version
    if version:
        info.build = version[2]
        info.compatible = info.edition == "legacy" and version[2] == EXPECTED_GAME_BUILD
        if info.edition == "legacy" and version[2] != EXPECTED_GAME_BUILD:
            info.warnings.append(
                f"GTA V is build {version[2]}, but this LSPDFR (Build 9695) targets "
                f"build {EXPECTED_GAME_BUILD}. Crashes may occur."
            )
    else:
        info.warnings.append("Could not read the GTA5.exe version.")

    return info


def _is_writable_dir(path: Path) -> bool:
    import os

    return os.access(path, os.W_OK)
