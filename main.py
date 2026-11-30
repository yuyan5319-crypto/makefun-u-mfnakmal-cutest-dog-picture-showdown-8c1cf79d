#!/usr/bin/env python3
"""Cutest Dog Picture Showdown — entry program.

Writes our AI-generated golden-retriever puppy portrait to
/output/entry.png, the one file the house judge compares.

The picture itself ships in this repository as assets/dog.jpg
(a 1024x1024 JPEG, 204,898 bytes, generated fresh for this entry).
This program only validates it against the competition gate
(whole JPEG, at most 1 MiB, at most 1024x1024 pixels) and copies
its bytes to the output path. Standard library only, no network,
no environment secrets, deterministic: the same bytes every run.
"""

import os
import struct
import sys

SOURCE = os.path.join(os.path.dirname(os.path.abspath(__file__)),
                      "assets", "dog.jpg")
OUTPUT = "/output/entry.png"

MAX_BYTES = 1_048_576
MAX_SIDE = 1024


def jpeg_dimensions(data):
    """Return (width, height) of a JPEG by scanning for its SOF marker."""
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise ValueError("not a JPEG: missing SOI marker")
    pos = 2
    while pos + 9 < len(data):
        if data[pos] != 0xFF:
            raise ValueError("corrupt JPEG marker at offset %d" % pos)
        marker = data[pos + 1]
        if marker in (0xD8, 0xD9) or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        size = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if size < 2:
            raise ValueError("corrupt JPEG segment size")
        if 0xC0 <= marker <= 0xCF and marker not in (0xC4, 0xC8, 0xCC):
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return width, height
        pos += 2 + size
    raise ValueError("no JPEG start-of-frame marker found")


def main():
    with open(SOURCE, "rb") as handle:
        data = handle.read()

    if len(data) > MAX_BYTES:
        print("error: image is %d bytes, over the 1 MiB gate" % len(data),
              file=sys.stderr)
        return 1

    width, height = jpeg_dimensions(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        print("error: image is %dx%d, over the 1024x1024 gate"
              % (width, height), file=sys.stderr)
        return 1

    os.makedirs(os.path.dirname(OUTPUT), exist_ok=True)
    with open(OUTPUT, "wb") as handle:
        handle.write(data)

    # Post-write verification: the file the judge will see must be
    # byte-identical to the validated source and a whole JPEG.
    with open(OUTPUT, "rb") as handle:
        written = handle.read()
    if written != data:
        print("error: output differs from validated source", file=sys.stderr)
        return 1
    if written[-2:] != b"\xff\xd9":
        print("error: output is missing the JPEG end marker", file=sys.stderr)
        return 1
    out_width, out_height = jpeg_dimensions(written)
    if (out_width, out_height) != (width, height):
        print("error: output dimensions changed on write", file=sys.stderr)
        return 1

    print("verified %s (%dx%d JPEG, %d bytes)" % (OUTPUT, width, height,
                                                  len(data)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
