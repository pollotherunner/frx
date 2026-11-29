<p align="center">
  <img src="assets/logo_frx.png" alt="FRX" width="520">
</p>

<p align="center">
  <img src="docs/screenshot.png" alt="FRX installer" width="620">
</p>

<p align="center">
  <b>LSPDFR 0.4.9 (Build 9695) installer and uninstaller for GTA V Legacy on Linux.</b>
</p>

FRX uses the Wine/Proton prefix you already have. It does not install or manage
Proton/Wine, and it does not create a prefix. Tested with **GE-Proton 11-14** on
Arch + KDE.

## Download

[Latest release](https://github.com/pollotherunner/frx/releases/latest) —
`FRX-0.1.3-x86_64.AppImage`.

The AppImage bundles Python, PySide6, winetricks, **FRX ScannerFix**, and
**Harmony**. You still need:

- **GTA V Legacy** build **3889**
- An existing Wine/Proton prefix (launch GTA V once first)
- Your runner's Wine/Proton binary
- `cabextract` (used by .NET)
- The official `lspdfr_*_Manual_Install.zip` (not `setup.exe`)

## Features

- Three-step light flow: setup, Install LSPDFR, then Attach RAGE Plugin Hook.
  The background crossfades between LSPDFR screenshots; the workflow uses step
  dots and an uninstall gear.
- Requires a **GE-Proton** wine binary. A non-GE binary blocks setup; a
  different GE-Proton version shows a non-blocking warning.
- Verify opens installable prerequisites (.NET / VC++ / Windows mode) in a
  popup with an Install button and progress bar, and blocks on remaining
  issues with a second popup. The background is blurred behind both.
- Verify also detects an existing FRX/LSPDFR installation and goes straight to
  the Attach page. The LSPDFR zip is optional once the game is installed.
- Installer page with a centered **Install LSPDFR** button and progress bar.
  A successful install moves to the Attach page automatically.
- Attach page with **Attach RPH**, **Create script…** (save an executable
  `.sh` anywhere), and **Create shortcut**. The script attaches RPH to a
  running GTA V.
- Installs LSPDFR from the manual zip.
- Bundles and installs **FRX ScannerFix** into `Plugins/LSPDFR/` (LSPDFR plugin
  + Harmony). The native scanner reuses one DirectSound device instead of
  leaking one `wine_dsound_mix` thread per scanner sound.
- Installs **.NET Framework 4.7.2** (fallback 4.8), **VC++ 2010**, and resets
  the prefix to Windows 10.
- Writes `RagePluginHook.ini`, `startup.rphs`, and `commandline.txt`
  (`-nobattleye`).
- Creates an attach script or `~/LSPDFR (attach).desktop` shortcut.
- Backups, manifest, safe uninstall, and Doctor.

## Paths

| Field | Example |
| --- | --- |
| GTA V folder | `/mnt/ssd/Games Binaries/GTAV` |
| Prefix | `/mnt/ssd/Games Heroic/Heroic` (or its `pfx` folder) |
| LSPDFR zip | `lspdfr_049_9695_Manual_Install.zip` |
| Wine/Proton | `~/.config/heroic/tools/proton/GE-Proton-latest/files/bin/wine` |

Point Wine/Proton to the same **GE-Proton** binary your runner uses. FRX
blocks a non-GE binary and warns (without blocking) on a GE-Proton version
other than the tested one. System wine may not attach to a game running under
GE-Proton.

## How to play

### Epic / Heroic

1. Disable **BattlEye**: Rockstar Games Launcher → **Settings → General**.
2. Launch GTA V through Heroic and enter **story mode**.
3. Click **Attach RPH** in FRX or run `~/LSPDFR (attach).desktop`.

Do not use the shortcut to start the game. RPH would open the Rockstar Launcher
without Epic's authentication and it can show **Buy now**.

### Steam

Paste this into GTA V → Properties → Launch Options:
```bash
$(echo %command% | sed -r "s/proton waitforexitandrun .*/proton waitforexitandrun/") "$STEAM_COMPAT_INSTALL_PATH/RAGEPluginHook.exe"
```

### Wine / Lutris

```bash
env WINEPREFIX="/path/to/prefix" "/path/to/wine" \
  "/path/to/Grand Theft Auto V/RAGEPluginHook.exe"
```

Use **story mode only**. Do not enter GTA Online with mods.

## Build the AppImage

```bash
./packaging/build_appimage.sh
# output: dist/FRX-x86_64.AppImage
```

The script uses PyInstaller, downloads `winetricks` into `vendor/` (gitignored),
and uses `appimagetool`.

## Notes

- LSPDFR/RAGE Plugin Hook do not officially support Linux; Proton/Wine updates
  can break them.
- GTA V updates may require a newer LSPDFR build.
- The LSPDFR scanner audio can become inaudible under Proton; this is an open
  compatibility issue.
- Tested with GE-Proton 11-14. Other recent builds may work but are not guaranteed.

## Legal

FRX is not affiliated with Rockstar Games, Take-Two Interactive, G17 Media, or
LCPDFR.com. LSPDFR and RAGE Plugin Hook are not distributed by this project.
Download them from the official sources.

Code is MIT licensed. See `LICENSE`.
