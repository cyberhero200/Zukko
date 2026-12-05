#!/usr/bin/env bash
# Turns dist/Zukko (PyInstaller output) into a .deb and an .AppImage.
# Usage: packaging/linux/build_packages.sh 0.1.0
set -euo pipefail
VERSION="${1:-0.1.0}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
OUT="$ROOT/out"
mkdir -p "$OUT"
cd "$ROOT"

# ---------- .deb (Ubuntu, Debian, Mint...) ----------
PKG="$(mktemp -d)/zukko_${VERSION}_amd64"
mkdir -p "$PKG/DEBIAN" "$PKG/opt/zukko" "$PKG/usr/bin" \
         "$PKG/usr/share/applications" "$PKG/usr/share/icons/hicolor/256x256/apps"
cp -r dist/Zukko/* "$PKG/opt/zukko/"
ln -s /opt/zukko/Zukko "$PKG/usr/bin/zukko"
cp packaging/linux/zukko.desktop "$PKG/usr/share/applications/"
cp zukko/assets/icon-256.png "$PKG/usr/share/icons/hicolor/256x256/apps/zukko.png"
cat > "$PKG/DEBIAN/control" <<EOF
Package: zukko
Version: ${VERSION}
Section: utils
Priority: optional
Architecture: amd64
Depends: libportaudio2
Recommends: espeak-ng
Maintainer: Behruz Rustamov <cyberhero200@users.noreply.github.com>
Homepage: https://github.com/cyberhero200/zukko
Description: Zukko - offline Uzbek voice assistant
 O'zbek tilida gapiradigan, internetsiz ishlaydigan kompyuter yordamchisi.
EOF
dpkg-deb --root-owner-group --build "$PKG" "$OUT/zukko_${VERSION}_amd64.deb"

# ---------- .AppImage (any Linux distro) ----------
if [ -n "${APPIMAGETOOL:-}" ] && [ -x "$APPIMAGETOOL" ]; then
  APP="$(mktemp -d)/Zukko.AppDir"
  mkdir -p "$APP/usr/bin"
  cp -r dist/Zukko/* "$APP/usr/bin/"
  cp packaging/linux/zukko.desktop "$APP/zukko.desktop"
  cp zukko/assets/icon-256.png "$APP/zukko.png"
  printf '#!/bin/sh\nexec "$(dirname "$(readlink -f "$0")")/usr/bin/Zukko" "$@"\n' > "$APP/AppRun"
  chmod +x "$APP/AppRun"
  ARCH=x86_64 "$APPIMAGETOOL" --appimage-extract-and-run "$APP" "$OUT/Zukko-Linux-x86_64.AppImage"
fi
ls -la "$OUT"
