#!/bin/bash
# Native Blood runtime + losslessly packed frames. No network or router calls.
set -euo pipefail
cd "$(dirname "$0")/.."
B="${BLOOD:-$HOME/.blood/bin/blood}"
tmp=$(mktemp -d "${TMPDIR:-/tmp}/cascade-compact.XXXXXXXX")
trap 'rm -rf "$tmp"' EXIT
build() { "$B" --db "${CASCADE_BUILD_DB:-$tmp/db}" build "$1" -o "$2"; }
mkdir -p "$tmp/assets"
build cascade.pack.main "$tmp/pack"
"$tmp/pack" "$tmp/assets"
cp packaging/THIRD-PARTY-NOTICES.txt "$tmp/assets/"
if [[ ${1:-} == --verify ]]; then exit 0; fi
if [[ $# != 1 || -e $1 ]]; then echo 'Specify a new output directory or --verify.' >&2; exit 2; fi
case "$(uname -s)" in
  Darwin)
    dir="$tmp/out/Cascade.app/Contents"
    mkdir -p "$dir/MacOS" "$dir/Resources"
    cp -X packaging/macos/Info.plist "$dir/"
    cp -X assets/cascade.icns "$dir/Resources/Cascade.icns"
    mv "$tmp/assets" "$dir/Resources/"
    build cascade.main "$dir/MacOS/Cascade"
    codesign --force --sign - "$tmp/out/Cascade.app"
    codesign --verify --strict "$tmp/out/Cascade.app"
    (cd "$tmp/out"; COPYFILE_DISABLE=1 zip -q -6 -r "Cascade-macOS-$(uname -m).zip" Cascade.app)
    ;;
  Linux|MINGW*|MSYS*)
    mkdir -p "$tmp/out"
    mv "$tmp/assets" "$tmp/out/"
    exe=Cascade
    if [[ $(uname -s) != Linux ]]; then exe=Cascade.exe; fi
    build cascade.main "$tmp/out/$exe"
    if [[ $exe == Cascade ]]; then bash scripts/linux-icon.sh "$tmp/out"; fi
    ;;
  *) exit 2;;
esac
mv "$tmp/out" "$1"
