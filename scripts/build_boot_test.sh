#!/usr/bin/env bash
set -euo pipefail
exec > /work/boot_test.log 2>&1

python3 - /work/src/kernel/motorola/java/kernel/module.c << 'PYEOF'
import re, sys
p = sys.argv[1]
s = open(p).read()
if "droidspaces: allow prebuilt stock modules" not in s:
    m = re.search(r"static int check_version\([^)]*\)\s*\{", s)
    assert m, "check_version not found"
    idx = m.end()
    s = s[:idx] + "\n\treturn 1; /* droidspaces: allow prebuilt stock modules */\n" + s[idx:]
    open(p, "w").write(s)
    print("PATCHED module.c OK")
else:
    print("ALREADY PATCHED")
PYEOF

cd /work/src/kernel/motorola/java
export PATH="/work/src/prebuilts/clang/host/linux-x86/clang-r383902/bin:/work/src/prebuilts/gcc/linux-x86/aarch64/aarch64-linux-android-4.9/bin:$PATH"
export ARCH=arm64
export SUBARCH=arm64
make -j"$(nproc)" O=/work/kernel_out CC=clang LD=ld.lld AR=llvm-ar NM=llvm-nm OBJCOPY=llvm-objcopy OBJDUMP=llvm-objdump STRIP=llvm-strip CLANG_TRIPLE=aarch64-linux-gnu- CROSS_COMPILE=aarch64-linux-android- LOCALVERSION= Image
cp -f /work/kernel_out/arch/arm64/boot/Image /work/src/device/motorola/java/prebuilt/kernel/Image

cd /work/src
export USE_CCACHE=1
export CCACHE_EXEC="$(command -v ccache)"
export CCACHE_DIR=/work/ccache
export LC_ALL=C
set +u
source build/envsetup.sh
lunch dot_java-userdebug
m -j"$(nproc)" bootimage
set -u

python3 /work/dotos_java_port/scripts/verify_bootimg.py \
  --boot /work/src/out/target/product/java/boot.img \
  --avbtool /work/src/out/host/linux-x86/bin/avbtool
cp -f /work/src/out/target/product/java/boot.img /work/release/boot-droidspaces-test.img
echo "BOOT_TEST_DONE"
