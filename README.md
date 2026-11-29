<p align="center"><img src="assets/logo_frx.png" alt="FRX" width="520"></p>
<p align="center"><img src="docs/screenshot.png" alt="FRX setup" width="720"></p>

<p align="center"><b>LSPDFR 0.4.9 (Build 9695) installer for GTA V Legacy on Linux.</b></p>

FRX installs LSPDFR, RAGE Plugin Hook, and **FRX ScannerFix** into an existing
Wine/Proton prefix. It does not manage Proton/Wine. Tested with GE-Proton
11-14 on Arch + KDE.

## Download

[Latest release](https://github.com/pollotherunner/frx/releases/latest) —
`FRX-0.1.3-x86_64.AppImage`.

The AppImage bundles Python, PySide6, winetricks, ScannerFix, and Harmony.
Requires GTA V Legacy 3889, an existing prefix, the same **GE-Proton** binary,
`cabextract`, and the official `lspdfr_*_Manual_Install.zip` for a fresh install.

## ScannerFix

Fixes LSPDFR's scanner thread leak: one DirectSound device is reused instead of
leaking one `wine_dsound_mix` thread per scanner sound, which could pile up in
long sessions.

## Features

- Three-step light UI: **Verify** → **Install LSPDFR** → **Attach RPH**.
- Verify detects an existing install and skips straight to Attach; the zip is
  optional after the first install.
- Checks and installs missing .NET, VC++ 2010, and Windows mode.
- Attach RPH, save an executable `.sh` attach script anywhere, or create a
  desktop shortcut.
- Manifest, backups, safe uninstall, and Doctor.

## Paths

| Field | Example |
| --- | --- |
| GTA V folder | `/mnt/ssd/Games Binaries/GTAV` |
| Prefix | `/mnt/ssd/Games Heroic/Heroic` (or its `pfx` folder) |
| LSPDFR zip | `lspdfr_049_9695_Manual_Install.zip` |
| Wine/Proton | `~/.config/heroic/tools/proton/GE-Proton-latest/files/bin/wine` |

Point Wine/Proton to the same GE-Proton binary. A non-GE binary blocks setup;
another GE-Proton version warns but lets you continue.

## How to play

**Epic / Heroic:** disable BattlEye in the Rockstar Games Launcher, launch GTA V
through Heroic, enter story mode, then click **Attach RPH** (or run the saved
script/shortcut). Do not start the game from the script or shortcut; Epic
authentication would fail.

**Steam:** add this to GTA V → Properties → Launch Options:
```bash
$(echo %command% | sed -r "s/proton waitforexitandrun .*/proton waitforexitandrun/") "$STEAM_COMPAT_INSTALL_PATH/RAGEPluginHook.exe"
```

**Wine / Lutris:** run `RAGEPluginHook.exe` with `WINEPREFIX` and your wine
binary after entering story mode. Use story mode only; no GTA Online with mods.

## Build

```bash
./packaging/build_appimage.sh
```

## Notes

- LSPDFR/RAGE Plugin Hook do not officially support Linux; Proton/Wine updates
  can break them.
- GTA V updates may require a newer LSPDFR build.
- Scanner audio can become inaudible under Proton.
- Tested with GE-Proton 11-14; other recent GE builds may work.

## Legal

FRX is not affiliated with Rockstar Games, Take-Two Interactive, G17 Media, or
LCPDFR.com. LSPDFR and RAGE Plugin Hook are not distributed here. Code is MIT.
