#!/usr/bin/env python3
"""Tiny Robot Coffee Buddy Art Jam entry.

Copies the bundled artwork (entry.png, a 1024x1024 PNG of a tiny robot
buddy holding a steaming cup of coffee) to /output/entry.png, the path
the competition gate reads, and verifies the output is a whole, valid
PNG within the gate limits (<= 1 MiB, <= 1024x1024 px).

Run locally with:  python3 main.py
"""

import os
import shutil
import struct
import sys
import zlib
from pathlib import Path

SOURCE_NAME = "entry.png"
OUTPUT_PATH = Path("/output/entry.png")
MAX_BYTES = 1_048_576
MAX_SIDE = 1024
PNG_SIGNATURE = b"\x89PNG\r\n\x1a\n"


def read_png_size(data: bytes) -> tuple[int, int]:
    """Return (width, height) from a PNG's IHDR chunk, validating CRCs.

    Walks every chunk to the end of the file: a PNG that is truncated
    after its IHDR (no valid IEND chunk) is rejected, so a half-written
    image can never pass validation.
    """
    if len(data) < 8 or data[:8] != PNG_SIGNATURE:
        raise ValueError("not a PNG file (bad signature)")
    offset = 8
    size: tuple[int, int] | None = None
    while offset + 12 <= len(data):
        (length,) = struct.unpack(">I", data[offset:offset + 4])
        chunk_type = data[offset + 4:offset + 8]
        chunk_data = data[offset + 8:offset + 8 + length]
        if len(chunk_data) != length:
            raise ValueError("truncated PNG chunk")
        (stored_crc,) = struct.unpack(
            ">I", data[offset + 8 + length:offset + 12 + length]
        )
        actual_crc = zlib.crc32(chunk_type + chunk_data) & 0xFFFFFFFF
        if stored_crc != actual_crc:
            raise ValueError(f"PNG chunk {chunk_type!r} has a bad CRC")
        if chunk_type == b"IHDR":
            size = struct.unpack(">II", chunk_data[:8])
        if chunk_type == b"IEND":
            if size is None:
                raise ValueError("PNG has no IHDR chunk")
            return size
        offset += 12 + length
    raise ValueError("PNG has no IEND chunk (file is truncated)")


def main() -> int:
    here = Path(__file__).resolve().parent
    source = here / SOURCE_NAME

    if not source.is_file():
        print(f"error: bundled artwork not found: {source}", file=sys.stderr)
        return 1

    data = source.read_bytes()
    width, height = read_png_size(data)
    if len(data) > MAX_BYTES:
        print(
            f"error: {SOURCE_NAME} is {len(data)} bytes, over the "
            f"{MAX_BYTES} byte gate limit",
            file=sys.stderr,
        )
        return 1
    if width > MAX_SIDE or height > MAX_SIDE:
        print(
            f"error: {SOURCE_NAME} is {width}x{height}, over the "
            f"{MAX_SIDE}x{MAX_SIDE} gate limit",
            file=sys.stderr,
        )
        return 1

    OUTPUT_PATH.parent.mkdir(parents=True, exist_ok=True)
    shutil.copyfile(source, OUTPUT_PATH)
    os.chmod(OUTPUT_PATH, 0o644)

    # Read back the written file and verify it matches the source exactly.
    written = OUTPUT_PATH.read_bytes()
    if written != data:
        print("error: /output/entry.png differs from the source image",
              file=sys.stderr)
        return 1
    out_width, out_height = read_png_size(written)
    if (out_width, out_height) != (width, height):
        print("error: /output/entry.png dimensions changed after copy",
              file=sys.stderr)
        return 1

    print(f"wrote {OUTPUT_PATH} ({len(written)} bytes, "
          f"{out_width}x{out_height} PNG)")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
