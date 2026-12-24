#!/usr/bin/env bash
set -euo pipefail
source "$(dirname "$0")/android-build.sh"
out="$PWD/app/src/main/jniLibs/arm64-v8a"
mkdir -p "$out"
tmp=$(mktemp -d)
trap 'rm -rf "$tmp"' EXIT
cd "$tmp"
export ANDROID_NDK_ROOT="${ANDROID_NDK_HOME:?Definí ANDROID_NDK_HOME}"
export PATH="$ANDROID_NDK_ROOT/toolchains/llvm/prebuilt/linux-x86_64/bin:$PATH"
deps="$tmp/deps"
flags=(-DCMAKE_TOOLCHAIN_FILE="$ANDROID_NDK_ROOT/build/cmake/android.toolchain.cmake"
 -DANDROID_ABI=arm64-v8a -DANDROID_PLATFORM=android-26 -DANDROID_STL=c++_static
 -DANDROID_SUPPORT_FLEXIBLE_PAGE_SIZES=ON -DCMAKE_BUILD_TYPE=Release)
git clone --depth 1 -b v1.51.0 https://github.com/libuv/libuv.git
cmake -S libuv -B uvbuild "${flags[@]}" -DLIBUV_BUILD_TESTS=OFF -DLIBUV_BUILD_SHARED=OFF
cmake --build uvbuild -j2 --target uv_a
mkdir -p "$deps/lib"
cp -r libuv/include "$deps/"
cp uvbuild/libuv.a "$deps/lib/"
git clone --depth 1 -b openssl-3.5.5 https://github.com/openssl/openssl.git
(cd openssl
 ./Configure android-arm64 -D__ANDROID_API__=26 no-shared no-tests no-module --prefix="$deps" --libdir=lib
 fix_openssl_android .
 make -s -j2 build_libs
 cp libssl.a libcrypto.a "$deps/lib/"
 cp -rL include/openssl "$deps/include/")
git clone --depth 1 -b v6.26.0 https://github.com/xmrig/xmrig.git
fix_xmrig_android xmrig
# Terminate the native worker if Android removes the parent process.
cat >> xmrig/src/xmrig.cpp <<'CPP'

#include <sys/prctl.h>
#include <signal.h>
#include <unistd.h>
__attribute__((constructor)) static void lumbre_guard() {
    if (prctl(PR_SET_PDEATHSIG, SIGKILL) || getppid() == 1) _exit(1);
}
CPP
cmake -S xmrig -B miner -G "Unix Makefiles" "${flags[@]}" -DWITH_HWLOC=OFF -DWITH_OPENCL=OFF -DWITH_CUDA=OFF \
 -DWITH_HTTP=OFF -DWITH_MSR=OFF -DWITH_TLS=ON -DXMRIG_DEPS="$deps" \
 -DUV_LIBRARY="$deps/lib/libuv.a" -DUV_INCLUDE_DIR="$deps/include" \
 -DOPENSSL_INCLUDE_DIR="$deps/include" -DOPENSSL_SSL_LIBRARY="$deps/lib/libssl.a" \
 -DOPENSSL_CRYPTO_LIBRARY="$deps/lib/libcrypto.a"
# Check the generated command before the expensive XMRig compilation.
if grep -E '(^|[[:space:]])-l(pthread|rt)([[:space:]]|$)' miner/CMakeFiles/xmrig.dir/link.txt; then
    echo "Enlace incompatible con Android" >&2
    exit 1
fi
cmake --build miner -j2
llvm-strip -o "$out/libxmrig.so" miner/xmrig
llvm-readelf -d "$out/libxmrig.so" | grep NEEDED
