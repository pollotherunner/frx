# FRX — LSPDFR Linux Installer

<img src="assets/logo_frx.png" alt="FRX" width="520">

![FRX installer](docs/screenshot.png)

**FRX** installs and maintains **LSPDFR 0.4.9 (Build 9695)** for **GTA V Legacy** on Linux.
It works with the prefix you already use under Heroic, Steam, Lutris, or plain Wine —
it does **not** create prefixes, install Proton/Wine, or manage your runner.

> Early development. The installer, prerequisites, diagnostics, uninstaller, and
> AppImage build are implemented; repair is next.

---

## What it does

- Installs the **manual LSPDFR zip** into your GTA V Legacy folder.
- Installs missing prerequisites into an existing Wine/Proton prefix:
  - **.NET Framework 4.7.2** (falls back to 4.8 if needed)
  - **VC++ 2010**
  - resets the prefix to **Windows 10** after the .NET install
- Writes the RAGE Plugin Hook configuration:
  - `RagePluginHook.ini`
  - `startup.rphs`
  - `commandline.txt` (`-disableCustomLoadingScreen`, `-nobattleye`)
- Backs up overwritten files and records a manifest with SHA-256 hashes.
- Provides diagnostics (Doctor), a safe uninstaller, and an **LSPDFR (attach)**
  shortcut in your home folder.

## What it does not do

- It does not install or update Proton/Wine.
- It does not create a Wine prefix. The prefix must already exist
  (`system.reg` + `drive_c`); launch GTA V once through your runner first.
- It does not modify Heroic, Steam, or Lutris.
- It does not download or redistribute LSPDFR/RAGE Plugin Hook. Use the official
  `lspdfr_*_Manual_Install.zip` from LCPDFR.com.
- It does not support GTA V Enhanced with this build. Enhanced has a separate
  LSPDFR preview package.

## Requirements

- Linux (tested on Arch + KDE; should work on other distros).
- Python 3.11+ for the source version (the AppImage bundles it).
- **GTA V Legacy** build **3889**.
- An existing Wine/Proton prefix for GTA V.
- Your Wine/Proton binary; `winetricks` (bundled in the AppImage) and `cabextract` for .NET.
- The **manual install zip**, not `setup.exe`.

The tested path uses **GE-Proton 11-1** and `dotnet472`; other recent Proton/Wine
builds usually work, but are not guaranteed.

The AppImage bundles Python, PySide6, and `winetricks`; you still need your
Wine/Proton and `cabextract` (for .NET).

## Run from source

```bash
git clone https://github.com/pollotherunner/frx.git
cd frx
python3 -m venv .venv
source .venv/bin/activate
pip install -e ".[dev]"
python -m frx
```

Headless diagnostics:

```bash
python -m frx --check \
  --game "/path/to/Grand Theft Auto V" \
  --prefix "/path/to/prefix" \
  --zip "/path/to/lspdfr_049_9695_Manual_Install.zip" \
  --wine "/path/to/GE-Proton/files/bin/wine"
```

UI smoke render (offscreen, useful in CI):

```bash
QT_QPA_PLATFORM=offscreen python -m frx --smoke /tmp/frx.png
```

## Paths

FRX asks for four paths:

| Field | Example |
| --- | --- |
| GTA V folder | `/mnt/ssd/Games Binaries/GTAV` |
| Prefix | `/mnt/ssd/Games Heroic/Heroic` (or the `pfx` folder) |
| LSPDFR zip | `lspdfr_049_9695_Manual_Install.zip` |
| Wine/Proton (required for Proton) | `~/.config/heroic/tools/proton/GE-Proton-latest/files/bin/wine` |

For a Proton prefix, point the Wine field to the **same Wine/Proton your runner
uses**. If it is empty, FRX falls back to `wine` from `PATH`, but system wine may
not attach to a game running under GE-Proton. On Heroic the path is usually
`~/.config/heroic/tools/proton/GE-Proton-latest/files/bin/wine`.

## How to play

`RAGEPluginHook.exe` loads LSPDFR — not `GTA5.exe`. On Linux it must run in the
same prefix as the game.

- **Heroic / Epic**: launch GTA V through Heroic, enter **story mode**, then
  click **Attach RPH** in FRX or run the **LSPDFR (attach)** shortcut (or *Run EXE
  on Prefix* with `RAGEPluginHook.exe`). Do **not** use the shortcut to start the
  game: RPH would open the Rockstar Launcher without Epic's auth arguments and
  it can show **Buy now**.

The shortcut is created in your **home directory** as
`~/LSPDFR (attach).desktop`, not in the applications menu. It requires your
runner's Wine/Proton and the game already running.
- **Steam**: paste the launch option below into GTA V properties:
  ```bash
  $(echo %command% | sed -r "s/proton waitforexitandrun .*/proton waitforexitandrun/") "$STEAM_COMPAT_INSTALL_PATH/RAGEPluginHook.exe"
  ```
- **Wine/Lutris**: run the generated shortcut or:
  ```bash
  env WINEPREFIX="/path/to/prefix" "/path/to/wine" \
    "/path/to/Grand Theft Auto V/RAGEPluginHook.exe"
  ```

Use **story mode only**. Do not enter GTA Online with mods.

## Safety and backups

- Files that would be overwritten are copied to
  `~/.local/share/frx/backups/<game-key>/<timestamp>/`.
- A manifest is stored in `~/.local/share/frx/manifests/` and in
  `lspdfr/.frx-manifest.json` inside the game folder.
- The uninstaller removes only files that still match the manifest hashes;
  modified files are kept and reported. Removed files go to
  `~/.local/share/frx/trash/`.
- The uninstaller **never** touches the prefix, .NET, VC++, Proton/Wine, or the
  runner.

## Troubleshooting

### RPH says "Please disable BattlEye"

`-nobattleye` in `commandline.txt` is not enough for the Epic/Rockstar version:
the Rockstar Games Launcher can still start `GTA5_BE.exe` before the game.

1. Close GTA V and RPH.
2. Open the Rockstar Games Launcher inside the same prefix.
3. Go to **Settings > General** and uncheck **BattlEye**.
4. Launch GTA V through Heroic and check that `GTA5_BE.exe` is not running.
5. Enter story mode, then click **Attach RPH** in FRX or run the
   **LSPDFR (attach)** shortcut.

### Rockstar Launcher shows "Buy now" (Epic/Heroic)

Do **not** start RPH first. On an Epic/Heroic install, RPH would start the
Rockstar Launcher without Epic's authentication arguments, so the launcher can
show the game as not owned even though it is installed.

1. Launch GTA V through Heroic.
2. Enter **story mode**.
3. Then click **Attach RPH** in FRX or run the **LSPDFR (attach)** shortcut.

The shortcut does not start GTA V; it attaches RAGE Plugin Hook to the running
game using the same prefix and Wine/Proton. It is created in your home folder,
not in the applications menu.

## Known limitations

- LSPDFR/RAGE Plugin Hook have no official Linux support. Proton/Wine updates
  can break them.
- GTA V updates can require a newer LSPDFR build. This package targets build
  3889 / LSPDFR 9695.
- The LSPDFR scanner audio can become inaudible under Proton; this is an open
  compatibility issue, not an installation problem.
- First RPH launch still requires accepting the RAGE Plugin Hook license.

## Build the AppImage

```bash
./packaging/build_appimage.sh
# output: dist/FRX-x86_64.AppImage
```

The script uses PyInstaller, downloads `winetricks` into `vendor/` (gitignored),
and uses `appimagetool`. The resulting AppImage is self-contained for Python and
PySide6; it still uses your Wine/Proton prefix and system `cabextract`.

## Development

```bash
pytest
python scripts/make_assets.py   # regenerate logo/icon from the source PNG
```

Project layout:

```
src/frx/
  core/      # game, prefix, payload, config, winetricks, manifest, uninstall
  ui/        # PySide6 pages and theme
  assets/    # transparent logo + app icon
scripts/     # asset generation
tests/       # core tests
```

## Legal

FRX is not affiliated with Rockstar Games, Take-Two Interactive, G17 Media, or
LCPDFR.com. LSPDFR and RAGE Plugin Hook are the property of their respective
authors and are not distributed by this project. Download them from the official
sources and follow their licenses.

The code in this repository is released under the MIT License. See `LICENSE`.
