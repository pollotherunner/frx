from __future__ import annotations

from frx.core.processes import executable_name


def test_executable_name_windows_path() -> None:
    assert executable_name(r"S:\Games Binaries\GTAV\GTA5.exe") == "gta5.exe"
    assert executable_name(r"S:\Games Binaries\GTAV\GTA5_BE.exe") == "gta5_be.exe"


def test_executable_name_unix_path_and_quotes() -> None:
    assert executable_name('"/mnt/ssd/GTAV/RAGEPluginHook.exe"') == "ragepluginhook.exe"


def test_executable_name_plain() -> None:
    assert executable_name("PlayGTAV.exe") == "playgtav.exe"
