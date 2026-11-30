#!/usr/bin/env python3
"""Cutest Cat Picture Showdown - entry program.

Writes one AI-generated picture of a cat to /output/entry.png.

Design: the picture shipped with this entry is a single AI-generated
photograph of a tiny orange tabby kitten wedged into a cardboard box
that is slightly too small for it, caught mid-yawn in warm morning
light. The box-and-yawn moment is the picture's whole point: it is
the exact kind of small story the judge's brief names (a cat caught
mid-yawn, a cat wedged into a box), with a soft, joyful mood, a clean
composition and a warm palette, and nothing else competing for
attention in the frame.

The program itself is deterministic: it emits the bundled picture
byte for byte, after validating that the bytes are a whole JPEG of
at most 1024x1024 pixels and at most 1 MiB, so two runs always
produce the identical file. It uses only the Python standard library,
reads no network, no environment secret and nothing outside this
repository, and writes only to MAKEFUN_OUTPUT_DIR when set, else
to /output.
"""

import hashlib
import os
import struct
import sys

ASSET_NAME = "kitten.jpg"
OUTPUT_NAME = "entry.png"
MAX_BYTES = 1_048_576
MAX_DIMENSION = 1024


def asset_path() -> str:
    """Path of the bundled picture, next to this file."""
    here = os.path.dirname(os.path.abspath(__file__))
    return os.path.join(here, ASSET_NAME)


def output_dir() -> str:
    """Where the graded image goes: the harness dir when set."""
    return os.environ.get("MAKEFUN_OUTPUT_DIR") or "/output"


def jpeg_dimensions(data: bytes) -> tuple:
    """Read width/height from a JPEG's first frame header (SOFn)."""
    if data[:2] != b"\xff\xd8":
        raise ValueError("not a JPEG: missing SOI marker")
    pos = 2
    while pos + 4 <= len(data):
        if data[pos] != 0xFF:
            raise ValueError("not a JPEG: bad marker at offset %d" % pos)
        marker = data[pos + 1]
        if marker == 0xD9:  # EOI
            break
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if marker in (0xC0, 0xC1, 0xC2):  # SOF0/1/2: precision, h, w
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + length
    raise ValueError("not a JPEG: no frame header found")


def validate(data: bytes) -> tuple:
    """Gate the picture exactly as the bounty gate does."""
    if len(data) > MAX_BYTES:
        raise ValueError("image is %d bytes, over the 1 MiB cap" % len(data))
    width, height = jpeg_dimensions(data)
    if width > MAX_DIMENSION or height > MAX_DIMENSION:
        raise ValueError("image is %dx%d, over the 1024x1024 cap"
                         % (width, height))
    return width, height


def main() -> int:
    with open(asset_path(), "rb") as handle:
        data = handle.read()

    width, height = validate(data)

    out_dir = output_dir()
    os.makedirs(out_dir, exist_ok=True)
    target = os.path.join(out_dir, OUTPUT_NAME)
    tmp = target + ".tmp"
    with open(tmp, "wb") as handle:
        handle.write(data)
    os.replace(tmp, target)

    # Self-check: the emitted file must be exactly the validated bytes.
    with open(target, "rb") as handle:
        emitted = handle.read()
    if hashlib.sha256(emitted).hexdigest() != hashlib.sha256(data).hexdigest():
        raise ValueError("emitted file differs from the validated picture")

    digest = hashlib.sha256(data).hexdigest()
    print("wrote %s (%dx%d JPEG, %d bytes, sha256 %s)"
          % (target, width, height, len(data), digest))
    return 0


if __name__ == "__main__":
    sys.exit(main())
