#!/bin/bash
set -euo pipefail
root=$(cd "$(dirname "$0")/.." && pwd)
cd "$1"
for file in welcome.ink route-catalog.json; do test -s "$file"; done
if compgen -G '*.frm' >/dev/null; then
    shasum -a 256 -c "$root/packaging/frm3.sha256"
    [[ $(find . -name '*.frm' | wc -l) -eq 9 ]]
else
    for file in profile-cylinder-14.delta menu-turn.spans discovery-giga.ink; do test -s "$file"; done
fi
