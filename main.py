"""Copy the bundled robot-baker picture to the output directory.

The image (entry.png) sits beside this file. It holds JPEG bytes of a
1024x1024 picture: a tiny, earnest kitchen robot dusted in flour proudly
holding a hilariously lopsided loaf of sourdough bread. This program only
uses the Python standard library: it reads the bundled file, checks that
it is a well-formed JPEG, 1024x1024, no larger than 1,048,576 bytes,
writes the exact bytes to the output directory as entry.png, and then
reads the written file back to confirm it matches byte for byte.
"""

import os
import struct
import sys

MAX_BYTES = 1_048_576
EXPECTED_WIDTH = 1024
EXPECTED_HEIGHT = 1024
JPEG_MAGIC = b"\xff\xd8\xff"


def fail(message):
    print(f"error: {message}", file=sys.stderr)
    raise SystemExit(1)


def jpeg_dimensions(data):
    """Return (width, height) from a JPEG's first SOF marker, or None."""
    if not data.startswith(JPEG_MAGIC):
        return None
    pos = 2
    while pos + 9 <= len(data):
        if data[pos] != 0xFF:
            return None
        marker = data[pos + 1]
        # Standalone markers: SOI, RSTn, TEM, EOI.
        if marker == 0xD8 or 0xD0 <= marker <= 0xD7 or marker == 0x01:
            pos += 2
            continue
        if marker == 0xD9:  # EOI before any SOF: not a valid image.
            return None
        if pos + 4 > len(data):
            return None
        length = struct.unpack(">H", data[pos + 2:pos + 4])[0]
        if length < 2 or pos + 2 + length > len(data):
            return None
        # SOF0, SOF1, SOF2 (baseline, extended, progressive).
        if marker in (0xC0, 0xC1, 0xC2):
            if length < 7:
                return None
            height, width = struct.unpack(">HH", data[pos + 5:pos + 9])
            return (width, height)
        pos += 2 + length
    return None


def check_image(data):
    if len(data) > MAX_BYTES:
        fail(f"entry.png is {len(data)} bytes, over the {MAX_BYTES} limit")
    if not data.startswith(JPEG_MAGIC):
        fail("entry.png does not start with the JPEG magic bytes")
    if not data.endswith(b"\xff\xd9"):
        fail("entry.png does not end with the JPEG EOI marker")
    dimensions = jpeg_dimensions(data)
    if dimensions is None:
        fail("entry.png has no JPEG start-of-frame marker")
    if dimensions != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        fail(f"entry.png is {dimensions[0]}x{dimensions[1]}, expected 1024x1024")


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    source_path = os.path.join(here, "entry.png")
    try:
        with open(source_path, "rb") as handle:
            data = handle.read()
    except OSError as exc:
        fail(f"could not read entry.png: {exc}")

    check_image(data)

    output_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(output_dir, exist_ok=True)
    output_path = os.path.join(output_dir, "entry.png")
    with open(output_path, "wb") as handle:
        handle.write(data)

    with open(output_path, "rb") as handle:
        written = handle.read()
    if written != data:
        fail("output does not match the bundled entry.png")
    written_dims = jpeg_dimensions(written)
    if written_dims != (EXPECTED_WIDTH, EXPECTED_HEIGHT):
        fail("written output failed its dimension check")

    print(f"Wrote {output_path} ({len(data)} bytes, "
          f"{written_dims[0]}x{written_dims[1]} JPEG, verified identical)")


if __name__ == "__main__":
    main()
