#!/usr/bin/env bash
# Turns dist/Zukko.app into a styled .dmg: Zukko on the left, Applications on
# the right, an arrow between them on a Zukko-branded background.
# Usage: packaging/macos/build_dmg.sh Zukko-macOS-AppleSilicon
set -euo pipefail
NAME="${1:-Zukko-macOS}"
ROOT="$(cd "$(dirname "$0")/../.." && pwd)"
cd "$ROOT"
mkdir -p out
APP="dist/Zukko.app"
PLIST="$APP/Contents/Info.plist"

# macOS asks for microphone access only if the app explains why.
/usr/libexec/PlistBuddy -c "Add :NSMicrophoneUsageDescription string 'Zukko buyruqlaringizni eshitishi uchun mikrofon kerak. Ovozingiz kompyuterdan chiqmaydi. / Zukko needs the microphone to hear your commands. Your voice never leaves this Mac.'" "$PLIST" 2>/dev/null \
  || /usr/libexec/PlistBuddy -c "Set :NSMicrophoneUsageDescription 'Zukko needs the microphone to hear your commands.'" "$PLIST"
/usr/libexec/PlistBuddy -c "Set :CFBundleShortVersionString ${VERSION:-0.2.1}" "$PLIST" || true
/usr/libexec/PlistBuddy -c "Add :CFBundleDisplayName string Zukko" "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :LSMinimumSystemVersion string 11.0" "$PLIST" 2>/dev/null || true

# Ad-hoc signature with mic entitlement so Apple Silicon runs it and can ask for the mic.
cat > /tmp/zukko.entitlements <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>com.apple.security.device.audio-input</key><true/>
</dict></plist>
EOF
codesign --force --deep --sign - --entitlements /tmp/zukko.entitlements "$APP" || codesign --force --deep --sign - "$APP" || true

# Retina background: combine 1x + 2x into one TIFF.
BG="packaging/macos/dmg-background.png"
if tiffutil -cathidpicheck packaging/macos/dmg-background.png packaging/macos/dmg-background@2x.png -out /tmp/zukko-bg.tiff 2>/dev/null; then
  BG=/tmp/zukko-bg.tiff
fi

rm -f "out/${NAME}.dmg"
if command -v create-dmg >/dev/null 2>&1 && create-dmg \
    --volname "Zukko" \
    --background "$BG" \
    --window-pos 200 120 --window-size 660 400 \
    --icon-size 110 \
    --icon "Zukko.app" 165 205 \
    --hide-extension "Zukko.app" \
    --app-drop-link 495 205 \
    "out/${NAME}.dmg" "$APP"; then
  echo "Styled DMG created"
else
  echo "create-dmg unavailable or failed; building a plain DMG"
  rm -f "out/${NAME}.dmg"
  STAGE="$(mktemp -d)"
  cp -R "$APP" "$STAGE/"
  ln -s /Applications "$STAGE/Applications"
  hdiutil create -volname "Zukko" -srcfolder "$STAGE" -ov -format UDZO "out/${NAME}.dmg"
fi
ls -la out
