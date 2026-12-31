#!/bin/bash
# Package the independent cascade.demo.main target with one copy of the packed art.
# Usage: package-demo.sh macos|TARGET bin-directory packed-assets output-directory
set -euo pipefail
project=$(cd "$(dirname "$0")/.." && pwd)
target=$1
bin=$(cd "$2" && pwd)
art=$(cd "$3" && pwd)
mkdir -p "$4"
out=$(cd "$4" && pwd)
for f in welcome.ink route-catalog.json menu-turn.spans profile-cylinder-14.delta; do test -s "$art/$f"; done
stage=$(mktemp -d "$out/.demo.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
cd "$stage"
export COPYFILE_DISABLE=1
case "$target" in
  macos)
    app="Cascade Demo.app"
    dir="$app/Contents"
    mkdir -p "$dir/MacOS" "$dir/Resources"
    cp -X "$bin/Cascade-Demo" "$dir/MacOS/"
    cp -X "$project/packaging/macos/Info.plist" "$dir/"
    for key in CFBundleName CFBundleDisplayName; do
      plutil -replace "$key" -string "Cascade Demo" "$dir/Info.plist"
    done
    plutil -remove CFBundleDocumentTypes "$dir/Info.plist"
    plutil -replace CFBundleIdentifier -string xyz.cascade.router.demo "$dir/Info.plist"
    plutil -replace CFBundleExecutable -string Cascade-Demo "$dir/Info.plist"
    cp -X "$project/assets/cascade.icns" "$dir/Resources/Cascade.icns"
    cp -RX "$art" "$dir/Resources/assets"
    cp "$project/packaging/THIRD-PARTY-NOTICES.txt" "$dir/Resources/assets/"
    codesign --force --sign - "$app"
    codesign --verify --strict "$app"
    archive="Cascade-Demo-macOS-$(uname -m).zip"
    zip -q -6 -r "$archive" "$app"
    test ! -e "$out/$app"
    mv "$app" "$out/"
    ;;
  x86_64-pc-windows-msvc)
    mkdir Cascade-Demo
    cp "$bin/Cascade-Demo.exe" Cascade-Demo/
    cp -R "$art" Cascade-Demo/assets
    cp "$project/packaging/THIRD-PARTY-NOTICES.txt" Cascade-Demo/assets/
    archive=Cascade-Demo-Windows-x64.zip
    zip -q -6 -r "$archive" Cascade-Demo
    ;;
  x86_64-unknown-linux-gnu|aarch64-unknown-linux-gnu)
    mkdir Cascade-Demo
    cp "$bin/Cascade-Demo" Cascade-Demo/
    cp -R "$bin/lib" Cascade-Demo/lib
    cp -R "$art" Cascade-Demo/assets
    cp "$project/packaging/THIRD-PARTY-NOTICES.txt" Cascade-Demo/assets/
    bash "$project/scripts/linux-icon.sh" "$stage/Cascade-Demo" demo
    arch=arm64
    if [[ $target == x86_64-* ]]; then arch=x64; fi
    archive="Cascade-Demo-Linux-$arch.tar.gz"
    tar -czf "$archive" Cascade-Demo
    ;;
  *) exit 2;;
esac
mv "$archive" "$out/"
