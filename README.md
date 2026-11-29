<p align="center">
  <img src="assets/logo_frx.png" alt="FRX" width="520">
</p>

<p align="center">
  <img src="docs/screenshot.png" alt="FRX setup" width="720">
</p>

<p align="center">
  <b>LSPDFR 0.4.9 (Build 9695) installer for GTA V Legacy on Linux.</b>
</p>

FRX installs LSPDFR, RAGE Plugin Hook, and the bundled **FRX ScannerFix** into
an existing Wine/Proton prefix. It does not manage Proton/Wine. Tested with
**GE-Proton 11-14** on Arch + KDE.

## Download

[Latest release](https://github.com/pollotherunner/frx/releases/latest) —
`FRX-0.1.3-x86_64.AppImage`.

You need **GTA V Legacy 3889**, an existing prefix, the same **GE-Proton**
binary your runner uses, `cabextract`, and the official
`lspdfr_*_Manual_Install.zip` for a fresh install. The AppImage bundles Python,
PySide6, winetricks, ScannerFix, and Harmony.

## ScannerFix

FRX ScannerFix fixes LSPDFR's scanner thread leak: it reuses one DirectSound
device instead of leaking one `wine_dsound_mix` thread per scanner sound, which
could pile up during long sessions.

## Features

- Three-step light UI: **Verify** → **Install LSPDFR** → **Attach RPH**.
- Verify detects an existing install and skips straight to Attach; the zip is
  optional after the first install.
- Checks and installs missing .NET, VC++ 2010, and Windows mode; installs
  LSPDFR and the RPH/config files.
- Attach RPH, save an executable attach `.sh` anywhere, or create a desktop
  shortcut.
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

### Epic / Heroic

1. Disable **BattlEye**: Rockstar Games Launcher → **Settings → General**.
2. Launch GTA V through Heroic and enter **story mode**.
3. Click **Attach RPH**, run the saved script, or run
   `~/LSPDFR (attach).desktop`.

Do not start the game from the shortcut or script; RPH would open the Rockstar
Launcher without Epic's authentication.

### Steam

```bash
# GTA V → Properties → Launch Options
$(echo %command% | sed -r "s/proton waitforexitandrun .*/proton waitforexitandrun/") "$STEAM_COMPAT_INSTALL_PATH/RAGEPluginHook.exe"
```

### Wine / Lutris

```bash
env WINEPREFIX="/path/to/prefix" "/path/to/wine" \
  "/path/to/Grand Theft Auto V/RAGEPluginHook.exe"
```

Use **story mode only**. Do not enter GTA Online with mods.

## Build

```bash
./packaging/build_appimage.sh
# output: dist/FRX-x86_64.AppImage
```

## Notes

- LSPDFR/RAGE Plugin Hook do not officially support Linux; Proton/Wine updates
  can break them.
- GTA V updates may require a newer LSPDFR build.
- LSPDFR scanner audio can become inaudible under Proton.
- Tested with GE-Proton 11-14. Other recent GE builds may work but are not
  guaranteed.

## Legal

FRX is not affiliated with Rockstar Games, Take-Two Interactive, G17 Media, or
LCPDFR.com. LSPDFR and RAGE Plugin Hook are not distributed by this project.
Code is MIT licensed. See `LICENSE`.
