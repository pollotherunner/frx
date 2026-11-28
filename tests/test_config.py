from __future__ import annotations

from pathlib import Path

from frx.core.config import commandline_flags, write_configs


def test_write_configs_creates_and_merges(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    backup = tmp_path / "backup"
    backup.mkdir()

    records = write_configs(game, backup)
    assert len(records) == 3
    ini = (game / "RagePluginHook.ini").read_text()
    assert "[Miscellaneous]" in ini
    assert "PluginTimeoutThreshold=60000" in ini
    assert "LoadPlugin \"LSPD First Response.dll\" false" in (game / "startup.rphs").read_text()
    assert "-nobattleye" in commandline_flags(game)
    assert "-disableCustomLoadingScreen" in commandline_flags(game)

    # Re-run must be idempotent and must not duplicate flags/lines.
    write_configs(game, backup, overwrite_rph_ini=False)
    startup = (game / "startup.rphs").read_text()
    assert startup.count("LSPD First Response.dll") == 1
    commandline = (game / "commandline.txt").read_text()
    assert commandline.count("-nobattleye") == 1
    assert commandline.count("-disableCustomLoadingScreen") == 1


def test_write_configs_migrates_old_startup_line(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    backup = tmp_path / "backup"
    backup.mkdir()
    (game / "startup.rphs").write_text('LoadPlugin "LSPD First Response.dll"\n')

    write_configs(game, backup)

    startup = (game / "startup.rphs").read_text()
    assert startup.count("LSPD First Response.dll") == 1
    assert 'LoadPlugin "LSPD First Response.dll" false' in startup


def test_write_configs_preserves_existing_commandline(tmp_path: Path) -> None:
    game = tmp_path / "game"
    game.mkdir()
    (game / "commandline.txt").write_text("-windowed\n")
    backup = tmp_path / "backup"
    backup.mkdir()
    write_configs(game, backup)
    text = (game / "commandline.txt").read_text()
    assert "-windowed" in text
    assert "-nobattleye" in text
