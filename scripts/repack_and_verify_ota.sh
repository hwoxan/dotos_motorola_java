#!/usr/bin/env bash
set -euo pipefail

cd /work/src
export LC_ALL=C
export _JAVA_OPTIONS="-Xmx4g -XX:+UseParallelGC"
export PATH="/work/src/out/host/linux-x86/bin:/work/src/out/soong/host/linux-x86/bin:/work/src/prebuilts/build-tools/path/linux-x86:/work/src/prebuilts/jdk/jdk11/linux-x86/bin:$PATH"
mkdir -p /work/tmp
export TMPDIR=/work/tmp

TF_DIR="/work/src/out/target/product/java/obj/PACKAGING/target_files_intermediates/dot_java-target_files-eng.builder"
TF_ZIP="${TF_DIR}.zip"
OUT_ZIP="/work/release/dotOS-R-v5.2.1-java-UNOFFICIAL-20261223-verified.zip"

for attempt in 1 2; do
  echo "==> [Tentativa $attempt] Gerando OTA ZIP a partir do target_files..."
  rm -f "$OUT_ZIP"
  /work/src/out/host/linux-x86/bin/ota_from_target_files \
    --verbose \
    --extracted_input_target_files "$TF_DIR" \
    --path /work/src/out/host/linux-x86 \
    -k build/make/target/product/security/testkey \
    --backup=true \
    --output_metadata_path /work/src/out/target/product/java/ota_metadata \
    "$TF_ZIP" \
    "$OUT_ZIP"

  echo "==> [Tentativa $attempt] Validando 100% das operacoes do payload.bin..."
  if python3 /work/dotos_java_port/scripts/verify_ota_payload.py "$OUT_ZIP"; then
    echo "==> SUCESSO! OTA ZIP 100% verificado (0 operacoes corrompidas)."
    rm -f /work/release/dotOS-R-v5.2.1-java-UNOFFICIAL-20261223-1320.zip
    cd /work/release
    sha256sum boot.img dtbo.img "$(basename "$OUT_ZIP")" > SHA256SUMS.txt
    cat SHA256SUMS.txt
    exit 0
  else
    echo "==> AVISO: Detectado mismatch na tentativa $attempt, repetindo..."
  fi
done

echo "ERRO: Falhou validacao do payload.bin apos 2 tentativas."
exit 1
