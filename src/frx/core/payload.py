from __future__ import annotations

import os
import re
import shutil
import time
import zipfile
from pathlib import Path
from typing import Callable

from ..constants import (
    ASSETS_DIR,
    PACKAGE_REQUIRED_FILES,
    RPH_FILES,
    SCANNERFIX_FILES,
    USER_CONFIG_PATHS,
    USER_DATA_PREFIXES,
)
from . import manifest as manifest_store
from .config import sha256_file, write_configs
from .errors import ValidationError
from .models import (
    FileRecord,
    InstallReport,
    Manifest,
    PackageInfo,
    UninstallEntry,
    UninstallPlan,
    UninstallReport,
)
from .paths import backups_dir, ensure_app_dirs, game_key, trash_dir


ProgressCallback = Callable[[int, int, str], None]
LogCallback = Callable[[str], None]


def _safe_relative(name: str) -> str | None:
    name = name.replace("\\", "/")
    while name.startswith("./"):
        name = name[2:]
    if not name or name.endswith("/"):
        return None
    parts = [part for part in name.split("/") if part not in ("", ".")]
    if not parts or any(part == ".." for part in parts):
        return None
    if name.startswith("/") or re.match(r"^[A-Za-z]:", name):
        return None
    return "/".join(parts)


def _zip_root_prefix(names: list[str]) -> str:
    files = [name for name in names if not name.endswith("/")]
    if not files:
        return ""
    first_parts = {name.split("/", 1)[0] for name in files if "/" in name}
    root_files = [name for name in files if "/" not in name]
    if len(first_parts) == 1 and not root_files:
        top = next(iter(first_parts))
        # Do not treat "lspdfr" as a wrapper folder when the package also has
        # root files such as RAGEPluginHook.exe. This branch only runs when
        # there are no root files at all.
        required = {path.casefold() for path in PACKAGE_REQUIRED_FILES}
        stripped = {
            name.split("/", 1)[1].casefold()
            for name in files
            if name.startswith(top + "/")
        }
        if required & stripped:
            return top + "/"
    return ""


def inspect_package(zip_path: Path) -> PackageInfo:
    zip_path = Path(zip_path).expanduser()
    info = PackageInfo(path=zip_path)
    if not zip_path.is_file():
        info.error = "The .zip file does not exist."
        return info
    if zip_path.suffix.lower() != ".zip":
        info.error = "Select the Manual_Install zip, not setup.exe."
        return info
    try:
        with zipfile.ZipFile(zip_path) as archive:
            infos = archive.infolist()
            names = [item.filename for item in infos if not item.is_dir()]
            if not names:
                info.error = "The zip is empty."
                return info
            unsafe = []
            symlinks = []
            for item in infos:
                rel = _safe_relative(item.filename)
                if rel is None and not item.is_dir():
                    unsafe.append(item.filename)
                mode = (item.external_attr >> 16) & 0o170000
                if mode == 0o120000:
                    symlinks.append(item.filename)
            if unsafe:
                info.error = "The zip contains invalid paths: " + ", ".join(unsafe[:3])
                return info
            if symlinks:
                info.error = "The zip contains symlinks, which is unexpected."
                return info

            root = _zip_root_prefix(names)
            info.root_prefix = root
            rel_names = [
                name[len(root) :] if root and name.startswith(root) else name
                for name in names
            ]
            lowered = {name.casefold() for name in rel_names}
            info.missing = [
                required
                for required in PACKAGE_REQUIRED_FILES
                if required.casefold() not in lowered
            ]
            info.required_ok = not info.missing
            info.file_count = len(rel_names)
            info.uncompressed_size = sum(item.file_size for item in infos if not item.is_dir())

            match = re.search(r"lspdfr_(\d{3})_(\d+)", zip_path.name, re.IGNORECASE)
            if match:
                digits = match.group(1)
                info.version = f"{int(digits[0])}.{int(digits[1])}.{int(digits[2])}"
                info.build = match.group(2)
            else:
                info.warnings.append(
                    "The zip name does not look like the official Manual_Install "
                    "(lspdfr_XXX_XXXX_Manual_Install.zip)."
                )
            if info.missing:
                info.warnings.append(
                    "Missing required files: " + ", ".join(info.missing)
                )
    except zipfile.BadZipFile:
        info.error = "The file is not a valid zip."
    except OSError as exc:
        info.error = f"Could not open the zip: {exc}"
    return info


def _resolve_target(root: Path, relative: str) -> Path:
    current = root
    parts = relative.split("/")
    for part in parts:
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
        current = match if match is not None else candidate
    return current


def _is_user_data(relative: str) -> bool:
    # The real game folder is "Plugins", while the zips use "plugins"; compare
    # case-insensitively so user plugins in Plugins/LSPDFR are never removed.
    normalized = relative.replace("\\", "/").casefold()
    if normalized in {path.casefold() for path in USER_CONFIG_PATHS}:
        return True
    return any(normalized.startswith(prefix.casefold()) for prefix in USER_DATA_PREFIXES)


def _is_rph_file(relative: str) -> bool:
    normalized = relative.replace("\\", "/").casefold()
    if normalized in {name.casefold() for name in RPH_FILES}:
        return True
    return normalized.startswith("licenses/")


def _backup_target(target: Path, backup_root: Path, relative: str) -> str:
    destination = backup_root / "files" / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    shutil.copy2(target, destination)
    return str(destination.relative_to(backup_root))


def _install_bundled_scannerfix(
    game_dir: Path,
    backup_dir: Path,
    installed: list[FileRecord],
    progress: ProgressCallback | None = None,
    progress_start: int = 0,
    progress_total: int = 0,
) -> None:
    """Install FRX ScannerFix into Plugins/LSPDFR.

    ScannerFix is an LSPDFR plugin (not an RPH plugin): LSPDFR loads it from
    Plugins/LSPDFR in its own AppDomain when the player goes on duty, which is
    what lets Harmony patch the scanner playback method. The install is part
    of the normal LSPDFR install, so users do not need a second package.
    """
    assets = ASSETS_DIR / "scannerfix"
    for index, (source_name, relative) in enumerate(SCANNERFIX_FILES, start=1):
        source = assets / source_name
        if not source.is_file():
            raise ValidationError(
                f"Bundled scanner fix file is missing from the app: {source_name}"
            )
        target = _resolve_target(game_dir, relative)
        if progress:
            progress(progress_start + index, progress_total, str(target.relative_to(game_dir)))
        action = "overwritten" if target.exists() else "created"
        backup = _backup_target(target, backup_dir, relative) if action == "overwritten" else None
        target.parent.mkdir(parents=True, exist_ok=True)
        shutil.copy2(source, target)
        installed.append(
            FileRecord(
                path=str(target.relative_to(game_dir)),
                size=target.stat().st_size,
                sha256=sha256_file(target),
                action=action,
                backup=backup,
            )
        )


def install_package(
    game_dir: Path,
    package: PackageInfo,
    prefix_dir: Path,
    wine_bin: str | None,
    preserve_configs: bool = True,
    overwrite_rph_ini: bool = True,
    progress: ProgressCallback | None = None,
    log: LogCallback | None = None,
) -> InstallReport:
    game_dir = Path(game_dir).expanduser().resolve()
    package_info = inspect_package(package.path)
    if package_info.error or not package_info.required_ok:
        raise ValidationError(package_info.error or "Invalid LSPDFR package.")
    if not game_dir.is_dir():
        raise ValidationError("The GTA V folder does not exist.")
    if not os.access(game_dir, os.W_OK):
        raise ValidationError("No write permission on the GTA V folder.")

    ensure_app_dirs()
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    backup_dir = backups_dir() / game_key(game_dir) / timestamp
    backup_dir.mkdir(parents=True, exist_ok=True)

    installed: list[FileRecord] = []
    kept = 0
    try:
        with zipfile.ZipFile(package_info.path) as archive:
            members = [item for item in archive.infolist() if not item.is_dir()]
            total = len(members) + len(SCANNERFIX_FILES)
            for index, item in enumerate(members, start=1):
                rel = _safe_relative(item.filename)
                if rel is None:
                    continue
                if package_info.root_prefix and rel.startswith(package_info.root_prefix):
                    rel = rel[len(package_info.root_prefix) :]
                if not rel:
                    continue
                if progress:
                    progress(index, total, rel)
                target = _resolve_target(game_dir, rel)
                if preserve_configs and _is_user_data(rel) and target.exists():
                    kept += 1
                    continue
                action = "overwritten" if target.exists() else "created"
                backup = _backup_target(target, backup_dir, rel) if action == "overwritten" else None
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(item, "r") as source, target.open("wb") as output:
                    shutil.copyfileobj(source, output)
                record = FileRecord(
                    path=str(target.relative_to(game_dir)),
                    size=item.file_size,
                    sha256=sha256_file(target),
                    action=action,
                    backup=backup,
                )
                installed.append(record)

        _install_bundled_scannerfix(
            game_dir,
            backup_dir,
            installed,
            progress,
            len(members),
            total,
        )

        configs = write_configs(
            game_dir,
            backup_dir,
            overwrite_rph_ini=overwrite_rph_ini,
        )
        manifest = Manifest(
            app_version=_app_version(),
            package_version=package_info.version,
            package_build=package_info.build,
            package_sha256=sha256_file(package_info.path),
            game_dir=str(game_dir),
            prefix_dir=str(Path(prefix_dir).expanduser().resolve()),
            zip_path=str(package_info.path),
            wine_bin=wine_bin or None,
            installed_at=time.strftime("%Y-%m-%dT%H:%M:%S"),
            backup_dir=str(backup_dir),
            files=installed,
            configs=configs,
        )
        manifest_store.save_manifest(manifest)
        overwritten = sum(1 for record in installed if record.action == "overwritten")
        if log:
            log("Installed bundled ScannerFix into Plugins/LSPDFR.")
            log(
                f"Installed {len(installed)} files "
                f"({overwritten} overwritten, {kept} kept)."
            )
        return InstallReport(
            manifest=manifest,
            backup_dir=backup_dir,
            installed=len(installed),
            overwritten=overwritten,
            kept=kept,
        )
    except Exception:
        _rollback_install(installed, game_dir, backup_dir)
        raise


def _rollback_install(records: list[FileRecord], game_dir: Path, backup_dir: Path) -> None:
    for record in reversed(records):
        target = game_dir / record.path
        try:
            if record.action == "overwritten" and record.backup:
                backup = backup_dir / record.backup
                if backup.is_file():
                    shutil.copy2(backup, target)
            elif record.action == "created" and target.exists():
                target.unlink()
        except OSError:
            pass


def _app_version() -> str:
    from ..constants import APP_VERSION

    return APP_VERSION


def plan_uninstall(
    manifest: Manifest,
    keep_user_data: bool = True,
    remove_rph: bool = False,
    restore_configs: bool = True,
) -> UninstallPlan:
    game_dir = Path(manifest.game_dir)
    plan = UninstallPlan(
        game_dir=game_dir,
        keep_user_data=keep_user_data,
        remove_rph=remove_rph,
        restore_configs=restore_configs,
    )
    backup_root = Path(manifest.backup_dir) if manifest.backup_dir else None

    for record in manifest.files:
        target = game_dir / record.path
        if keep_user_data and _is_user_data(record.path):
            plan.entries.append(UninstallEntry(record.path, "user config/plugin", "keep"))
            continue
        if not remove_rph and _is_rph_file(record.path):
            plan.entries.append(UninstallEntry(record.path, "RAGE Plugin Hook/support", "keep"))
            continue
        if not target.exists():
            plan.entries.append(UninstallEntry(record.path, "already missing", "missing"))
            continue
        try:
            current_hash = sha256_file(target)
        except OSError:
            plan.entries.append(UninstallEntry(record.path, "could not read", "keep"))
            continue
        if current_hash != record.sha256:
            plan.entries.append(UninstallEntry(record.path, "modified by user", "keep"))
            continue
        if record.action == "overwritten" and record.backup and backup_root:
            backup = backup_root / record.backup
            if backup.is_file():
                plan.entries.append(
                    UninstallEntry(record.path, "restore previous version", "restore", record.backup)
                )
                continue
        plan.entries.append(UninstallEntry(record.path, "LSPDFR file", "remove"))

    for record in manifest.configs:
        target = game_dir / record.path
        if not restore_configs:
            plan.configs.append(UninstallEntry(record.path, "configuration kept", "keep"))
            continue
        if not target.is_file():
            plan.configs.append(UninstallEntry(record.path, "already missing", "missing"))
            continue
        try:
            current_hash = sha256_file(target)
        except OSError:
            plan.configs.append(UninstallEntry(record.path, "could not read", "keep"))
            continue
        if current_hash != record.after_sha256:
            plan.configs.append(UninstallEntry(record.path, "modified by user", "keep"))
            continue
        if record.action == "unchanged":
            plan.configs.append(UninstallEntry(record.path, "no changes", "keep"))
            continue
        if record.action == "created":
            plan.configs.append(UninstallEntry(record.path, "created by installer", "remove"))
            continue
        if record.backup and backup_root:
            backup = backup_root / record.backup
            if backup.is_file():
                plan.configs.append(
                    UninstallEntry(record.path, "restore original configuration", "restore", record.backup)
                )
                continue
        plan.configs.append(UninstallEntry(record.path, "no backup to restore", "keep"))

    if manifest.shortcut:
        plan.shortcut = manifest.shortcut
    plan.manifest_paths = [
        manifest_store.manifest_path(game_dir),
        manifest_store.game_manifest_path(game_dir),
    ]
    return plan


def apply_uninstall(
    manifest: Manifest,
    plan: UninstallPlan,
    progress: ProgressCallback | None = None,
    log: LogCallback | None = None,
) -> UninstallReport:
    game_dir = Path(plan.game_dir)
    timestamp = time.strftime("%Y%m%d-%H%M%S")
    trash = trash_dir() / game_key(game_dir) / timestamp
    trash.mkdir(parents=True, exist_ok=True)
    backup_root = Path(manifest.backup_dir) if manifest.backup_dir else None
    removed = restored = kept = 0

    all_entries = [(entry, "files") for entry in plan.entries] + [
        (entry, "configs") for entry in plan.configs
    ]
    total = len(all_entries)
    for index, (entry, group) in enumerate(all_entries, start=1):
        target = game_dir / entry.path
        if progress:
            progress(index, total, entry.path)
        try:
            if entry.kind == "remove":
                if target.exists() or target.is_symlink():
                    destination = trash / group / entry.path
                    destination.parent.mkdir(parents=True, exist_ok=True)
                    shutil.move(str(target), str(destination))
                    removed += 1
            elif entry.kind == "restore":
                if backup_root and entry.backup:
                    source = backup_root / entry.backup
                    if source.is_file():
                        target.parent.mkdir(parents=True, exist_ok=True)
                        if target.exists():
                            target.unlink()
                        shutil.copy2(source, target)
                        restored += 1
                        continue
                kept += 1
            else:
                kept += 1
        except OSError as exc:
            if log:
                log(f"Failed to process {entry.path}: {exc}")
            kept += 1

    if plan.shortcut:
        try:
            Path(plan.shortcut).unlink()
        except OSError:
            pass

    _remove_empty_dirs(game_dir)
    manifest_store.delete_manifest_files(manifest)
    if log:
        log(f"Removed {removed}, restored {restored}, kept {kept}.")
    return UninstallReport(
        removed=removed,
        restored=restored,
        kept=kept,
        trash_dir=trash,
    )


def _remove_empty_dirs(game_dir: Path) -> None:
    for root, dirs, files in os.walk(game_dir, topdown=False):
        path = Path(root)
        if path == game_dir:
            continue
        if not dirs and not files:
            try:
                path.rmdir()
            except OSError:
                pass
