#!/bin/bash
# Mac packaging only. Input must already match the signed release.
set -euo pipefail
here=$(cd "$(dirname "$0")" && pwd)
root=$(cd "$here/../.." && pwd)
src=$(cd "$1" && pwd)
mkdir -p "$2"
out=$(cd "$2" && pwd)
(cd "$src" && shasum -a 256 -c SHA256SUMS)
work=$(mktemp -d)
mounted=0
cleanup() {
  if [[ $mounted == 1 ]]; then hdiutil detach "$work/mount" || return; fi
  rm -r "$work"
}
trap cleanup EXIT
mkdir "$work/mac" "$work/win" "$work/mount"
unzip -q "$src/Cascade-macOS-arm64.zip" -d "$work/mac"
codesign --verify --deep --strict "$work/mac/Cascade.app"
ln -s /Applications "$work/mac/Applications"
dmg="$out/Cascade-macOS-arm64.dmg"
hdiutil create -quiet -volname Cascade -fs HFS+ -format UDZO -srcfolder "$work/mac" "$dmg"
hdiutil verify "$dmg"
hdiutil attach -nobrowse -readonly -noautoopen -mountpoint "$work/mount" "$dmg"
mounted=1
test "$(readlink "$work/mount/Applications")" = /Applications
codesign --verify --strict --deep "$work/mount/Cascade.app"
diff -qr "$work/mac/Cascade.app" "$work/mount/Cascade.app"
hdiutil detach "$work/mount"
mounted=0
for n in Cascade Cascade-Demo; do
  unzip -q "$src/$n-Windows-x64.zip" -d "$work/win"
  exe="$out/$n-Windows-x64.exe"
  set -- "-DSOURCE=$work/win" "-DICON=$root/assets/cascade.ico" "-DOUTPUT=$exe"
  folder='$0'
  if [[ $n == Cascade-Demo ]]; then set -- "$@" -DDEMO; folder='$PLUGINSDIR/Cascade-Demo'; fi
  makensis "$@" "$here/windows.nsi"
  7zz x -y "$exe" "-o$work/check-$n"
  diff -qr "$work/win/$n" "$work/check-$n/$folder"
done
bash "$here/linux.sh" "$src" "$out"
(cd "$out" && shasum -a 256 *.exe *.dmg *.run > INSTALLER-SHA256SUMS)
