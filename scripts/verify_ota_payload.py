#!/usr/bin/env python3
"""Verifica 100% das operacoes de dados (data_sha256_hash) no payload.bin de um OTA ZIP.
Sem dependencias externas (decoder protobuf wire-format puro em Python 3)."""
import hashlib
import struct
import sys
import zipfile


def read_varint(buf, pos):
    val = 0
    shift = 0
    while True:
        b = buf[pos]
        pos += 1
        val |= (b & 0x7F) << shift
        if not (b & 0x80):
            return val, pos
        shift += 7


def iter_fields(buf):
    pos = 0
    end = len(buf)
    while pos < end:
        tag, pos = read_varint(buf, pos)
        field_num = tag >> 3
        wire_type = tag & 7
        if wire_type == 0:
            val, pos = read_varint(buf, pos)
            yield field_num, wire_type, val
        elif wire_type == 1:
            yield field_num, wire_type, buf[pos:pos + 8]
            pos += 8
        elif wire_type == 2:
            ln, pos = read_varint(buf, pos)
            yield field_num, wire_type, buf[pos:pos + ln]
            pos += ln
        elif wire_type == 5:
            yield field_num, wire_type, buf[pos:pos + 4]
            pos += 4
        else:
            raise ValueError(f"Unsupported wire type {wire_type}")


def parse_operation(buf):
    op_type = 0
    data_offset = 0
    data_length = 0
    data_sha256 = b""
    for fnum, wt, val in iter_fields(buf):
        if fnum == 1 and wt == 0:
            op_type = val
        elif fnum == 2 and wt == 0:
            data_offset = val
        elif fnum == 3 and wt == 0:
            data_length = val
        elif fnum == 8 and wt == 2:
            data_sha256 = val
    return op_type, data_offset, data_length, data_sha256


def parse_partition(buf):
    name = ""
    ops = []
    for fnum, wt, val in iter_fields(buf):
        if fnum == 1 and wt == 2:
            name = val.decode("utf-8", errors="replace")
        elif fnum == 8 and wt == 2:
            ops.append(parse_operation(val))
    return name, ops


def main():
    if len(sys.argv) < 2:
        print("Uso: verify_ota_payload.py <ota.zip>")
        sys.exit(2)

    zip_path = sys.argv[1]
    with zipfile.ZipFile(zip_path, "r") as zf:
        with zf.open("payload.bin", "r") as pf:
            hdr = pf.read(24)
            magic, ver, manifest_len, meta_sig_len = struct.unpack(">4sQQI", hdr)
            if magic != b"CrAU":
                print(f"ERRO: magic invalido: {magic!r}")
                sys.exit(1)
            manifest_bytes = pf.read(manifest_len)
            _meta_sig = pf.read(meta_sig_len)
            data_offset_base = 24 + manifest_len + meta_sig_len

            partitions = []
            for fnum, wt, val in iter_fields(manifest_bytes):
                if fnum == 13 and wt == 2:
                    partitions.append(parse_partition(val))

            tot = 0
            bad = 0
            for pname, ops in partitions:
                pbad = 0
                for idx, (op_type, off, ln, expected_hash) in enumerate(ops):
                    tot += 1
                    if ln > 0 and expected_hash:
                        pf.seek(data_offset_base + off)
                        h = hashlib.sha256(pf.read(ln)).digest()
                        if h != expected_hash:
                            bad += 1
                            pbad += 1
                            if bad <= 20:
                                print(
                                    f"BAD {pname} op#{idx} off={off} len={ln} type={op_type} "
                                    f"exp={expected_hash.hex()[:16]} got={h.hex()[:16]}"
                                )
                print(f"Partition {pname:12s}: ops={len(ops):4d}, bad={pbad}")
            print(f"TOTAL ops={tot}, BAD={bad}")
            if bad > 0:
                sys.exit(1)
            print("OK: 100% das operacoes do payload.bin verificadas com sucesso!")


if __name__ == "__main__":
    main()
