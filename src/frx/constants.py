from __future__ import annotations

from pathlib import Path

APP_NAME = "FRX"
APP_DISPLAY_NAME = "FRX — LSPDFR Linux Installer"
APP_VERSION = "0.1.3"
APP_REPO = "https://github.com/pollotherunner/frx"

GTA5_STEAM_APPID = "271590"
GTA5_LEGACY_FOLDER = "Grand Theft Auto V"
GTA5_ENHANCED_FOLDER = "Grand Theft Auto V Enhanced"

# LSPDFR 0.4.9 Build 9695 was built for GTA V Legacy 3889.
EXPECTED_GAME_BUILD = 3889
EXPECTED_PACKAGE_VERSION = "0.4.9"
EXPECTED_PACKAGE_BUILD = "9695"
EXPECTED_PROTON_VERSION = "GE-Proton11-14"

PACKAGE_REQUIRED_FILES = (
    "RAGEPluginHook.exe",
    "plugins/LSPD First Response.dll",
    "lspdfr/lspdfr.ini",
    "lspdfr/data/agency.xml",
)

# Files that belong to RAGE Plugin Hook / its runtime, rather than LSPDFR itself.
# Kept by default when uninstalling so other RPH plugins do not break.
RPH_FILES = {
    "RAGEPluginHook.exe",
    "RPH_Readme.txt",
    "DefaultSkin.png",
    "cursor_32_2.png",
    "DdsConvert.dll",
    "discord-rpc.dll",
    "DiscordRpcNet.dll",
    "EasyHook.dll",
    "EasyHook64.dll",
    "EasyLoad64.dll",
    "FW1FontWrapper.dll",
    "Gwen.dll",
    "Gwen.UnitTest.dll",
    "LMS.Common.dll",
    "LMS.PortableExecutable.dll",
    "Microsoft.Expression.Drawing.dll",
    "Microsoft.VisualStudio.QualityTools.UnitTestFramework.dll",
    "Mono.Cecil.dll",
    "Mono.Cecil.Mdb.dll",
    "Mono.Cecil.Pdb.dll",
    "Mono.Cecil.Rocks.dll",
    "SlimDX.dll",
    "System.ValueTuple.dll",
    "XInput1_4.dll",
}

USER_CONFIG_PATHS = {
    "lspdfr/lspdfr.ini",
    "lspdfr/keys.ini",
}
USER_DATA_PREFIXES = (
    "lspdfr/data/custom/",
    "plugins/LSPDFR/",
)

ASSETS_DIR = Path(__file__).resolve().parent / "assets"
LOGO_PATH = ASSETS_DIR / "logo_frx.png"
ICON_PATH = ASSETS_DIR / "icon.png"

# FRX's own LSPDFR plugin. It patches the native scanner playback so one
# DirectSound device is reused instead of leaking one wine_dsound_mix thread
# per scanner sound. Installed by payload.install_package().
BACKGROUND_DIR = ASSETS_DIR / "background"
SCANNERFIX_DIR = ASSETS_DIR / "scannerfix"
SCANNERFIX_FILES = (
    ("ScannerFix.dll", "plugins/LSPDFR/ScannerFix.dll"),
    ("ScannerFix.pdb", "plugins/LSPDFR/ScannerFix.pdb"),
    ("0Harmony.dll", "plugins/LSPDFR/0Harmony.dll"),
)

WINETRICKS_VERBS_DOTNET = ("dotnet472", "dotnet48")
