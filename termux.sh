#!/data/data/com.termux/files/usr/bin/bash
set -eu
cd "$(dirname "$0")"
pkg install -y python
if ! command -v xmrig >/dev/null; then
    pkg install -y git cmake clang make libuv openssl
    work=$(mktemp -d)
    git clone --depth 1 --branch v6.26.0 https://github.com/xmrig/xmrig.git "$work/src"
    source ./android-build.sh
    fix_xmrig_android "$work/src"
    cmake -S "$work/src" -B "$work/build" -DWITH_HWLOC=OFF -DWITH_OPENCL=OFF -DWITH_CUDA=OFF -DWITH_MSR=OFF -DCMAKE_BUILD_TYPE=Release
    cmake --build "$work/build" -j2
    install -m755 "$work/build/xmrig" "$PREFIX/bin/xmrig"
    rm -rf "$work"
fi
cp Lumbre.pyz "$HOME/Lumbre.pyz" || test Lumbre.pyz -ef "$HOME/Lumbre.pyz"
python "$HOME/Lumbre.pyz"
