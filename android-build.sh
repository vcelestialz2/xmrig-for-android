# Helpers for the pinned Android dependencies. Run before compiling them.
fix_xmrig_android() {
    local file="$1/CMakeLists.txt"
    # Android's libc already provides the pthread and realtime functions.
    # Match only XMRig's Android branch, preserving dl, log and other platforms.
    sed -i 's/set(EXTRA_LIBS pthread rt dl log)/set(EXTRA_LIBS dl log)/' "$file"
    grep -Fq 'set(EXTRA_LIBS dl log)' "$file" || {
        echo "No se encontró la configuración de enlace Android de XMRig" >&2
        return 1
    }
}

fix_openssl_android() {
    local file="$1/Makefile"
    # Configure needs the API to select the NDK wrapper. The wrapper then
    # supplies __ANDROID_API__ itself, so remove the redundant compiler flag.
    grep -Eq '^CC[[:space:]]*=[[:space:]]*(\$\(CROSS_COMPILE\))?([^ ]*/)?aarch64-linux-android26-clang([[:space:]]|$)' "$file" || {
        echo "OpenSSL no seleccionó Clang para Android ARM64 API 26" >&2
        return 1
    }
    sed -i 's/-D__ANDROID_API__=26\>//g' "$file"
}
