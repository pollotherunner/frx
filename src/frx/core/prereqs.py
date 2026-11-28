from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

from .errors import OperationError
from .models import PrefixInfo
from .prefix import resolve_prefix
from .wine import (
    find_cabextract,
    find_wine_bin,
    find_winetricks,
    run_winetricks,
    validate_prereq_environment,
)

LogCallback = Callable[[str], None]
ProgressCallback = Callable[[int, int, str], None]


@dataclass
class PrereqPlan:
    verbs: list[str] = field(default_factory=list)
    needs_dotnet: bool = False
    needs_vcrun: bool = False
    needs_win10: bool = False

    @property
    def empty(self) -> bool:
        return not self.verbs


def build_plan(prefix: PrefixInfo) -> PrereqPlan:
    plan = PrereqPlan()
    if prefix.error or prefix.path is None:
        return plan
    if not prefix.dotnet:
        plan.needs_dotnet = True
    if not prefix.vcrun2010:
        plan.needs_vcrun = True
    # dotnet472 normally leaves the prefix on Windows 7, so always finish on 10.
    plan.needs_win10 = True
    if plan.needs_dotnet:
        plan.verbs.append("dotnet472")
    if plan.needs_vcrun:
        plan.verbs.append("vcrun2010")
    plan.verbs.append("win10")
    return plan


def prerequisites_status(prefix: PrefixInfo) -> str:
    if prefix.error:
        return prefix.error
    missing = []
    if not prefix.dotnet:
        missing.append(".NET 4.7.2+")
    if not prefix.vcrun2010:
        missing.append("VC++ 2010")
    if not missing:
        return "Main prerequisites are present."
    return "Missing: " + ", ".join(missing) + "."


def install_prerequisites(
    prefix: PrefixInfo,
    wine_value: str | None,
    log: LogCallback | None = None,
    progress: ProgressCallback | None = None,
) -> PrefixInfo:
    if prefix.error or prefix.path is None:
        raise OperationError(prefix.error or "Invalid prefix.")
    wine_bin, wine_detail = find_wine_bin(wine_value)
    if wine_bin is None:
        raise OperationError(wine_detail or "Wine not found.")
    winetricks = find_winetricks()
    validate_prereq_environment(prefix.path, wine_bin, winetricks)
    if find_cabextract() is None:
        raise OperationError(
            "cabextract not found. winetricks needs it to install .NET."
        )
    plan = build_plan(prefix)
    if not plan.verbs:
        return resolve_prefix(prefix.input_path)
    if log:
        log(f"Wine: {wine_bin} ({wine_detail or 'unknown version'})")
        log(f"winetricks: {winetricks}")
        log("Verbs: " + ", ".join(plan.verbs))

    # Primary .NET verb; fall back to 4.8 if 4.7.2 fails.
    if plan.needs_dotnet:
        try:
            run_winetricks(prefix.path, wine_bin, winetricks, ["dotnet472"], log, progress)
        except OperationError:
            if log:
                log("dotnet472 failed; trying dotnet48 ...")
            run_winetricks(prefix.path, wine_bin, winetricks, ["dotnet48"], log, progress)
        if plan.needs_vcrun:
            run_winetricks(prefix.path, wine_bin, winetricks, ["vcrun2010"], log, progress)
        run_winetricks(prefix.path, wine_bin, winetricks, ["win10"], log, progress)
        return resolve_prefix(prefix.input_path)

    rest = [verb for verb in plan.verbs if verb != "dotnet472"]
    run_winetricks(prefix.path, wine_bin, winetricks, rest, log, progress)
    return resolve_prefix(prefix.input_path)
