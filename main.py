"""Entry program for One Egg, One Legendary Breakfast (program/v1).

The picture ships in this repository as breakfast.jpg: a 1024 by 1024
JPEG of a golden cloud egg — one egg whipped into a tall golden cloud,
its glossy deep-orange yolk nestled in the middle and dripping down the
side — sitting on a thick slice of golden toasted sourdough with a pat
of melting butter, on a matte cream ceramic plate, chives and flaky sea
salt scattered, faint steam rising, warm morning light, a linen napkin
and fork beside the plate and a blurred cup of coffee behind it.

This program carries those exact bytes to /output/entry.png, the single
image the house judge compares, and does nothing else. It uses only the
standard library, touches no network, reads no environment, and so runs
identically in the sealed sandbox and here.

Before writing it checks the gate itself: the bytes must start with the
JPEG start marker and end with the JPEG end marker, stay under 1 MiB,
and measure at most 1024 by 1024 pixels, with the dimensions read
straight out of the JPEG Start Of Frame segment. After writing it reads
the output back and compares digests, so a short write can never pass
silently.
"""

import hashlib
from pathlib import Path

MAX_BYTES = 1_048_576
MAX_EDGE = 1024
PICTURE = "breakfast.jpg"
TARGET = "/output/entry.png"
START_MARKER = b"\xff\xd8"
END_MARKER = b"\xff\xd9"
FRAME_MARKERS = {0xC0, 0xC1, 0xC2, 0xC3, 0xC5, 0xC6, 0xC7,
                 0xC9, 0xCA, 0xCB, 0xCD, 0xCE, 0xCF}


def jpeg_size(blob):
    """Return (width, height) from the first Start Of Frame segment."""
    if blob[:2] != START_MARKER:
        raise ValueError("not a JPEG: missing start marker")
    pos = 2
    while pos + 3 < len(blob):
        if blob[pos] != 0xFF:
            raise ValueError("broken JPEG marker stream at byte %d" % pos)
        marker = blob[pos + 1]
        if marker == 0xD9:
            break
        if marker == 0xD8 or 0xD0 <= marker <= 0xD7:
            pos += 2
            continue
        length = int.from_bytes(blob[pos + 2:pos + 4], "big")
        if marker in FRAME_MARKERS:
            height = int.from_bytes(blob[pos + 5:pos + 7], "big")
            width = int.from_bytes(blob[pos + 7:pos + 9], "big")
            return width, height
        pos += 2 + length
    raise ValueError("no Start Of Frame segment in the picture")


def main():
    source = Path(__file__).resolve().parent / PICTURE
    blob = source.read_bytes()
    width, height = jpeg_size(blob)
    if blob[-2:] != END_MARKER:
        raise ValueError("truncated picture: missing JPEG end marker")
    if len(blob) > MAX_BYTES:
        raise SystemExit("gate fail: picture is %d bytes, over the 1 MiB cap"
                         % len(blob))
    if width > MAX_EDGE or height > MAX_EDGE:
        raise SystemExit("gate fail: picture is %dx%d, over 1024x1024"
                         % (width, height))
    out = Path(TARGET)
    out.parent.mkdir(parents=True, exist_ok=True)
    out.write_bytes(blob)
    want = hashlib.sha256(blob).hexdigest()
    got = hashlib.sha256(out.read_bytes()).hexdigest()
    if got != want:
        raise SystemExit("write check fail: output digest %s != source %s"
                         % (got, want))
    print("wrote %s: %dx%d JPEG, %d bytes, sha256 %s "
          "(output re-read, digest matches)"
          % (TARGET, width, height, len(blob), want))


if __name__ == "__main__":  # entrypoint when run as python3 main.py
    raise SystemExit(main())
