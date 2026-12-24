#!/usr/bin/env bash
set -euo pipefail

git config --global url."https://gitlab.com/".insteadOf "http://gitlab.com/"

mkdir -p /work/src
cd /work/src

echo "==> [1/3] repo init (DotOS dot11, depth=1)"
repo init -u https://github.com/DotOS/manifest.git -b dot11 --git-lfs --depth=1

mkdir -p .repo/local_manifests
cp -f /work/dotos_java_port/local_manifests/dot_java.xml .repo/local_manifests/dot_java.xml

echo "==> [2/3] repo sync (dotOS v5.2.1 + Moto G20 java)"
repo sync -c -j8 --force-sync --no-clone-bundle --no-tags 2>&1 | tee /work/sync.log

echo "==> [3/3] Aplicando 7 patches + overlay do Moto G20 (java)"
/work/dotos_java_port/scripts/apply_dotos_java_port.sh /work/src 2>&1 | tee /work/patch.log

echo "==> SYNC + PATCH CONCLUIDOS COM SUCESSO!"
