#!/bin/bash
# Stage just the nine approved derivatives and common resources.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
locked=$1
art=$2
mkdir -p "$art"
[[ -z $(ls -A "$art") ]]
while read -r hash file; do cp -X "$locked/$file" "$art/"; done < packaging/frm3.sha256
(cd "$art"; shasum -a 256 -c "$root/packaging/frm3.sha256")
for file in welcome.ink route-catalog.json rockblack-license.txt choice-grain{,-middle,-bottom}.rgba \
    routes-globe-clean.rgba etch-{long,short,vertical,red,search}.rgba firmware-{base,plate,digit,memory}.rgba \
    menu-symbols.rgba profile-{bow,body}.rgba; do
    cp -X "assets/$file" "$art/"
done
cp -X packaging/THIRD-PARTY-NOTICES.txt "$art/"
