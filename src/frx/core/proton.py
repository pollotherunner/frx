from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path


@dataclass
class ProtonInfo:
    is_ge: bool
    version: str | None = None
    root: Path | None = None
    error: str | None = None


def _read_version(root: Path) -> str | None:
    for name in ("version", "proton.version"):
        path = root / name
        try:
            if path.is_file():
                text = path.read_text(errors="replace").strip()
                if text:
                    for token in text.split():
                        if "ge-proton" in token.casefold():
                            return token
                    # A Proton tree often names the build in its folder, while
                    # the version file may start with a build timestamp.
                    if "proton" in root.name.casefold():
                        return root.name
                    return text.splitlines()[0].strip()
        except OSError:
            continue
    # GE-Proton trees normally have a version file. Fall back to a directory
    # name such as GE-Proton11-14 when the file is missing.
    name = root.name
    if "ge-proton" in name.casefold():
        return name
    return None


def inspect_proton(wine_value: str | None) -> ProtonInfo:
    """Identify the selected wine binary as a GE-Proton tree and read its build."""
    if not wine_value or not wine_value.strip():
        return ProtonInfo(False, error="No Wine/Proton binary selected.")

    path = Path(wine_value).expanduser()
    candidates = [path]
    try:
        resolved = path.resolve()
    except OSError:
        resolved = path
    if resolved != path:
        candidates.append(resolved)

    for candidate in candidates:
        start = candidate if candidate.is_dir() else candidate.parent
        for root in (start, *start.parents):
            version = _read_version(root)
            if not version:
                continue
            if version.casefold().startswith("ge-proton"):
                return ProtonInfo(True, version, root)
            if (root / "files" / "bin" / "wine").is_file() or (root / "proton").is_file():
                return ProtonInfo(
                    False,
                    version,
                    root,
                    f"{version} is not a GE-Proton build.",
                )

    return ProtonInfo(
        False,
        error="The selected binary is not inside a GE-Proton installation.",
    )
