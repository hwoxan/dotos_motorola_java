#!/usr/bin/env bash
set -euo pipefail

VARIANT="${1:-userdebug}"
JOBS="${JOBS:-$(nproc)}"

cd /work/src

export USE_CCACHE=1
export CCACHE_EXEC="$(command -v ccache)"
export CCACHE_DIR=/work/ccache
ccache -M 50G || true
export LC_ALL=C
export _JAVA_OPTIONS="${_JAVA_OPTIONS:--Xmx4g -XX:+UseParallelGC}"

echo "==> Iniciando build dotOS v5.2.1 Vanilla: lunch dot_java-${VARIANT} (-j${JOBS})"
set +u
source build/envsetup.sh
lunch "dot_java-${VARIANT}"
m -j"${JOBS}" bacon 2>&1 | tee /work/build.log
BUILD_RC=${PIPESTATUS[0]}
set -u

if [ "$BUILD_RC" -ne 0 ]; then
  echo "ERRO: mka bacon falhou com codigo $BUILD_RC"
  exit "$BUILD_RC"
fi

OUT_DIR="/work/src/out/target/product/java"
AVBTOOL="/work/src/out/host/linux-x86/bin/avbtool"

echo "==> Validando boot.img anti-brick..."
python3 /work/dotos_java_port/scripts/verify_bootimg.py \
  --boot "$OUT_DIR/boot.img" \
  --avbtool "$AVBTOOL"

RELEASE_DIR="/work/release"
mkdir -p "$RELEASE_DIR"
cp -f "$OUT_DIR/boot.img" "$RELEASE_DIR/boot.img"
cp -f "$OUT_DIR/dtbo.img" "$RELEASE_DIR/dtbo.img"
ROM_ZIP=$(ls -1t "$OUT_DIR"/dotOS-*.zip 2>/dev/null | head -n 1 || true)
if [ -n "$ROM_ZIP" ]; then
  TARGET_NAME="${OUT_NAME:-$(basename "$ROM_ZIP")}"
  cp -f "$ROM_ZIP" "$RELEASE_DIR/$TARGET_NAME"
fi

cd "$RELEASE_DIR"
sha256sum * > SHA256SUMS.txt
echo "============================================================"
echo " BUILD dotOS v5.2.1 CONCLUIDA E VALIDADA!"
cat SHA256SUMS.txt
echo "============================================================"
