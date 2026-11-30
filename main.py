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


def validate(data):
    """Check one image against the competition gate.

    Returns (width, height) or raises ValueError with the exact reason.
    The gate: a whole JPEG, at most 1 MiB, at most 1024x1024 pixels.
    """
    if len(data) > MAX_BYTES:
        raise ValueError("image is %d bytes, over the 1 MiB gate"
                         % len(data))
    if len(data) < 4 or data[0:2] != b"\xff\xd8":
        raise ValueError("not a JPEG: missing SOI marker")
    if data[-2:] != b"\xff\xd9":
        raise ValueError("not a whole JPEG: missing end marker")
    width, height = jpeg_dimensions(data)
    if width > MAX_SIDE or height > MAX_SIDE:
        raise ValueError("image is %dx%d, over the 1024x1024 gate"
                         % (width, height))
    return width, height


def main(argv):
    if "--check" in argv[1:]:
        # Validate only: report the gate verdict, write nothing.
        try:
            with open(SOURCE, "rb") as handle:
                data = handle.read()
        except OSError as exc:
            print("error: cannot read source image: %s" % exc,
                  file=sys.stderr)
            return 1
        try:
            width, height = validate(data)
        except ValueError as exc:
            print("gate fail: %s" % exc, file=sys.stderr)
            return 1
        print("gate pass: %s (%dx%d JPEG, %d bytes)"
              % (SOURCE, width, height, len(data)))
        return 0

    try:
        with open(SOURCE, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        print("error: cannot read source image: %s" % exc, file=sys.stderr)
        return 1

    try:
        width, height = validate(data)
    except ValueError as exc:
        print("error: %s" % exc, file=sys.stderr)
        return 1

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR") or os.path.dirname(OUTPUT)
    out_path = os.path.join(out_dir, "entry.png")
    os.makedirs(out_dir, exist_ok=True)
    with open(out_path, "wb") as handle:
        handle.write(data)

    # Post-write verification: the file the judge will see must be
    # byte-identical to the validated source and a whole JPEG.
    with open(out_path, "rb") as handle:
        written = handle.read()
    if written != data:
        print("error: output differs from validated source", file=sys.stderr)
        return 1
    try:
        out_width, out_height = validate(written)
    except ValueError as exc:
        print("error: output failed validation: %s" % exc, file=sys.stderr)
        return 1
    if (out_width, out_height) != (width, height):
        print("error: output dimensions changed on write", file=sys.stderr)
        return 1

    print("verified %s (%dx%d JPEG, %d bytes)" % (out_path, width, height,
                                                  len(data)))
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv))
