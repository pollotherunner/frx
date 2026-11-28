from __future__ import annotations

from pathlib import Path

import pytest

from frx.core.attach import check_attach_ready
from frx.core.errors import OperationError


def test_attach_requires_game(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    (game / "RAGEPluginHook.exe").write_bytes(b"rph")
    with pytest.raises(OperationError, match="not running"):
        check_attach_ready(game, tmp_path / "prefix", None)


def test_attach_requires_rph(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    with pytest.raises(OperationError, match="RAGEPluginHook"):
        check_attach_ready(game, tmp_path / "prefix", None)
