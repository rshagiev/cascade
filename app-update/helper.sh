#!/bin/bash
# Build-only. Produces a standalone native helper, no target Go installation.
set -euo pipefail
cd "$(dirname "$0")"
: "${CASCADE_UPDATE_REPO:=rshagiev/cascade-router-releases}" "${CASCADE_UPDATE_PIN:?base64 public key}"
[[ $CASCADE_UPDATE_REPO =~ ^[a-zA-Z0-9][a-zA-Z0-9-]*/[a-zA-Z0-9][a-zA-Z0-9_.-]*$ ]]
[[ $CASCADE_UPDATE_PIN =~ ^[a-zA-Z0-9+/]{43}=$ ]]
[[ $1 =~ ^(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})\.(0|[1-9][0-9]{0,5})$ ]]
case "$2/$3" in darwin/arm64|darwin/amd64|windows/amd64|linux/amd64|linux/arm64) ;; *) exit 2;; esac
[[ $4 = /* && ! -e $4 ]]
lib=cascade.local/update/engine
flags="-s -w -X $lib.Version=$1 -X $lib.Repo=$CASCADE_UPDATE_REPO -X $lib.Pin=$CASCADE_UPDATE_PIN"
if [[ $2 == windows ]]; then flags="$flags -H=windowsgui"; fi
CGO_ENABLED=0 GOOS=$2 GOARCH=$3 go build -trimpath -buildvcs=false -ldflags "$flags" -o "$4" .
