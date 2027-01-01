#!/bin/bash
# Side-by-side local test build. Never register documents or install/update Cascade.
set -euo pipefail
cd "$(dirname "$0")/.."
root=$PWD
out=${1:?pass an absolute output directory}
locked=${2:?pass a directory with the nine locked FRM3 files}
db=${3:?pass an absolute disposable Blood database path}
[[ $(uname -s) == Darwin && $out == /* && $db == /* ]]
name=Cascade-FRM3-Agent-Test
app="$out/$name.app"
dir="$app/Contents"
art="$dir/Resources/assets"
[[ ! -e "$app" && ! -e "$out/$name.zip" ]]
(cd "$locked"; shasum -a 256 -c "$root/packaging/frm3.sha256")
mkdir -p "$dir/MacOS" "$art"
bash scripts/stage-frm3.sh "$locked" "$art"
cp -X assets/cascade.icns "$dir/Resources/Cascade.icns"
python3 - "$dir/Info.plist" <<'PY'
import plistlib, sys
with open('packaging/macos/Info.plist','rb') as f:
    info = plistlib.load(f)
del info['CFBundleDocumentTypes']
info.update(CFBundleIdentifier='xyz.cascade.test.frm3-agent', CFBundleName='Cascade FRM3 Test',
            CFBundleDisplayName='Cascade FRM3 + Agent Test')
with open(sys.argv[1],'xb') as f:
    plistlib.dump(info,f)
PY
"${BLOOD:-$HOME/.blood/bin/blood}" --db "$db" build cascade.candidate.main -o "$dir/MacOS/Cascade"
codesign --force --sign - "$app"
codesign --verify --strict "$app"
(cd "$out"; COPYFILE_DISABLE=1 zip -q -6 -r "$name.zip" "$name.app"; unzip -tq "$name.zip")
