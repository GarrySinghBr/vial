#!/usr/bin/env bash
# Package dist/Vial.app into a branded disk image: an ivory window with the
# app on the left, an arrow, and the Applications folder on the right.
#
#     bash macos/make_dmg.sh 0.3.0        (run from desktop/)
#
# Uses create-dmg (brew install create-dmg) for the window layout; without
# it, falls back to a plain disk image with an Applications shortcut.
set -euo pipefail

version="${1:?usage: make_dmg.sh VERSION}"
here="$(cd "$(dirname "$0")/.." && pwd)"
app="$here/dist/Vial.app"
out="$here/dist/Vial-$version-macos.dmg"
[ -d "$app" ] || { echo "missing $app: run pyinstaller vial.spec first" >&2; exit 1; }
rm -f "$out"

if command -v create-dmg >/dev/null; then
  staging="$(mktemp -d)"   # becomes the disk image's contents
  art="$(mktemp -d)"       # kept apart, so only the app is in the image
  trap 'rm -rf "$staging" "$art"' EXIT
  cp -R "$app" "$staging/"
  # Both resolutions in one file, so the background is sharp on Retina
  # screens. Finder can't use a background whose name starts with a dot.
  tiffutil -cathidpicheck "$here/assets/dmg-background.png" "$here/assets/dmg-background@2x.png" \
    -out "$art/background.tiff"
  # Icon positions match the gaps left in the background (assets/make_installer_art.py).
  create-dmg \
    --volname "Vial $version" \
    --volicon "$here/assets/icon.icns" \
    --background "$staging/.background.tiff" \
    --window-pos 200 120 \
    --window-size 660 400 \
    --icon-size 112 \
    --text-size 13 \
    --icon "Vial.app" 180 170 \
    --hide-extension "Vial.app" \
    --app-drop-link 480 170 \
    --no-internet-enable \
    "$out" "$staging/Vial.app"
else
  echo "create-dmg not found: building a plain disk image" >&2
  staging="$(mktemp -d)"
  trap 'rm -rf "$staging"' EXIT
  cp -R "$app" "$staging/"
  ln -s /Applications "$staging/Applications"
  hdiutil create -volname "Vial $version" -srcfolder "$staging" -ov -format UDZO "$out"
fi
echo "wrote $out"
