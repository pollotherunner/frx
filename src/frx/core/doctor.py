from __future__ import annotations

from pathlib import Path

from ..constants import (
    EXPECTED_GAME_BUILD,
    EXPECTED_PACKAGE_BUILD,
    EXPECTED_PACKAGE_VERSION,
    EXPECTED_PROTON_VERSION,
)
from .config import commandline_flags
from .game import inspect_game
from .manifest import load_manifest
from .models import CheckResult, GameInfo, PackageInfo, PrefixInfo
from .payload import inspect_package
from .prefix import resolve_prefix
from .processes import game_processes, processes_for_prefix
from .proton import inspect_proton
from .wine import (
    find_cabextract,
    find_wine_bin,
    find_winetricks,
    is_proton_prefix,
    system_wine_hint,
)


def _ok(key: str, title: str, detail: str) -> CheckResult:
    return CheckResult(key, title, detail, "ok")


def _warn(key: str, title: str, detail: str) -> CheckResult:
    return CheckResult(key, title, detail, "warn")


def _err(key: str, title: str, detail: str) -> CheckResult:
    return CheckResult(key, title, detail, "error")


def _info(key: str, title: str, detail: str) -> CheckResult:
    return CheckResult(key, title, detail, "info")


def inspect_inputs(
    game_dir: Path,
    prefix_dir: Path,
    zip_path: Path,
    wine_value: str | None,
) -> tuple[GameInfo, PrefixInfo, PackageInfo, list[CheckResult]]:
    game = inspect_game(game_dir)
    prefix = resolve_prefix(prefix_dir)
    package = inspect_package(zip_path)
    checks = build_checks(game, prefix, package, wine_value)
    return game, prefix, package, checks


def build_checks(
    game: GameInfo,
    prefix: PrefixInfo,
    package: PackageInfo,
    wine_value: str | None,
) -> list[CheckResult]:
    checks: list[CheckResult] = []

    if game.error:
        checks.append(_err("game", "GTA V", game.error))
    elif game.edition == "enhanced":
        checks.append(
            _err(
                "game",
                "GTA V Enhanced",
                "This package is for GTA V Legacy. Enhanced uses a different LSPDFR build.",
            )
        )
    else:
        if game.compatible:
            checks.append(
                _ok(
                    "game",
                    "GTA V Legacy",
                    f"Build {game.build} — compatible with LSPDFR {EXPECTED_PACKAGE_VERSION} "
                    f"({EXPECTED_PACKAGE_BUILD}).",
                )
            )
        else:
            checks.append(
                _warn(
                    "game",
                    "GTA V Legacy",
                    f"Build {game.build_text} — this package targets build {EXPECTED_GAME_BUILD}.",
                )
            )
        checks.append(
            _ok("game_write", "Game folder", "Write permission OK.")
            if game.writable
            else _err("game_write", "Game folder", "No write permission.")
        )
        if game.platform == "epic":
            checks.append(
                _warn(
                    "platform",
                    "Platform: Epic/Heroic",
                    "Launch GTA V through Heroic and enter story mode first. The "
                    "LSPDFR shortcut only attaches to a running game; starting RPH "
                    "directly makes the Rockstar Launcher miss the Epic entitlement.",
                )
            )
        elif game.platform == "steam":
            checks.append(
                _ok(
                    "platform",
                    "Platform: Steam",
                    "Steam provides the entitlement. The launch option can start RPH directly.",
                )
            )
        elif game.platform == "rockstar":
            checks.append(
                _info("platform", "Platform: Rockstar", "Launch the game through the Rockstar Launcher.")
            )

    if prefix.error:
        checks.append(_err("prefix", "Prefix", prefix.error))
    else:
        detail = f"{prefix.arch}"
        if prefix.proton_version:
            detail += f" — Proton/Wine {prefix.proton_version}"
        checks.append(_ok("prefix", "Prefix", detail))
        checks.append(
            _ok("rockstar", "Rockstar Launcher", "Found in the prefix.")
            if prefix.rockstar_launcher
            else _warn(
                "rockstar",
                "Rockstar Launcher",
                "Not found. Launch GTA V once through your runner.",
            )
        )
        checks.append(
            _ok("dotnet", ".NET Framework", f"Detected: {prefix.dotnet}.")
            if prefix.dotnet
            else _warn("dotnet", ".NET Framework", "Not detected — install dotnet472.")
        )
        checks.append(
            _ok("vcrun", "VC++ 2010", prefix.vcrun2010_detail)
            if prefix.vcrun2010
            else _warn("vcrun", "VC++ 2010", prefix.vcrun2010_detail)
        )
        if prefix.windows_version:
            win_ok = "Windows 10" in prefix.windows_version or "Windows 11" in prefix.windows_version
            checks.append(
                _ok("winver", "Windows version", prefix.windows_version)
                if win_ok
                else _warn("winver", "Windows version", prefix.windows_version)
            )
        else:
            checks.append(_info("winver", "Windows version", "Not detected."))
        for warning in prefix.warnings:
            checks.append(_warn("prefix_warn", "Prefix", warning))

    if package.error:
        checks.append(_err("zip", "LSPDFR package", package.error))
    elif not package.required_ok:
        checks.append(
            _err(
                "zip",
                "LSPDFR package",
                "Missing required files: " + ", ".join(package.missing),
            )
        )
    else:
        version = package.version or "?"
        build = package.build or "?"
        checks.append(
            _ok(
                "zip",
                "LSPDFR package",
                f"Version {version} (build {build}) — {package.file_count} files.",
            )
        )
        for warning in package.warnings:
            checks.append(_warn("zip_warn", "LSPDFR package", warning))

    wine_bin, wine_detail = find_wine_bin(wine_value)
    if wine_bin is None:
        checks.append(_warn("wine", "Wine/Proton", wine_detail or "Not found."))
    else:
        checks.append(_ok("wine", "Wine/Proton", f"{wine_bin} — {wine_detail or 'OK'}"))
        if prefix.path and is_proton_prefix(prefix.path):
            hint = system_wine_hint(prefix.path)
            if hint:
                checks.append(_info("wine_hint", "Wine hint", hint))

    if prefix.path and is_proton_prefix(prefix.path) and not (wine_value and wine_value.strip()):
        checks.append(
            _warn(
                "wine_required",
                "Wine/Proton required",
                "This is a Proton prefix. Select the same Wine/Proton binary your "
                "runner uses; system wine may not attach to the running game.",
            )
        )

    proton = inspect_proton(wine_value)
    if not proton.is_ge:
        detail = proton.error or (
            f"{proton.version} is not a GE-Proton build."
            if proton.version
            else "Not a GE-Proton build."
        )
        checks.append(
            _err(
                "proton",
                "Proton GE",
                detail
                + f" Select a GE-Proton wine binary; FRX was tested with "
                f"{EXPECTED_PROTON_VERSION}.",
            )
        )
    elif not proton.version or not proton.version.casefold().startswith(
        EXPECTED_PROTON_VERSION.casefold()
    ):
        checks.append(
            _warn(
                "proton",
                "Proton GE",
                f"{proton.version or 'Unknown GE-Proton version'} detected — FRX "
                f"was tested with {EXPECTED_PROTON_VERSION}.",
            )
        )
    else:
        checks.append(
            _ok("proton", "Proton GE", f"{proton.version} — tested version.")
        )

    winetricks = find_winetricks()
    checks.append(
        _ok("winetricks", "winetricks", str(winetricks))
        if winetricks
        else _warn("winetricks", "winetricks", "Not found. Required to install .NET.")
    )
    checks.append(
        _ok("cabextract", "cabextract", "Available.")
        if find_cabextract()
        else _warn("cabextract", "cabextract", "Not found. Required by .NET.")
    )

    running = (
        game_processes(game.path, prefix.path if prefix.path else None)
        if not game.error
        else []
    )
    checks.append(
        _warn("running", "Game running", "Close GTA V/RPH before installing.")
        if running
        else _ok("running", "Game running", "Nothing running.")
    )
    if prefix.path:
        prefix_procs = processes_for_prefix(prefix.path)
        if prefix_procs:
            checks.append(
                _warn(
                    "prefix_procs",
                    "Processes in prefix",
                    "Wine processes are open in this prefix; close them before running winetricks.",
                )
            )

    flags = commandline_flags(game.path) if not game.error else set()
    if "-nobattleye" in flags:
        if game.platform in ("epic", "rockstar"):
            checks.append(
                _warn(
                    "battleye",
                    "BattlEye",
                    "-nobattleye is in commandline.txt, but the Rockstar Games "
                    "Launcher can still start GTA5_BE.exe. Disable BattlEye in "
                    "Rockstar Games Launcher > Settings > General; otherwise RPH "
                    "reports 'Please disable BattlEye'.",
                )
            )
        else:
            checks.append(_ok("battleye", "BattlEye", "-nobattleye is present in commandline.txt."))
    else:
        checks.append(
            _info("battleye", "BattlEye", "The installer will add -nobattleye to commandline.txt.")
        )

    manifest = load_manifest(game.path) if not game.error else None
    if manifest:
        checks.append(
            _info(
                "manifest",
                "Registered installation",
                f"LSPDFR {manifest.package_version or '?'} installed on {manifest.installed_at}.",
            )
        )
    return checks


def overall_status(checks: list[CheckResult]) -> str:
    if any(check.status == "error" for check in checks):
        return "error"
    if any(check.status == "warn" for check in checks):
        return "warn"
    return "ok"
