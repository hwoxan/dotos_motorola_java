#!/usr/bin/env bash
set -euo pipefail

# Aplica os 7 patches do Moto G20 (java) e o overlay de device tree sobre
# um workspace sincronizado da dotOS v5.2.1 (branch dot11).
#
# Uso:
#   ./apply_dotos_java_port.sh /caminho/para/dotos_src

DOT_ROOT="${1:-$(pwd)}"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PORT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"

if [ ! -f "$DOT_ROOT/build/envsetup.sh" ]; then
  echo "ERRO: '$DOT_ROOT' nao parece ser a raiz de uma arvore Android/dotOS."
  exit 1
fi

apply_patch() {
  local rel_repo="$1"
  local patch_file="$2"
  local repo_dir="$DOT_ROOT/$rel_repo"

  if [ ! -d "$repo_dir" ]; then
    echo "ERRO: Repositorio nao encontrado: $repo_dir"
    exit 1
  fi

  echo "==> Patching $rel_repo ($(basename "$patch_file"))"
  if git -C "$repo_dir" apply --reverse --check "$patch_file" 2>/dev/null; then
    echo "    [SKIP] Ja aplicado."
    return 0
  fi

  if git -C "$repo_dir" apply --check "$patch_file" 2>/dev/null; then
    git -C "$repo_dir" apply --whitespace=nowarn "$patch_file"
    echo "    [OK] Aplicado limpo via git apply."
  else
    echo "    [WARN] git apply direto falhou; tentando com 3-way / fuzz via patch..."
    if patch -d "$repo_dir" -p1 --forward --dry-run --fuzz=3 < "$patch_file" >/dev/null 2>&1; then
      patch -d "$repo_dir" -p1 --forward --fuzz=3 < "$patch_file"
      echo "    [OK] Aplicado via patch --fuzz=3."
    else
      echo "    [ERRO] Falha ao aplicar $patch_file em $repo_dir!"
      patch -d "$repo_dir" -p1 --dry-run --fuzz=3 < "$patch_file" || true
      exit 1
    fi
  fi
}

apply_patch "build/make"              "$PORT_DIR/patches/01-build-make.patch"
apply_patch "frameworks/av"           "$PORT_DIR/patches/02-frameworks-av.patch"
apply_patch "frameworks/opt/net/wifi" "$PORT_DIR/patches/03-frameworks-opt-net-wifi.patch"
apply_patch "hardware/interfaces"     "$PORT_DIR/patches/04-hardware-interfaces.patch"
apply_patch "system/core"             "$PORT_DIR/patches/05-system-core.patch"
apply_patch "system/sepolicy"         "$PORT_DIR/patches/06-system-sepolicy.patch"
apply_patch "vendor/dot"              "$PORT_DIR/patches/07-vendor-dot.patch"
apply_patch "packages/apps/MotoActions" "$PORT_DIR/patches/08-motoactions-chopchop-proximity.patch"
apply_patch "packages/apps/Settings"    "$PORT_DIR/patches/09-settings-dev-options-summary.patch"

echo "==> Instalando device_overlay em device/motorola/java"
DEV_DIR="$DOT_ROOT/device/motorola/java"
cp -f "$PORT_DIR/device_overlay/dot_java.mk"       "$DEV_DIR/dot_java.mk"
cp -f "$PORT_DIR/device_overlay/AndroidProducts.mk" "$DEV_DIR/AndroidProducts.mk"
cp -f "$PORT_DIR/device_overlay/vendorsetup.sh"     "$DEV_DIR/vendorsetup.sh"
chmod +x "$DEV_DIR/vendorsetup.sh"

echo "==> Ajustando device/motorola/java/BoardConfig.mk para dotOS v5.2.1"
python3 - "$DEV_DIR/BoardConfig.mk" <<'PYEOF'
import re, sys

path = sys.argv[1]
with open(path, "r", encoding="utf-8") as f:
    text = f.read()

MARKER = "# [DOTOS-JAVA-PORT-OVERRIDES]"
if MARKER in text:
    print("    [SKIP] Overrides de BoardConfig.mk ja presentes.")
    sys.exit(0)

# 1. Redimensionamento seguro das particoes dinamicas para dotOS Vanilla + folga MindTheGapps
#    super = 5200 MiB (5452595200 B)
#    system 1536 + system_ext 512 + vendor 1152 + product 1024 = 4224 MiB (4429185024 B)
replacements = [
    ("BOARD_MOTOROLA_DYNAMIC_PARTITIONS_SIZE := 3892314112", "BOARD_MOTOROLA_DYNAMIC_PARTITIONS_SIZE := 4429185024"),
    ("BOARD_SYSTEMIMAGE_PARTITION_SIZE := 1207959552",       "BOARD_SYSTEMIMAGE_PARTITION_SIZE := 1610612736"),
    ("BOARD_PRODUCTIMAGE_PARTITION_SIZE := 939524096",       "BOARD_PRODUCTIMAGE_PARTITION_SIZE := 1073741824"),
]
for old, new in replacements:
    if old in text:
        text = text.replace(old, new, 1)

# 2. Ajuste de DPI (Densidade) para Material 3 - Moto G20 (720x1600)
# Revertido para densidade padrao (280)
if "TARGET_SCREEN_DENSITY" in text:
    text = re.sub(r"TARGET_SCREEN_DENSITY\s*:=.*", "TARGET_SCREEN_DENSITY := 280", text)
else:
    text += "\nTARGET_SCREEN_DENSITY := 280\n"

# Nota: PRODUCT_PROPERTY_OVERRIDES deve ir em dot_java.mk (produto), nunca em BoardConfig.mk.
# Propriedade ro.vendor.qti.am.resourcemanager.enable removida (exclusiva de Qualcomm, invalida no Unisoc T700).

# 2. Garantir TARGET_KERNEL_HEADERS e BOARD_PREBUILT_DTBIMAGE_DIR (BoardConfigKernel.mk da dotOS
#    zera TARGET_KERNEL_SOURCE quando TARGET_PREBUILT_KERNEL esta definido)
append_block = """

# [DOTOS-JAVA-PORT-OVERRIDES]
# dotOS BoardConfigKernel.mk limpa TARGET_KERNEL_SOURCE quando TARGET_PREBUILT_KERNEL
# esta ativo; mantemos TARGET_KERNEL_HEADERS explicito para generated_kernel_headers
# e empacotamos o dt_table prebuilt (magic d7b7ab1e) exigido pelo u-boot Unisoc.
TARGET_KERNEL_HEADERS := kernel/motorola/java
BOARD_PREBUILT_DTBIMAGE_DIR := $(DEVICE_PATH)/prebuilt/kernel/dtbimg
"""

text = text.rstrip() + append_block
with open(path, "w", encoding="utf-8", newline="\n") as f:
    f.write(text)
print("    [OK] BoardConfig.mk atualizado.")
PYEOF

echo "==> Removendo avb=socko/odmko e avb_keys dos fstabs (evita falha libfs_avb no slot B)"
python3 - "$DOT_ROOT" <<'PYEOF'
import glob, os, re, sys
root = sys.argv[1]
for pat in [
    os.path.join(root, "device/motorola/java/rootdir/etc/fstab.*"),
    os.path.join(root, "vendor/motorola/java/proprietary/vendor/etc/fstab.*"),
]:
    for path in sorted(glob.glob(pat)):
        orig = open(path, encoding="utf-8", errors="replace").read()
        mod = re.sub(r",avb_keys=[^,\s]+", "", orig)
        mod = mod.replace(",avb=socko", "").replace(",avb=odmko", "")
        if mod != orig:
            open(path, "w", encoding="utf-8", newline="\n").write(mod)
            print("    [OK] Patched fstab:", os.path.relpath(path, root))

# zRAM 2GB (somente em fstab.ums512* / fstab.p352; usar lz4 por compatibilidade garantida no kernel 4.14 Unisoc)
for pat in [
    os.path.join(root, "device/motorola/java/rootdir/etc/fstab.ums512*"),
    os.path.join(root, "device/motorola/java/rootdir/etc/fstab.p352"),
]:
    for path in sorted(glob.glob(pat)):
        content = open(path, encoding="utf-8", errors="replace").read()
        if "zramsize" not in content and "recovery" not in os.path.basename(path):
            zram_line = "/dev/block/zram0  none  swap  defaults  zramsize=2147483648,zram_algo=lz4\n"
            open(path, "a", encoding="utf-8", newline="\n").write(zram_line)
            print("    [OK] zRAM 2GB (lz4) adicionada ao fstab:", os.path.relpath(path, root))
PYEOF

echo "==> Aplicando controles 60Hz/Adaptativo/90Hz + Quick Settings RefreshRateTile"
python3 "$SCRIPT_DIR/apply_refresh_rate_tile.py" "$DOT_ROOT"

echo "==> Aplicando fix PROXIMITY_SCREEN_OFF_WAKE_LOCK (DisplayPowerController)"
python3 "$SCRIPT_DIR/apply_proximity_wakelock_fix.py" "$DOT_ROOT"

echo "==> Port dotOS v5.2.1 (java) aplicado com sucesso!"
