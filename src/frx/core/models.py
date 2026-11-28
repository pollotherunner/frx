from __future__ import annotations

from dataclasses import asdict, dataclass, field
from pathlib import Path
from typing import Any


@dataclass
class GameInfo:
    path: Path
    exe: Path | None = None
    edition: str = "unknown"  # legacy | enhanced | unknown
    platform: str = "unknown"  # epic | steam | rockstar | unknown
    version: tuple[int, int, int, int] | None = None
    build: int | None = None
    compatible: bool = False
    writable: bool = False
    warnings: list[str] = field(default_factory=list)
    error: str | None = None

    @property
    def version_text(self) -> str:
        if not self.version:
            return "desconhecida"
        return ".".join(str(part) for part in self.version)

    @property
    def build_text(self) -> str:
        return str(self.build) if self.build is not None else "desconhecido"


@dataclass
class PrefixInfo:
    input_path: Path
    path: Path | None = None
    arch: str = "unknown"  # win64 | win32 | unknown
    proton_version: str | None = None
    dotnet: str | None = None
    vcrun2010: bool = False
    vcrun2010_detail: str = ""
    windows_version: str | None = None
    rockstar_launcher: bool = False
    has_system_reg: bool = False
    warnings: list[str] = field(default_factory=list)
    error: str | None = None


@dataclass
class PackageInfo:
    path: Path
    version: str | None = None
    build: str | None = None
    file_count: int = 0
    uncompressed_size: int = 0
    root_prefix: str = ""
    required_ok: bool = False
    missing: list[str] = field(default_factory=list)
    warnings: list[str] = field(default_factory=list)
    error: str | None = None


@dataclass
class CheckResult:
    key: str
    title: str
    detail: str
    status: str  # ok | warn | error | info


@dataclass
class FileRecord:
    path: str
    size: int
    sha256: str
    action: str  # created | overwritten
    backup: str | None = None


@dataclass
class ConfigRecord:
    path: str
    action: str  # created | modified
    before_sha256: str | None
    after_sha256: str
    backup: str | None = None


@dataclass
class Manifest:
    app_version: str
    package_version: str | None
    package_build: str | None
    package_sha256: str
    game_dir: str
    prefix_dir: str
    zip_path: str
    wine_bin: str | None
    installed_at: str
    backup_dir: str = ""
    files: list[FileRecord] = field(default_factory=list)
    configs: list[ConfigRecord] = field(default_factory=list)
    shortcut: str | None = None

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> "Manifest":
        files = [FileRecord(**item) for item in data.get("files", [])]
        configs = [ConfigRecord(**item) for item in data.get("configs", [])]
        return cls(
            app_version=data["app_version"],
            package_version=data.get("package_version"),
            package_build=data.get("package_build"),
            package_sha256=data.get("package_sha256", ""),
            game_dir=data["game_dir"],
            prefix_dir=data["prefix_dir"],
            zip_path=data.get("zip_path", ""),
            wine_bin=data.get("wine_bin"),
            installed_at=data.get("installed_at", ""),
            backup_dir=data.get("backup_dir", ""),
            files=files,
            configs=configs,
            shortcut=data.get("shortcut"),
        )


@dataclass
class InstallReport:
    manifest: Manifest
    backup_dir: Path
    installed: int
    overwritten: int
    kept: int
    message: str = ""


@dataclass
class UninstallEntry:
    path: str
    reason: str
    kind: str  # remove | keep | restore | missing
    backup: str | None = None


@dataclass
class UninstallPlan:
    game_dir: Path
    entries: list[UninstallEntry] = field(default_factory=list)
    configs: list[UninstallEntry] = field(default_factory=list)
    shortcut: str | None = None
    manifest_paths: list[Path] = field(default_factory=list)
    keep_user_data: bool = True
    remove_rph: bool = False
    restore_configs: bool = True

    @property
    def remove_count(self) -> int:
        return sum(1 for e in self.entries if e.kind == "remove")

    @property
    def keep_count(self) -> int:
        return sum(1 for e in self.entries if e.kind == "keep")

    @property
    def restore_count(self) -> int:
        return sum(1 for e in self.entries if e.kind == "restore")


@dataclass
class UninstallReport:
    removed: int
    restored: int
    kept: int
    trash_dir: Path
    message: str = ""
