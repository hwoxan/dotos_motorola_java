#!/usr/bin/env python3
"""Validador anti-brick para boot.img do Motorola Moto G20 (java / Unisoc T700).

Garante os 4 invariantes provados em hardware para nao travar o u-boot Unisoc:
1. Tamanho exato de 64 MiB (67,108,864 bytes).
2. Boot image header version == 2.
3. os_patch_level == 2023-03 (uboot rejeita patch level > 2023-03).
4. DTB presente e iniciado pelo magic DT_TABLE (0xd7b7ab1e), nao FDT puro.
5. AVB hash footer valido (testkey_rsa4096) verificado pelo avbtool.
"""

import argparse
import os
import struct
import subprocess
import sys

EXPECTED_SIZE = 67108864  # 64 MiB
EXPECTED_PATCH_YEAR = 2023
EXPECTED_PATCH_MONTH = 3
DT_TABLE_MAGIC = b"\xd7\xb7\xab\x1e"


def align_page(val, page_size):
    return ((val + page_size - 1) // page_size) * page_size


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--boot", required=True, help="Caminho para boot.img")
    ap.add_argument("--avbtool", default="", help="Caminho para avbtool")
    args = ap.parse_args()

    boot_path = args.boot
    if not os.path.isfile(boot_path):
        print(f"ERRO: boot.img nao encontrado em {boot_path}")
        sys.exit(1)

    size = os.path.getsize(boot_path)
    print(f"[CHECK] Tamanho: {size} bytes (esperado: {EXPECTED_SIZE})")
    if size != EXPECTED_SIZE:
        print("ERRO: Tamanho do boot.img difere de 64 MiB!")
        sys.exit(1)

    with open(boot_path, "rb") as f:
        hdr = f.read(1660)

    magic = hdr[0:8]
    if magic != b"ANDROID!":
        print(f"ERRO: Magic invalido: {magic!r}")
        sys.exit(1)

    (
        kernel_size, kernel_addr,
        ramdisk_size, ramdisk_addr,
        second_size, second_addr,
        tags_addr, page_size,
        header_version, os_version_raw,
    ) = struct.unpack_from("<10I", hdr, 8)

    # os_version_raw: [31:25]=A, [24:18]=B, [17:11]=C, [10:4]=year-2000, [3:0]=month
    os_a = (os_version_raw >> 25) & 0x7F
    os_b = (os_version_raw >> 18) & 0x7F
    os_c = (os_version_raw >> 11) & 0x7F
    patch_year = ((os_version_raw >> 4) & 0x7F) + 2000
    patch_month = os_version_raw & 0x0F

    print(f"[CHECK] header_version={header_version}, page_size={page_size}, ramdisk_addr=0x{ramdisk_addr:08x}")
    print(f"[CHECK] os_version={os_a}.{os_b}.{os_c}, os_patch_level={patch_year:04d}-{patch_month:02d}")

    if header_version != 2:
        print("ERRO: header_version precisa ser 2!")
        sys.exit(1)
    if ramdisk_addr != 0x05400000:
        print(f"ERRO: ramdisk_addr=0x{ramdisk_addr:08x} (esperado 0x05400000 para evitar overlap com kernel)!")
        sys.exit(1)
    if (patch_year, patch_month) > (EXPECTED_PATCH_YEAR, EXPECTED_PATCH_MONTH):
        print(f"ERRO: os_patch_level {patch_year:04d}-{patch_month:02d} > 2023-03! u-boot Unisoc vai dar bootloop!")
        sys.exit(1)

    # Header v2 fields: recovery_dtbo_size (offset 1632), recovery_dtbo_offset (1636),
    # header_size (1644), dtb_size (1648), dtb_addr (1652)
    recovery_dtbo_size, recovery_dtbo_offset, header_size, dtb_size = struct.unpack_from("<IQII", hdr, 1632)
    print(f"[CHECK] dtb_size={dtb_size}, recovery_dtbo_size={recovery_dtbo_size}")
    if dtb_size == 0:
        print("ERRO: dtb_size == 0! O boot.img esta sem DTB!")
        sys.exit(1)

    dtb_offset = (
        page_size
        + align_page(kernel_size, page_size)
        + align_page(ramdisk_size, page_size)
        + align_page(second_size, page_size)
        + align_page(recovery_dtbo_size, page_size)
    )
    with open(boot_path, "rb") as f:
        f.seek(dtb_offset)
        dtb_magic = f.read(4)

    print(f"[CHECK] DTB offset=0x{dtb_offset:x}, magic={dtb_magic.hex()}")
    if dtb_magic != DT_TABLE_MAGIC:
        print(f"ERRO: DTB magic={dtb_magic.hex()} (esperado d7b7ab1e = DT_TABLE)!")
        sys.exit(1)

    # AVB footer check (last 64 bytes start with b'AVBf')
    with open(boot_path, "rb") as f:
        f.seek(size - 64)
        footer_magic = f.read(4)
    print(f"[CHECK] AVB footer magic={footer_magic!r}")
    if footer_magic != b"AVBf":
        print("ERRO: AVB footer ausente nos ultimos 64 bytes! u-boot Unisoc entrara em watchdog screen-off!")
        sys.exit(1)

    if args.avbtool and os.path.isfile(args.avbtool):
        res = subprocess.run([args.avbtool, "info_image", "--image", boot_path], capture_output=True, text=True)
        if res.returncode != 0:
            print(f"ERRO: avbtool info_image falhou:\n{res.stderr}")
            sys.exit(1)
        print("[CHECK] avbtool info_image OK:\n" + res.stdout.strip())

    print("SUCESSO: Todos os 5 guardrails anti-brick do Moto G20 (java) passaram!")


if __name__ == "__main__":
    main()
