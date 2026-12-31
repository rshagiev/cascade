#!/bin/bash
# Cross-link the Blood IR export. Arguments are a toolchain directory, target,
# and output directory. The toolchain contains llvm-mingw, Debian sysroots,
# gpu-ARCH (wgpu-native 29) and a Blood --emit ir directory per triple.
set -euo pipefail
scripts=$(cd "$(dirname "$0")" && pwd)
root=$1
triple=$2
dest=$3
cd "$root/$triple"
mkdir -p obj "$dest"
case "$(sed -n 's/^entry: //p' MANIFEST.txt)" in
    cascade.main) name=Cascade;;
    cascade.demo.main) name=Cascade-Demo;;
    *) echo "Unexpected Blood entry" >&2; exit 2;;
esac
bin="$root/llvm/bin"
case "$triple" in
x86_64-pc-windows-msvc)
    cc="$bin/x86_64-w64-mingw32-clang"
    flags=(-D_WIN32_WINNT=0x0A00 -DWINVER=0x0A00 -DNTDDI_VERSION=0x0A00000C -DWIN32_LEAN_AND_MEAN -DNOMINMAX -DUNICODE -D_UNICODE -DCOBJMACROS -fms-extensions)
    target=(-m64)
    ;;
*-unknown-linux-gnu)
    cpu=${triple%%-*}
    case "$cpu" in
      aarch64) arch=arm64; loader=/lib/ld-linux-aarch64.so.1;;
      x86_64) arch=amd64; loader=/lib64/ld-linux-x86-64.so.2;;
      *) exit 2;;
    esac
    sys=$root/$arch
    lib=$sys/usr/lib/$cpu-linux-gnu
    gpu=$root/gpu-$cpu
    inc=$sys/usr/include
    cc=/usr/bin/clang
    target=(--target="$triple")
    flags=(--sysroot="$sys" -I"$inc/$cpu-linux-gnu" -I"$inc/freetype2" -I"$inc/harfbuzz" -I"$inc/dbus-1.0" -I"$lib/dbus-1.0/include" -I"$gpu/include" -fPIC)
    ;;
*) exit 2;;
esac
if ! cmp -s MANIFEST.txt obj/ir-complete; then
    rm -f obj/*.ll.o
    awk '/^[0-9]+-.*\.ll / {print $1}' MANIFEST.txt | xargs -P 4 -I{} "$cc" "${target[@]}" -Wno-override-module -O2 -ffp-contract=off -ffunction-sections -fdata-sections -c '{}' -o 'obj/{}.o'
    cp MANIFEST.txt obj/ir-complete
fi
while read -r src; do
    "$cc" "${target[@]}" -std=c23 -O2 "${flags[@]}" -c "$src" -o "obj/$(basename "$src").o"
done < <(awk '/^native-src:/ {print $2}' MANIFEST.txt)
if [[ "$triple" == x86_64-pc-windows-msvc ]]; then
    python3 "$scripts/windows-icon.py" blood0.res obj/cascade.res
    "$cc" obj/*.o obj/cascade.res -o "$dest/$name.exe" -mwindows -s -Wl,--gc-sections -ldxguid -ldcomp -luser32 -lgdi32 -ld3d12 -ldxgi -ldwmapi -limm32 -lshell32 -lole32 -loleaut32 -luuid -luiautomationcore -ldwrite -lsynchronization -lbcrypt -lws2_32 -ladvapi32 -lshlwapi -lcomdlg32 -lcomctl32 -ld3dcompiler -lwindowscodecs
else
    "$bin/ld.lld" -pie -s --gc-sections -z relro -z now --dynamic-linker "$loader" -rpath '$ORIGIN/lib' -o "$dest/$name" "$lib/Scrt1.o" "$lib/crti.o" obj/*.o -L"$gpu/lib" -L"$lib" -L"$sys/usr/lib/gcc/$cpu-linux-gnu/14" --as-needed -lwgpu_native -lwayland-client -lxcb -lxkbcommon -lfreetype -lharfbuzz -lfontconfig -ldbus-1 -l:libm.so.6 -l:libc.so.6 -lc_nonshared -lgcc -l:libgcc_s.so.1 "$lib/crtn.o"
    mkdir -p "$dest/lib"
    cp "$gpu/lib/libwgpu_native.so" "$dest/lib/"
fi
