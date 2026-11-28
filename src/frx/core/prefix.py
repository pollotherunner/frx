from __future__ import annotations

import hashlib
import re
from pathlib import Path

from .models import PrefixInfo


def _read_text(path: Path) -> str:
    try:
        return path.read_text(errors="replace")
    except OSError:
        return ""


def _section_value(text: str, section: str, key: str) -> str | None:
    """Very small Wine .reg reader.

    Wine writes section paths with either single or double backslashes depending
    on the file/version, so the separator is normalised to one-or-two slashes.
    """
    components = [part for part in section.split("\\") if part]
    pattern_body = r"\\{1,2}".join(re.escape(part) for part in components)
    pattern = re.compile(
        r"(?ms)^\[" + pattern_body + r"\][^\n]*\n(.*?)(?=^\[|\Z)"
    )
    match = pattern.search(text)
    if not match:
        return None
    for line in match.group(1).splitlines():
        if line.lower().startswith(f'"{key.lower()}"='):
            value = line.split("=", 1)[1].strip()
            return value.strip('"')
    return None


def _proton_version(prefix: Path) -> str | None:
    candidates = [prefix / "version", prefix.parent / "version", prefix.parent.parent / "version"]
    for candidate in candidates:
        if candidate.is_file():
            value = _read_text(candidate).strip()
            if value:
                return value
    return None


def _dotnet_version(prefix: Path, system_reg: str) -> str | None:
    # File check is the most reliable across Wine/Proton versions.
    candidates = [
        prefix / "drive_c/windows/Microsoft.NET/Framework64/v4.0.30319/clr.dll",
        prefix / "drive_c/windows/Microsoft.NET/Framework/v4.0.30319/clr.dll",
    ]
    has_files = any(candidate.is_file() for candidate in candidates)
    release = None
    for section in (
        r"Software\Microsoft\NET Framework Setup\NDP\v4\Full",
        r"Software\Wow6432Node\Microsoft\NET Framework Setup\NDP\v4\Full",
    ):
        value = _section_value(system_reg, section, "Release")
        if value:
            try:
                release = int(value, 0)
            except ValueError:
                pass
            if release is not None:
                break
    if release is not None:
        if release >= 528040:
            return "4.8"
        if release >= 461808:
            return "4.7.2"
        return "4.x"
    if has_files:
        return "4.x"
    return None


def _vcrun2010(prefix: Path) -> tuple[bool, str]:
    sys32 = prefix / "drive_c/windows/system32/msvcr100.dll"
    syswow = prefix / "drive_c/windows/syswow64/msvcr100.dll"
    if sys32.is_file() and syswow.is_file():
        return True, "x86 + x64 found"
    if sys32.is_file():
        return False, "only the x64 runtime was found"
    if syswow.is_file():
        return False, "only the x86 runtime was found"
    return False, "msvcr100.dll not found"


def _windows_version(system_reg: str) -> str | None:
    # Wine writes the global Windows version under
    # Software\Wow6432Node\Microsoft\Windows NT\CurrentVersion.
    for section in (
        r"Software\Wow6432Node\Microsoft\Windows NT\CurrentVersion",
        r"Software\Microsoft\Windows NT\CurrentVersion",
    ):
        product = _section_value(system_reg, section, "ProductName")
        if product:
            return product
    return None


def _rockstar_launcher(prefix: Path) -> bool:
    relative = [
        "drive_c/Program Files/Rockstar Games/Launcher/Launcher.exe",
        "drive_c/Program Files (x86)/Rockstar Games/Launcher/Launcher.exe",
    ]
    return any((prefix / item).is_file() for item in relative)


def resolve_prefix(input_path: Path) -> PrefixInfo:
    input_path = Path(input_path).expanduser()
    info = PrefixInfo(input_path=input_path)

    if not input_path.exists() or not input_path.is_dir():
        info.error = "The prefix folder does not exist."
        return info

    candidate = input_path
    if not (candidate / "system.reg").is_file():
        pfx = candidate / "pfx"
        if (pfx / "system.reg").is_file():
            candidate = pfx
        else:
            info.error = (
                "This does not look like a Wine/Proton prefix. Select the folder "
                "containing 'system.reg' and 'drive_c' (or the folder containing 'pfx')."
            )
            return info

    info.path = candidate
    info.has_system_reg = (candidate / "system.reg").is_file()
    info.proton_version = _proton_version(candidate)

    if (candidate / "drive_c/windows/syswow64").is_dir():
        info.arch = "win64"
    elif (candidate / "drive_c/windows/system32").is_dir():
        info.arch = "win32"
    if info.arch == "win32":
        info.warnings.append("The prefix looks 32-bit; GTA V is 64-bit.")

    system_reg = _read_text(candidate / "system.reg")
    info.dotnet = _dotnet_version(candidate, system_reg)
    info.vcrun2010, info.vcrun2010_detail = _vcrun2010(candidate)
    info.windows_version = _windows_version(system_reg)
    info.rockstar_launcher = _rockstar_launcher(candidate)

    if not info.rockstar_launcher:
        info.warnings.append(
            "Could not find the Rockstar Games Launcher in the prefix. Launch "
            "GTA V once through your runner to finish creating the prefix."
        )
    if info.windows_version and "Windows 7" in info.windows_version:
        info.warnings.append(
            "The prefix is set to Windows 7; GTA V requires Windows 10."
        )

    return info


def file_sha256(path: Path) -> str:
    digest = hashlib.sha256()
    with path.open("rb") as handle:
        for chunk in iter(lambda: handle.read(1024 * 1024), b""):
            digest.update(chunk)
    return digest.hexdigest()
