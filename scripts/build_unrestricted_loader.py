#!/usr/bin/env python3
"""
Build a RAM-only unrestricted RK3566 Loader (rk356x_loader_unrestricted.bin)
for momoBOOK (RK3566) by patching the 32 MiB read limit in rk356x_usbplug_v1.17.bin
and packing it into RKBOOT format.

Requires from rockchip-linux/rkbin:
  - rk3566_ddr_1056MHz_v1.26.bin
  - rk356x_usbplug_v1.17.bin
"""
import argparse
import os
import struct


def rk_crc32(data: bytes) -> int:
    crc = 0
    for b in data:
        crc ^= b << 24
        for _ in range(8):
            if crc & 0x80000000:
                crc = ((crc << 1) ^ 0x04C10DB7) & 0xFFFFFFFF
            else:
                crc = (crc << 1) & 0xFFFFFFFF
    return crc


def make_entry(entry_size: int, etype: int, name: str, offset: int, size: int, delay: int) -> bytes:
    name_u16 = name.encode("utf-16le")[:40].ljust(40, b"\x00")
    entry = struct.pack("<BI40sIII", entry_size, etype, name_u16, offset, size, delay)
    assert len(entry) == 57
    return entry


def main() -> None:
    parser = argparse.ArgumentParser(description="Build unrestricted RK3566 RAM-only loader.")
    parser.add_argument("--ddr", default="rk3566_ddr_1056MHz_v1.26.bin", help="Path to 471 DDR init binary")
    parser.add_argument("--usbplug", default="rk356x_usbplug_v1.17.bin", help="Path to 472 usbplug binary")
    parser.add_argument("--out", default="rk356x_loader_unrestricted.bin", help="Output loader path")
    args = parser.parse_args()

    with open(args.ddr, "rb") as f:
        ddr = f.read()
    with open(args.usbplug, "rb") as f:
        usb = bytearray(f.read())

    # Patch Rockchip usbplug Read Secure Mode branches to AArch64 NOP (1f 20 03 d5)
    assert usb[0xA0A4:0xA0A8] == bytes.fromhex("42020054"), f"Unexpected bytes at 0xa0a4: {usb[0xA0A4:0xA0A8].hex()}"
    assert usb[0xA1A4:0xA1A8] == bytes.fromhex("820B0054"), f"Unexpected bytes at 0xa1a4: {usb[0xA1A4:0xA1A8].hex()}"
    nop = bytes.fromhex("1f2003d5")
    usb[0xA0A4:0xA0A8] = nop
    usb[0xA1A4:0xA1A8] = nop

    head_size = 102
    entry_size = 57
    ddr_offset = head_size + 2 * entry_size
    usb_offset = ddr_offset + len(ddr)

    rel_time = struct.pack("<H5B", 2026, 12, 16, 0, 0, 0)
    header = struct.pack(
        "<IHII7sIBIBBIBBIBBB57s",
        0x544F4F42,  # 'BOOT'
        head_size,
        0x00000101,
        0x02000000,
        rel_time,
        0x33353638,  # 'RK3568' (RK3566/RK3568)
        1, head_size, entry_size,
        1, head_size + entry_size, entry_size,
        0, ddr_offset, entry_size,
        0,  # ucSignFlag
        1,  # ucRc4Flag = 1 (RC4 OFF)
        b"\x00" * 57,
    )
    assert len(header) == 102

    e471 = make_entry(entry_size, 1, os.path.basename(args.ddr), ddr_offset, len(ddr), 1)
    e472 = make_entry(entry_size, 2, os.path.basename(args.usbplug), usb_offset, len(usb), 0)

    blob = header + e471 + e472 + ddr + bytes(usb)
    crc = rk_crc32(blob)
    blob += struct.pack("<I", crc)

    with open(args.out, "wb") as f:
        f.write(blob)

    print(f"Built {args.out} ({len(blob)} bytes, CRC32={hex(crc)})")


if __name__ == "__main__":
    main()
