#!/usr/bin/env python3
"""news-image-20261203: validate front-page.png and copy it to the output.

Stdlib only. The entry image is a fixed asset produced for this competition;
this program checks it is a whole, well-formed PNG inside the competition
limits and then copies it byte-for-byte so both runs write identical bytes.
"""

import hashlib
import os
import struct
import sys
import zlib

SRC_NAME = "front-page.png"
OUT_NAME = "entry.png"
MAX_BYTES = 1048576
MAX_DIM = 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    sys.exit(1)


def check_png(data):
    if len(data) > MAX_BYTES:
        fail(f"image is {len(data)} bytes, over the {MAX_BYTES} byte limit")
    if data[:8] != PNG_MAGIC:
        fail("not a PNG file (bad magic bytes)")
    pos = 8
    seen_ihdr = False
    seen_iend = False
    width = height = None
    while pos < len(data):
        if pos + 8 > len(data):
            fail("truncated PNG chunk header")
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        end = pos + 12 + length
        if end > len(data):
            fail(f"truncated {ctype.decode('latin-1')} chunk")
        chunk = data[pos + 8:pos + 8 + length]
        crc_stored = struct.unpack(">I", data[end - 4:end])[0]
        crc_actual = zlib.crc32(chunk, zlib.crc32(ctype))
        if crc_actual != crc_stored:
            fail(f"bad CRC in {ctype.decode('latin-1')} chunk")
        if not seen_ihdr:
            if ctype != b"IHDR":
                fail("first chunk is not IHDR")
            seen_ihdr = True
            width, height = struct.unpack(">II", chunk[:8])
            if width > MAX_DIM or height > MAX_DIM:
                fail(f"image is {width}x{height}, over the {MAX_DIM}x{MAX_DIM} limit")
        if ctype == b"IEND":
            seen_iend = True
            if end != len(data):
                fail("trailing bytes after IEND")
            break
        pos = end
    if not seen_ihdr:
        fail("missing IHDR chunk")
    if not seen_iend:
        fail("missing IEND chunk")
    return width, height


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    src = os.path.join(here, SRC_NAME)
    with open(src, "rb") as f:
        data = f.read()
    width, height = check_png(data)
    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "out")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, OUT_NAME)
    with open(out_path, "wb") as f:
        f.write(data)
    digest = hashlib.sha256(data).hexdigest()
    print(f"wrote {out_path}: {width}x{height}, {len(data)} bytes, sha256 {digest}")


if __name__ == "__main__":
    main()
