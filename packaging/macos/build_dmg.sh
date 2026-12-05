#!/usr/bin/env bash
# Turns dist/Zukko.app into a .dmg with the usual "drag to Applications" window.
# Usage: packaging/macos/build_dmg.sh Zukko-macOS-AppleSilicon
set -euo pipefail
NAME="${1:-Zukko-macOS}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
mkdir -p out
APP="dist/Zukko.app"

# macOS asks the user for microphone access only if the app explains why.
/usr/libexec/PlistBuddy -c "Add :NSMicrophoneUsageDescription string 'Zukko sizning buyruqlaringizni eshitishi uchun mikrofon kerak. Ovoz kompyuterdan chiqmaydi.'" "$APP/Contents/Info.plist" || true
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString ${VERSION:-0.1.0}" "$APP/Contents/Info.plist" || true
# Ad-hoc signature so Apple Silicon will run it (not notarized: first launch = right-click > Open).
codesign --force --deep --sign - "$APP" || true

STAGE="$(mktemp -d)"
cp -R "$APP" "$STAGE/"
ln -s /Applications "$STAGE/Applications"
hdiutil create -volname "Zukko" -srcfolder "$STAGE" -ov -format UDZO "out/${NAME}.dmg"
ls -la out
