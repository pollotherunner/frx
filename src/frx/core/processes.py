from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path


@dataclass
class RunningProcess:
    pid: int
    cmdline: str
    wineprefix: str | None = None
    name: str = ""


def _read_environ(pid: int) -> dict[str, str]:
    try:
        raw = Path(f"/proc/{pid}/environ").read_bytes()
    except OSError:
        return {}
    result: dict[str, str] = {}
    for item in raw.split(b"\0"):
        if b"=" not in item:
            continue
        key, value = item.split(b"=", 1)
        try:
            result[key.decode("utf-8", "replace")] = value.decode("utf-8", "replace")
        except Exception:
            pass
    return result


def _read_cmdline_parts(pid: int) -> list[str]:
    try:
        raw = Path(f"/proc/{pid}/cmdline").read_bytes()
    except OSError:
        return []
    return [part.decode("utf-8", "replace") for part in raw.split(b"\0") if part]


def _read_cmdline(pid: int) -> str:
    return " ".join(_read_cmdline_parts(pid))


def _normalize(path: str) -> str:
    try:
        return str(Path(path).expanduser().resolve())
    except OSError:
        return path


def executable_name(part: str) -> str:
    """Basename for both Unix and Windows-style argv entries."""
    part = part.strip().strip('"')
    return part.replace("\\", "/").rsplit("/", 1)[-1].lower()


def processes_for_prefix(prefix: Path) -> list[RunningProcess]:
    """Processes whose WINEPREFIX matches the selected prefix (read-only)."""
    target = _normalize(str(prefix))
    target_variants = {target, target.rstrip("/")}
    found: list[RunningProcess] = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        env = _read_environ(pid)
        wineprefix = env.get("WINEPREFIX")
        if not wineprefix:
            continue
        normalized = _normalize(wineprefix)
        if normalized in target_variants or normalized.rstrip("/") in target_variants:
            found.append(RunningProcess(pid=pid, cmdline=_read_cmdline(pid), wineprefix=wineprefix))
    return found


def game_processes(game_dir: Path, prefix: Path | None = None) -> list[RunningProcess]:
    """Processes whose executable basename is a GTA V/RPH game binary.

    Matching the basename avoids false positives from tools whose command line
    merely contains the game folder path. If ``prefix`` is given, only processes
    running with that WINEPREFIX are considered.
    """
    needles = {"gta5.exe", "gta5_be.exe", "ragepluginhook.exe", "playgtav.exe", "gtav_enhanced.exe"}
    current = os.getpid()
    target_prefix = _normalize(str(prefix)) if prefix is not None else None
    found: list[RunningProcess] = []
    for entry in Path("/proc").iterdir():
        if not entry.name.isdigit():
            continue
        pid = int(entry.name)
        if pid == current:
            continue
        if target_prefix is not None:
            env = _read_environ(pid)
            wineprefix = env.get("WINEPREFIX")
            if not wineprefix or _normalize(wineprefix) != target_prefix:
                continue
        parts = _read_cmdline_parts(pid)
        for part in parts:
            name = executable_name(part)
            if name in needles:
                found.append(RunningProcess(pid=pid, cmdline=" ".join(parts), name=name))
                break
    return found
