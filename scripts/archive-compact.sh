#!/bin/bash
# Stage the same verified payload for both ELF builds and Windows GUI.
set -euo pipefail
root=$1
art=$2
out=$3
test -s "$art/profile-cylinder-14.delta"
test -s "$art/menu-turn.spans"
test -s "$art/discovery-giga.ink"
mkdir -p "$out"
stage=$(mktemp -d "${TMPDIR:-/tmp}/cascade-archives.XXXXXXXX")
trap 'rm -rf "$stage"' EXIT
for target in x86_64-pc-windows-msvc x86_64-unknown-linux-gnu aarch64-unknown-linux-gnu; do
    pkg="$stage/$target/Cascade"
    mkdir -p "$pkg"
    cp -R "$art" "$pkg/assets"
    if [[ $target == x86_64-pc-windows-msvc ]]; then
        cp "$root/$target/Cascade.exe" "$pkg/"
        (cd "$stage/$target"; COPYFILE_DISABLE=1 zip -q -6 -r "$stage/Cascade-Windows-x64.zip" Cascade)
    else
        bash "$(dirname "$0")/linux-icon.sh" "$pkg"
        arch=arm64
        if [[ $target == x86_64-* ]]; then arch=x64; fi
        cp "$root/$target/Cascade" "$pkg/"
        cp -R "$root/$target/lib" "$pkg/"
        (cd "$stage/$target"; COPYFILE_DISABLE=1 tar -czf "$stage/Cascade-Linux-$arch.tar.gz" Cascade)
    fi
done
mv "$stage"/*.zip "$stage"/*.tar.gz "$out/"
