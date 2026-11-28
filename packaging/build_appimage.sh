#!/usr/bin/env bash
# Build a self-contained FRX AppImage.
set -euo pipefail

ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
BUILD="$ROOT/.build"
APPDIR="$BUILD/AppDir"
DIST="$ROOT/dist"
TOOL="$BUILD/appimagetool"

mkdir -p "$BUILD" "$DIST" "$ROOT/vendor"

if [ ! -x "$ROOT/vendor/winetricks" ]; then
    echo "==> fetching winetricks"
    curl -fsSL -o "$ROOT/vendor/winetricks" \
        https://raw.githubusercontent.com/Winetricks/winetricks/master/src/winetricks
    chmod +x "$ROOT/vendor/winetricks"
fi

echo "==> running PyInstaller"
python3 -m PyInstaller \
    --noconfirm --clean --windowed \
    --name frx \
    --icon "$ROOT/assets/icon.png" \
    --paths "$ROOT/src" \
    --add-data "$ROOT/src/frx/assets:frx/assets" \
    --add-data "$ROOT/vendor/winetricks:vendor" \
    --distpath "$DIST" \
    --workpath "$BUILD/work" \
    --specpath "$BUILD" \
    "$ROOT/run_frx.py"

echo "==> creating AppDir"
rm -rf "$APPDIR"
mkdir -p "$APPDIR/usr/bin" "$APPDIR/usr/share/icons/hicolor/512x512/apps"
cp -a "$DIST/frx/." "$APPDIR/usr/bin/"
cp "$ROOT/assets/icon.png" "$APPDIR/usr/share/icons/hicolor/512x512/apps/frx.png"
cp "$ROOT/assets/icon.png" "$APPDIR/frx.png"

cat > "$APPDIR/AppRun" <<'EOF'
#!/bin/sh
HERE="$(dirname "$(readlink -f "$0")")"
exec "$HERE/usr/bin/frx" "$@"
EOF
chmod +x "$APPDIR/AppRun"

cat > "$APPDIR/frx.desktop" <<'EOF'
[Desktop Entry]
Type=Application
Name=FRX
Comment=LSPDFR installer and maintenance tool for GTA V Legacy on Linux
Exec=frx
Icon=frx
Terminal=false
Categories=Game;
StartupNotify=false
EOF

if [ ! -x "$TOOL" ]; then
    echo "==> fetching appimagetool"
    curl -fL --retry 3 -o "$TOOL" \
        https://github.com/AppImage/appimagetool/releases/download/continuous/appimagetool-x86_64.AppImage
    chmod +x "$TOOL"
fi

echo "==> building AppImage"
OUTPUT="$DIST/FRX-x86_64.AppImage"
TEMP_OUTPUT="$DIST/FRX-x86_64.AppImage.new"
rm -f "$TEMP_OUTPUT"
ARCH=x86_64 APPIMAGE_EXTRACT_AND_RUN=1 "$TOOL" "$APPDIR" "$TEMP_OUTPUT"
chmod +x "$TEMP_OUTPUT"
mv -f "$TEMP_OUTPUT" "$OUTPUT"
echo "==> done: $OUTPUT"
