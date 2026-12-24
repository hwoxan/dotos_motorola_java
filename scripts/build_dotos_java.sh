#!/usr/bin/env bash
set -euo pipefail

# Build ponta a ponta da dotOS v5.2.1 (dot11 / Android 11) Vanilla para Moto G20 (java).
#
# Variaveis opcionais:
#   BUILD_ROOT   Diretorio onde a arvore dotOS sera sincronizada (padrao: $HOME/dotos)
#   VARIANT      Variante lunch: userdebug (padrao), user ou eng
#   JOBS         Paralelismo de sync/compilacao (padrao: nproc)
#   SKIP_DEPS    Se =1, pula apt-get install
#   SKIP_SYNC    Se =1, pula repo init/sync (recompilacao incremental)

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
BUILD_ROOT="${BUILD_ROOT:-$HOME/dotos}"
VARIANT="${VARIANT:-userdebug}"
JOBS="${JOBS:-$(nproc)}"
SKIP_DEPS="${SKIP_DEPS:-0}"
SKIP_SYNC="${SKIP_SYNC:-0}"

echo "============================================================"
echo " dotOS v5.2.1 (dot11) Vanilla - Motorola Moto G20 (java)"
echo " BUILD_ROOT : $BUILD_ROOT"
echo " VARIANT    : dot_java-$VARIANT"
echo " JOBS       : $JOBS"
echo "============================================================"

# 0. Checagem de espaco em disco e RAM
mkdir -p "$BUILD_ROOT"
AVAIL_GB=$(df -BG "$BUILD_ROOT" | awk 'NR==2 {gsub("G","",$4); print $4}')
echo "==> Espaco disponivel em $BUILD_ROOT: ${AVAIL_GB} GB"
if [ "$SKIP_SYNC" != "1" ] && [ "$AVAIL_GB" -lt 220 ]; then
  echo "AVISO: Menos de 220 GB livres (${AVAIL_GB} GB). Build completa de Android 11 geralmente exige 250-300 GB."
fi

# 1. Dependencias Ubuntu/Debian
if [ "$SKIP_DEPS" != "1" ] && command -v apt-get >/dev/null 2>&1; then
  echo "==> Instalando dependencias de build..."
  sudo apt-get update
  sudo apt-get install -y \
    bc bison build-essential ccache cpio curl flex g++-multilib gcc-multilib \
    git git-lfs gnupg gperf imagemagick jq lib32ncurses5-dev lib32readline-dev \
    lib32z1-dev libc6-dev-i386 libelf-dev libgl1-mesa-dev liblz4-tool \
    libncurses5 libncurses5-dev libsdl1.2-dev libssl-dev libxml2 \
    libxml2-utils lzop patch pngcrush python-is-python3 python3 rsync \
    schedtool squashfs-tools unzip xsltproc zip zlib1g-dev
fi

# 2. Instalar repo se necessario
mkdir -p "$HOME/bin"
export PATH="$HOME/bin:$PATH"
if ! command -v repo >/dev/null 2>&1; then
  echo "==> Baixando git-repo..."
  curl -fsSL https://storage.googleapis.com/git-repo-downloads/repo -o "$HOME/bin/repo"
  chmod a+x "$HOME/bin/repo"
fi

# Garantir identidade git (exigida pelo repo init)
if ! git config --global user.name >/dev/null 2>&1; then
  git config --global user.name "hwoxan"
fi
if ! git config --global user.email >/dev/null 2>&1; then
  git config --global user.email "hwoxan@users.noreply.github.com"
fi
git config --global color.ui false

# 3. Repo init + local manifest + sync
cd "$BUILD_ROOT"
if [ "$SKIP_SYNC" != "1" ]; then
  echo "==> Inicializando manifest dotOS (branch dot11)..."
  repo init -u https://github.com/DotOS/manifest.git -b dot11 --git-lfs --depth=1

  mkdir -p .repo/local_manifests
  cp -f "$PORT_DIR/local_manifests/dot_java.xml" .repo/local_manifests/dot_java.xml

  echo "==> Sincronizando repositorios (pode levar 20-60 min dependendo do link)..."
  repo sync -c -j"$JOBS" --force-sync --no-clone-bundle --no-tags
fi

# 4. Aplicar os 7 patches e overlay do device tree
"$PORT_DIR/scripts/apply_dotos_java_port.sh" "$BUILD_ROOT"

# 5. Configurar ccache + ambiente de build
export USE_CCACHE=1
export CCACHE_EXEC="$(command -v ccache)"
export CCACHE_DIR="${CCACHE_DIR:-$BUILD_ROOT/.ccache}"
ccache -M 50G || true
export LC_ALL=C

echo "==> Iniciando compilacao: lunch dot_java-$VARIANT && mka bacon"
set +u
source build/envsetup.sh
lunch "dot_java-${VARIANT}"
m -j"$JOBS" bacon
set -u

# 6. Validacao anti-brick do boot.img e checksums dos artefatos finais
OUT_DIR="$BUILD_ROOT/out/target/product/java"
AVBTOOL="$BUILD_ROOT/out/host/linux-x86/bin/avbtool"
echo "==> Validando boot.img anti-brick..."
python3 "$PORT_DIR/scripts/verify_bootimg.py" \
  --boot "$OUT_DIR/boot.img" \
  --avbtool "$AVBTOOL"

RELEASE_DIR="$BUILD_ROOT/release_dotos_java"
mkdir -p "$RELEASE_DIR"
cp -f "$OUT_DIR/boot.img" "$RELEASE_DIR/boot.img"
cp -f "$OUT_DIR/dtbo.img" "$RELEASE_DIR/dtbo.img"
ROM_ZIP=$(ls -1t "$OUT_DIR"/dotOS-*.zip 2>/dev/null | head -n 1 || true)
if [ -n "$ROM_ZIP" ]; then
  cp -f "$ROM_ZIP" "$RELEASE_DIR/$(basename "$ROM_ZIP")"
fi

cd "$RELEASE_DIR"
sha256sum * > SHA256SUMS.txt
echo "============================================================"
echo " BUILD CONCLUIDA E VALIDADA! Artefatos em: $RELEASE_DIR"
cat SHA256SUMS.txt
echo "============================================================"
