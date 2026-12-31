#!/bin/bash
set -euo pipefail
header=$(dirname "$0")/linux.run.in
for cpu in x64 arm64; do
  arch=x86_64
  if [[ $cpu == arm64 ]]; then arch=aarch64; fi
  src="$1/Cascade-Linux-$cpu.tar.gz"
  dest="$2/Cascade-Linux-$cpu.run"
  hash=$(shasum -a 256 "$src" | cut -d' ' -f1)
  first=$(($(wc -l < "$header")+1))
  sed "s/@HASH@/$hash/g;s/@CPU@/$cpu/g;s/@ARCH@/$arch/g;s/@START@/$first/g" "$header" > "$dest"
  cat "$src" >> "$dest"
  chmod 755 "$dest"
done
