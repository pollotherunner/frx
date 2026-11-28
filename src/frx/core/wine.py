from __future__ import annotations

import os
import shutil
import subprocess
from pathlib import Path
from typing import Callable

from .errors import OperationError, ValidationError

LogCallback = Callable[[str], None]
ProgressCallback = Callable[[int, int, str], None]


def _candidate_wine(value: str) -> Path | None:
    path = Path(value).expanduser()
    if path.is_file():
        return path
    if path.is_dir():
        for relative in (
            "files/bin/wine",
            "bin/wine",
            "dist/bin/wine",
        ):
            candidate = path / relative
            if candidate.is_file():
                return candidate
        # If the user selected the "files" folder itself.
        if path.name == "files":
            candidate = path / "bin/wine"
            if candidate.is_file():
                return candidate
    return None


def find_wine_bin(value: str | None) -> tuple[Path | None, str | None]:
    """Resolve the Wine binary the user pointed to (or the system wine)."""
    if value and value.strip():
        candidate = _candidate_wine(value.strip())
        if candidate is None:
            return None, "Could not find a 'wine' binary at that path."
    else:
        found = shutil.which("wine")
        if not found:
            return None, "Could not find 'wine' in PATH. Point to the Wine/Proton used by your runner."
        candidate = Path(found)

    try:
        result = subprocess.run(
            [str(candidate), "--version"],
            capture_output=True,
            text=True,
            timeout=15,
            env={**os.environ, "WINEDEBUG": "-all"},
        )
    except (OSError, subprocess.TimeoutExpired) as exc:
        return None, f"Could not run Wine: {exc}"
    if result.returncode != 0:
        detail = (result.stderr or result.stdout).strip()
        return None, f"The Wine binary failed: {detail or 'unknown error'}"
    return candidate, (result.stdout or result.stderr).strip() or None


def find_winetricks() -> Path | None:
    candidates = [
        Path(__file__).resolve().parents[3] / "vendor" / "winetricks",
        Path(__file__).resolve().parents[2] / "vendor" / "winetricks",
        Path.home() / ".config" / "heroic" / "tools" / "winetricks",
    ]
    found = shutil.which("winetricks")
    if found:
        candidates.insert(0, Path(found))
    for candidate in candidates:
        if candidate.is_file():
            return candidate
    return None


def find_cabextract() -> Path | None:
    found = shutil.which("cabextract")
    return Path(found) if found else None


def winetricks_env(prefix: Path, wine_bin: Path) -> dict[str, str]:
    env = os.environ.copy()
    env["WINEPREFIX"] = str(Path(prefix).expanduser().resolve())
    env["WINE"] = str(wine_bin)
    env.pop("WINEARCH", None)
    env.setdefault("WINEDEBUG", "-all")
    return env


def is_proton_prefix(prefix: Path) -> bool:
    prefix = Path(prefix)
    if (prefix / "pfx").exists():
        return True
    if (prefix / ".update-timestamp").exists():
        return True
    version = prefix / "version"
    if version.is_file():
        value = version.read_text(errors="replace").lower()
        if "proton" in value or "ge-" in value:
            return True
    return False


def system_wine_hint(prefix: Path) -> str | None:
    if is_proton_prefix(prefix):
        return (
            "This prefix looks like a Proton prefix. Point to the same Wine/Proton "
            "your runner uses (on Heroic, usually "
            "~/.config/heroic/tools/proton/GE-Proton-latest/files/bin/wine)."
        )
    return None


def run_winetricks(
    prefix: Path,
    wine_bin: Path,
    winetricks: Path,
    verbs: list[str],
    log: LogCallback | None = None,
    progress: ProgressCallback | None = None,
) -> None:
    if not verbs:
        return
    if not winetricks.is_file():
        raise OperationError("winetricks not found.")
    env = winetricks_env(prefix, wine_bin)
    command = [str(winetricks), "-q", *verbs]
    if log:
        log("Running: " + " ".join(command))
        log(f"WINEPREFIX={env['WINEPREFIX']}")
    total = len(verbs)
    for index, verb in enumerate(verbs, start=1):
        if progress:
            progress(index, total, verb)
        if log:
            log(f"[winetricks] {verb} ...")
        process = subprocess.Popen(
            [str(winetricks), "-q", verb],
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            text=True,
            bufsize=1,
            env=env,
            cwd=str(Path(prefix).parent),
        )
        tail: list[str] = []
        assert process.stdout is not None
        for line in process.stdout:
            line = line.rstrip("\n")
            if not line:
                continue
            tail.append(line)
            if len(tail) > 40:
                tail.pop(0)
            if log:
                log(line)
        code = process.wait()
        if code != 0:
            detail = "\n".join(tail[-12:])
            raise OperationError(
                f"winetricks failed to install '{verb}' (code {code}).\n{detail}"
            )
        if log:
            log(f"[winetricks] {verb} done.")


def validate_prereq_environment(prefix: Path, wine_bin: Path, winetricks: Path | None) -> None:
    if not prefix.is_dir():
        raise ValidationError("The prefix does not exist.")
    if winetricks is None:
        raise ValidationError(
            "winetricks not found. Install winetricks or use the one bundled with Heroic."
        )
    if not wine_bin.is_file():
        raise ValidationError("The Wine/Proton binary does not exist.")
