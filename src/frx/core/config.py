from __future__ import annotations

import hashlib
import shutil
from pathlib import Path

from .models import ConfigRecord

RPH_INI_DEFAULTS = {
    "DisableRenderVersionText": "True",
    "ConsoleKey": "F4",
    "ShowConsoleCommandInfoOnPluginLoad": "False",
    "PluginTimeoutThreshold": "60000",
}

STARTUP_PLUGIN_LINE = 'LoadPlugin "LSPD First Response.dll" false'
COMMANDLINE_FLAGS = ("-disableCustomLoadingScreen", "-nobattleye")


def sha256_bytes(data: bytes) -> str:
    return hashlib.sha256(data).hexdigest()


def sha256_file(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()


def find_existing(root: Path, relative: str) -> Path:
    """Return the existing file/folder matching ``relative`` case-insensitively."""
    current = root
    parts = [part for part in Path(relative).parts if part not in ("", ".")]
    for index, part in enumerate(parts):
        candidate = current / part
        if candidate.exists():
            current = candidate
            continue
        try:
            match = next(
                (entry for entry in current.iterdir() if entry.name.casefold() == part.casefold()),
                None,
            )
        except OSError:
            match = None
        if match is not None:
            current = match
            continue
        current = candidate
    return current


def _merge_ini(text: str, defaults: dict[str, str], overwrite: bool) -> str:
    lines = text.splitlines()
    section = "Miscellaneous"
    section_start = None
    section_end = len(lines)
    for index, line in enumerate(lines):
        stripped = line.strip()
        if stripped.lower() == f"[{section.lower()}]":
            section_start = index
        elif section_start is not None and stripped.startswith("[") and stripped.endswith("]"):
            section_end = index
            break

    if section_start is None:
        if lines and lines[-1].strip():
            lines.append("")
        lines.append(f"[{section}]")
        for key, value in defaults.items():
            lines.append(f"{key}={value}")
        return "\n".join(lines) + "\n"

    existing: dict[str, int] = {}
    for index in range(section_start + 1, section_end):
        stripped = lines[index].strip()
        if "=" in stripped and not stripped.startswith(("#", ";")):
            key = stripped.split("=", 1)[0].strip().lower()
            existing[key] = index

    insert_at = section_end
    for key, value in defaults.items():
        if key.lower() in existing:
            if overwrite:
                original = lines[existing[key.lower()]]
                # Preserve inline comments if any.
                comment = ""
                if "#" in original:
                    comment = "  #" + original.split("#", 1)[1]
                lines[existing[key.lower()]] = f"{key}={value}{comment}"
        else:
            lines.insert(insert_at, f"{key}={value}")
            insert_at += 1
    return "\n".join(lines) + "\n"


def _ensure_line(text: str, line: str) -> str:
    wanted = line.strip().casefold()
    for existing in text.splitlines():
        if existing.strip().casefold() == wanted:
            return text if text.endswith("\n") else text + "\n"
    if text and not text.endswith("\n"):
        text += "\n"
    return text + line + "\n"


def _ensure_startup_plugin(text: str, line: str) -> str:
    """Replace an existing LSPDFR LoadPlugin line, or append the new one."""
    output: list[str] = []
    found = False
    for existing in text.splitlines():
        stripped = existing.strip()
        if stripped.startswith("LoadPlugin") and "LSPD First Response.dll" in existing:
            if found:
                continue
            output.append(line)
            found = True
        else:
            output.append(existing)
    if not found:
        output.append(line)
    return "\n".join(output).rstrip("\n") + "\n"


def _backup(path: Path, backup_root: Path, relative: str) -> Path | None:
    if not path.is_file():
        return None
    target = backup_root / relative
    target.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(path, target)
    return target


def write_configs(
    game_dir: Path,
    backup_dir: Path,
    overwrite_rph_ini: bool = True,
) -> list[ConfigRecord]:
    """Write the three RPH/LSPDFR config files, recording what changed."""
    game_dir = Path(game_dir).expanduser()
    backup_dir = Path(backup_dir)
    records: list[ConfigRecord] = []

    jobs = [
        ("RagePluginHook.ini", "configs/RagePluginHook.ini"),
        ("startup.rphs", "configs/startup.rphs"),
        ("commandline.txt", "configs/commandline.txt"),
    ]

    for name, backup_rel in jobs:
        target = find_existing(game_dir, name)
        existed = target.is_file()
        before_bytes = target.read_bytes() if existed else b""
        before_hash = sha256_bytes(before_bytes) if existed else None
        backup = _backup(target, backup_dir, backup_rel) if existed else None

        if name == "RagePluginHook.ini":
            text = before_bytes.decode("utf-8", "replace") if existed else ""
            text = _merge_ini(text, RPH_INI_DEFAULTS, overwrite=overwrite_rph_ini)
        elif name == "startup.rphs":
            text = before_bytes.decode("utf-8", "replace") if existed else ""
            text = _ensure_startup_plugin(text, STARTUP_PLUGIN_LINE)
        else:
            text = before_bytes.decode("utf-8", "replace") if existed else ""
            for flag in COMMANDLINE_FLAGS:
                text = _ensure_line(text, flag)

        after_bytes = text.encode("utf-8")
        after_hash = sha256_bytes(after_bytes)

        if existed and before_hash == after_hash:
            action = "unchanged"
        elif existed:
            action = "modified"
        else:
            action = "created"

        if action != "unchanged":
            target.parent.mkdir(parents=True, exist_ok=True)
            target.write_bytes(after_bytes)

        records.append(
            ConfigRecord(
                path=str(target.relative_to(game_dir)),
                action=action,
                before_sha256=before_hash,
                after_sha256=after_hash,
                backup=str(backup.relative_to(backup_dir)) if backup else None,
            )
        )

    return records


def commandline_flags(game_dir: Path) -> set[str]:
    path = find_existing(game_dir, "commandline.txt")
    if not path.is_file():
        return set()
    return {line.strip() for line in path.read_text(errors="replace").splitlines() if line.strip()}
