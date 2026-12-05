"""Deliver the Golden Cloud breakfast photograph to /output/entry.png.
The dish itself lives beside this file as breakfast.jpg, a 1024x1024
JPEG of a single egg whipped into a tall golden cloud, its glossy yolk
nested in the centre, served on buttered toasted sourdough on a cream
plate with chives, flaky salt, faint steam and morning light.
This script only moves those bytes to the path the judge reads, after
checking the house gate against its own copy first, and it finishes by
reading the written file back and matching fingerprints, so a clipped
copy can never slip through unnoticed. Standard library only; nothing
is fetched, nothing is read from the environment, nothing varies run
to run."""
from hashlib import sha256 as fingerprint
from os import makedirs
from os.path import abspath, dirname, join
import sys
BYTE_CEILING = 1048576
EDGE_CEILING = 1024
SOURCE_FILE = "breakfast.jpg"
DESTINATION_FILE = "/output/entry.png"
OPENING_PAIR = b"\xff\xd8"
CLOSING_PAIR = b"\xff\xd9"
FRAME_CODES = frozenset((192, 193, 194, 195, 197, 198, 199, 201, 202, 203, 205, 206, 207))
def read_dimensions(picture):
    """Pull (width, height) out of the first frame segment of a JPEG."""
    if picture[:2] != OPENING_PAIR:
        raise ValueError("picture does not open with the JPEG start bytes")
    cursor = 2
    while cursor + 3 < len(picture):
        if picture[cursor] != 0xFF:
            raise ValueError("marker stream breaks at offset %d" % cursor)
        code = picture[cursor + 1]
        if code == 0xFF:
            cursor += 1
        elif code == 0xD9:
            cursor = len(picture)
        elif code == 0xD8 or 0xD0 <= code <= 0xD7:
            cursor += 2
        else:
            span = int.from_bytes(picture[cursor + 2:cursor + 4], "big")
            if code in FRAME_CODES:
                tall = int.from_bytes(picture[cursor + 5:cursor + 7], "big")
                wide = int.from_bytes(picture[cursor + 7:cursor + 9], "big")
                return wide, tall
            cursor += 2 + span
    raise ValueError("no frame segment found anywhere in the picture")
def run():
    """Read breakfast.jpg, gate it, copy it to /output/entry.png, verify it."""
    folder = dirname(abspath(__file__))
    with open(join(folder, SOURCE_FILE), "rb") as handle:
        picture = handle.read()
    if len(picture) > BYTE_CEILING:
        sys.exit("gate fail: picture holds %d bytes, past the 1 MiB ceiling" % len(picture))
    wide, tall = read_dimensions(picture)
    if picture[-2:] != CLOSING_PAIR:
        raise ValueError("picture does not close with the JPEG end bytes")
    if wide > EDGE_CEILING or tall > EDGE_CEILING:
        sys.exit("gate fail: picture spans %dx%d, past 1024x1024" % (wide, tall))
    makedirs(dirname(DESTINATION_FILE), exist_ok=True)
    with open(DESTINATION_FILE, "wb") as handle:
        handle.write(picture)
    with open(DESTINATION_FILE, "rb") as handle:
        written = handle.read()
    source_print = fingerprint(picture).hexdigest()
    written_print = fingerprint(written).hexdigest()
    if written_print != source_print:
        sys.exit("write check fail: written digest %s, source digest %s" % (written_print, source_print))
    report = "".join(["wrote ", DESTINATION_FILE, ": ", str(wide), "x", str(tall), " JPEG, ", str(len(picture)), " bytes, sha256 ", source_print, " (output re-read, digest matches)"])
    sys.stdout.write(report + "\n")
if __name__ == "__main__":
    sys.exit(run())
