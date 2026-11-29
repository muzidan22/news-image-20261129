"""Hand the finished 29 November 2026 front page to the harness.

The page is complete and lives at assets/entry.png: a single square
newspaper front page that sums up Sunday 29 November 2026 in
thirty-seven stories, every one checked against a live source for that
day. Nothing here draws anything and nothing reaches the network. The
job of this script is only to carry that finished file into the folder
the harness looks in, after proving the file is the right page, whole
and unaltered.
"""

import hashlib
import os
import struct
import sys
from pathlib import Path

SIDE = 1024
LIMIT = 1024 * 1024
MAGIC = b"\x89PNG\r\n\x1a\n"
WANT_MD5 = "6ee98294c6b3fb05d88c8954995e39c7"
TAIL = b"\x00\x00\x00\x00IEND\xaeB`\x82"


def die(message):
    print("entry delivery failed: " + message, file=sys.stderr)
    return 1


def header(path):
    """(width, height, bit depth, colour type) from the IHDR chunk.

    Returns None when the file is not a PNG or has no readable IHDR.
    """
    with path.open("rb") as handle:
        head = handle.read(29)
    if len(head) < 29 or head[:8] != MAGIC:
        return None
    if head[12:16] != b"IHDR":
        return None
    width, height, depth, colour = struct.unpack(">IIBB", head[16:26])
    return width, height, depth, colour


def digest(path):
    """Hex md5 of the whole file, streamed in blocks."""
    found = hashlib.md5()
    with path.open("rb") as handle:
        while True:
            block = handle.read(65536)
            if not block:
                break
            found.update(block)
    return found.hexdigest()


def tail_ok(path):
    """Whether the file ends with a complete IEND chunk."""
    with path.open("rb") as handle:
        handle.seek(-12, 2)
        return handle.read(12) == TAIL


def validate(path, label, expect_md5):
    """Return an error string, or None when the file is the right page."""
    if not path.is_file():
        return label + " is missing"
    if path.stat().st_size > LIMIT:
        return label + " is bigger than 1 MiB"
    info = header(path)
    if info is None:
        return label + " is not a readable PNG"
    width, height, depth, colour = info
    if (width, height) != (SIDE, SIDE):
        return label + " is not 1024x1024"
    if depth != 8 or colour not in (2, 6):
        return label + " is not an 8-bit RGB or RGBA PNG"
    if expect_md5 is not None and digest(path) != expect_md5:
        return label + " is not the v1 front page"
    if not tail_ok(path):
        return label + " is truncated: its IEND chunk is missing"
    return None


def main():
    here = Path(__file__).resolve().parent
    source = here / "assets" / "entry.png"
    problem = validate(source, "assets/entry.png", WANT_MD5)
    if problem is not None:
        return die(problem)

    out_dir = Path(os.environ.get("MAKEFUN_OUTPUT_DIR", "/output"))
    out_dir.mkdir(parents=True, exist_ok=True)
    target = out_dir / "entry.png"
    target.write_bytes(source.read_bytes())

    problem = validate(target, "output entry.png", WANT_MD5)
    if problem is not None:
        return die(problem)
    if target.stat().st_size != source.stat().st_size:
        return die("output entry.png has the wrong byte size")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
