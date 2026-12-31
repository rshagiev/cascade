#!/bin/bash
set -euo pipefail
cdroot=$(cd "$(dirname "$0")/.." && pwd)
icons="$1/share/icons/hicolor/1024x1024/apps"
entries="$1/share/applications"
mkdir -p "$icons" "$entries"
cp "$cdroot/assets/cascade-icon.png" "$icons/cascade.png"
cp "$cdroot/packaging/linux/cascade.desktop" "$entries/"
if [[ ${2:-} == demo ]]; then
    sed -e 's/^Name=Cascade$/Name=Cascade Demo/' -e 's/^Exec=Cascade$/Exec=Cascade-Demo/' \
        -e 's/^Comment=.*/Comment=Offline VPN setup simulation/' \
        -e 's/^Comment\[ru\]=.*/Comment[ru]=Демонстрация настройки VPN без сети/' \
        "$entries/cascade.desktop" > "$entries/cascade-demo.desktop"
    rm "$entries/cascade.desktop"
fi
