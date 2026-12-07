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
# Retina: without this the whole app is drawn at half resolution and looks blurry.
/usr/libexec/PlistBuddy -c "Add :NSHighResolutionCapable bool true" "$PLIST" 2>/dev/null \
  || /usr/libexec/PlistBuddy -c "Set :NSHighResolutionCapable true" "$PLIST"
/usr/libexec/PlistBuddy -c "Add :NSAppleEventsUsageDescription string 'Oynalarni joylashtirish, dasturlarni yopish va Finder’da belgilangan fayllarni olish uchun. / To arrange windows, quit apps and read the Finder selection when you ask.'" "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :NSCameraUsageDescription string 'Koʻrish rejimi uchun: qoʻl ishoralari va yuz faqat shu Mac’da taniladi, hech narsa yozilmaydi va yuborilmaydi. / For Vision mode: hand gestures and face are tracked on this Mac only; nothing is recorded or sent.'" "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :NSRequiresAquaSystemAppearance bool false" "$PLIST" 2>/dev/null || true
/usr/libexec/PlistBuddy -c "Add :LSMinimumSystemVersion string 11.0" "$PLIST" 2>/dev/null || true

# Signing. With Apple Developer secrets: real signature + notarization (no warnings).
# Without them: ad-hoc signature (macOS shows "could not verify" once).
cat > /tmp/zukko.entitlements <<'EOF'
<?xml version="1.0" encoding="UTF-8"?>
<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">
<plist version="1.0"><dict>
  <key>com.apple.security.device.audio-input</key><true/>
  <key>com.apple.security.device.camera</key><true/>
  <key>com.apple.security.automation.apple-events</key><true/>
  <key>com.apple.security.cs.allow-unsigned-executable-memory</key><true/>
  <key>com.apple.security.cs.disable-library-validation</key><true/>
</dict></plist>
EOF
IDENTITY="-"
if [ -n "${MACOS_CERT_P12_BASE64:-}" ] && [ -n "${MACOS_SIGN_IDENTITY:-}" ]; then
  KC=/tmp/zukko-build.keychain
  security create-keychain -p zukko "$KC"
  security set-keychain-settings "$KC"
  security unlock-keychain -p zukko "$KC"
  echo "$MACOS_CERT_P12_BASE64" | base64 --decode > /tmp/zukko-cert.p12
  security import /tmp/zukko-cert.p12 -k "$KC" -P "$MACOS_CERT_PASSWORD" -T /usr/bin/codesign
  security list-keychains -d user -s "$KC" $(security list-keychains -d user | tr -d '"')
  security set-key-partition-list -S apple-tool:,apple: -s -k zukko "$KC"
  IDENTITY="$MACOS_SIGN_IDENTITY"
fi
# A fixed certificate (even self-signed, see make_signing_cert.sh) keeps the same identity on
# every build, so macOS remembers Accessibility/App Management across updates.
SIGNED=0
if [ "$IDENTITY" != "-" ]; then
  codesign --force --deep --options runtime --timestamp --sign "$IDENTITY" --entitlements /tmp/zukko.entitlements "$APP" && SIGNED=1
  [ $SIGNED = 1 ] || { codesign --force --deep --options runtime --sign "$IDENTITY" --entitlements /tmp/zukko.entitlements "$APP" && SIGNED=1; }
fi
[ $SIGNED = 1 ] || codesign --force --deep --sign - --entitlements /tmp/zukko.entitlements "$APP" || codesign --force --deep --sign - "$APP" || true
codesign -dv "$APP" 2>&1 | grep -E "Authority|Signature|Identifier" || true
# The in-app updater checks this signature: never ship a bundle that fails it.
codesign --verify --deep --strict "$APP" && echo "signature OK"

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
if [ "$IDENTITY" != "-" ] && [ -n "${APPLE_ID:-}" ]; then
  codesign --force --sign "$IDENTITY" "out/${NAME}.dmg"
  xcrun notarytool submit "out/${NAME}.dmg" --apple-id "$APPLE_ID" --team-id "$APPLE_TEAM_ID" \
    --password "$APPLE_APP_PASSWORD" --wait
  xcrun stapler staple "out/${NAME}.dmg"
  echo "Notarized: opens with no warning"
fi
ls -la out
