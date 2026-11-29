"""Deliver the finished Sunday 29 November 2026 front page to the harness.

The front page is already drawn and stored at assets/entry.png: one
square newspaper page that covers the whole of Sunday 29 November 2026
in thirty seven stories checked against live sources. Three large drawn
stories lead the page, ten smaller drawn stories follow them, and
twenty four short briefs fill the lower half beside a dotted world map.
This program draws nothing and reaches no network; it only hands the
finished file to the folder the harness reads, and it checks the file
first so a wrong or damaged image can never slip through as the entry.
"""

import hashlib
import os
import struct
import sys
from pathlib import Path

EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
MAX_BYTES = 1024 * 1024
PNG_MAGIC = b"\x89PNG\r\n\x1a\n"
# md5 of the v1 front page. If assets/entry.png is ever swapped for a
# different version by mistake, the run stops here instead of handing
# the wrong page to the harness.
EXPECTED_MD5 = "6ee98294c6b3fb05d88c8954995e39c7"
IEND_TAIL = b"\x00\x00\x00\x00IEND\xaeB`\x82"


def fail(message):
    print("main.py: " + message, file=sys.stderr)
    return 1


def png_header_ok(path):
    """True when the IHDR chunk names a 1024x1024, 8-bit, RGB/RGBA image."""
    with path.open("rb") as handle:
        head = handle.read(29)
    if len(head) < 29 or head[:8] != PNG_MAGIC:
        return False
    if head[12:16] != b"IHDR":
        return False
    width, height, depth, colour = struct.unpack(">IIBB", head[16:26])
    return (
        (width, height) == (EXPECTED_WIDTH, EXPECTED_HEIGHT)
        and depth == 8
        and colour in (2, 6)
    )


def png_dimensions(path):
    """Width and height from the PNG header, or None when not a PNG."""
    with path.open("rb") as handle:
        head = handle.read(33)
    if len(head) < 33 or head[:8] != PNG_MAGIC:
        return None
    return struct.unpack(">II", head[16:24])


def md5_of(path):
    """Hex md5 of a whole file, read in blocks."""
    digest = hashlib.md5()
    with path.open("rb") as handle:
        while True:
            block = handle.read(65536)
            if not block:
                break
            digest.update(block)
    return digest.hexdigest()


def has_iend_tail(path):
    """True when the last 12 bytes are a complete IEND chunk."""
    with path.open("rb") as handle:
        handle.seek(-12, 2)
        return handle.read(12) == IEND_TAIL


def main():
    here = Path(__file__).resolve().parent
    source = here / "assets" / "entry.png"
    if not source.is_file():
        return fail("assets/entry.png is missing")
    if source.stat().st_size > MAX_BYTES:
        return fail("assets/entry.png is bigger than 1 MiB")
    if png_dimensions(source) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        return fail("assets/entry.png is not a 1024x1024 PNG")
    if not png_header_ok(source):
        return fail("assets/entry.png has an unexpected IHDR (not 8-bit RGB/RGBA)")
    if md5_of(source) != EXPECTED_MD5:
        return fail("assets/entry.png is not the v1 front page")
    if not has_iend_tail(source):
        return fail("assets/entry.png is truncated: no IEND chunk")

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    data = source.read_bytes()
    target.write_bytes(data)

    if target.stat().st_size != source.stat().st_size:
        return fail("output entry.png has the wrong byte size")
    if png_dimensions(target) != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        return fail("output entry.png is not a 1024x1024 PNG")
    if not png_header_ok(target):
        return fail("output entry.png has an unexpected IHDR (not 8-bit RGB/RGBA)")
    if md5_of(target) != md5_of(source):
        return fail("output entry.png differs from assets/entry.png")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
