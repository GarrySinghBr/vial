#!/usr/bin/env bash
# Package dist/Vial.app into a disk image with an Applications shortcut.
#
#     bash macos/make_dmg.sh 0.3.0        (run from desktop/)
set -euo pipefail

version="${1:?usage: make_dmg.sh VERSION}"
here="$(cd "$(dirname "$0")/.." && pwd)"
app="$here/dist/Vial.app"
out="$here/dist/Vial-$version-macos.dmg"
[ -d "$app" ] || { echo "missing $app: run pyinstaller vial.spec first" >&2; exit 1; }

staging="$(mktemp -d)"
trap 'rm -rf "$staging"' EXIT
cp -R "$app" "$staging/"
ln -s /Applications "$staging/Applications"
rm -f "$out"
hdiutil create -volname "Vial $version" -srcfolder "$staging" -ov -format UDZO "$out"
echo "wrote $out"
