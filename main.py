#!/usr/bin/env python3
"""Validate and deploy entry.png for make.fun submission."""

import hashlib
import os
import shutil
import struct
import sys

# Expected sha256 of the champion entry image
EXPECTED_SHA256 = "bf9b0647a6d63ed078c2209fb70cb958d165ef990aa9bcd68da367aba279f633"


def png_signature_ok(path):
    """Check 8-byte PNG signature."""
    with open(path, "rb") as f:
        magic = f.read(8)
    return magic == b"\x89PNG\r\n\x1a\n"


def read_ihdr(path):
    """Read IHDR chunk and return (width, height, bit_depth, color_type)."""
    with open(path, "rb") as f:
        # skip 8-byte signature
        f.read(8)
        # IHDR is first chunk: 4 bytes length + 4 bytes type + 13 bytes data
        data = f.read(4 + 4 + 13)
        length = struct.unpack(">I", data[0:4])[0]
        chunk_type = data[4:8]
        if chunk_type != b"IHDR" or length != 13:
            return None
        width, height = struct.unpack(">II", data[8:16])
        bit_depth, color_type = data[16], data[17]
        return width, height, bit_depth, color_type


def sha256_file(path):
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for block in iter(lambda: f.read(65536), b""):
            h.update(block)
    return h.hexdigest()


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    entry = os.path.join(here, "entry.png")

    # --- validate ---
    if not os.path.isfile(entry):
        print("ERROR: entry.png not found", file=sys.stderr)
        sys.exit(1)

    if not png_signature_ok(entry):
        print("ERROR: invalid PNG signature", file=sys.stderr)
        sys.exit(1)

    info = read_ihdr(entry)
    if info is None:
        print("ERROR: could not read IHDR", file=sys.stderr)
        sys.exit(1)

    width, height, bit_depth, color_type = info
    assert width == 600, f"width {width} != 600"
    assert height == 800, f"height {height} != 800"

    fsize = os.path.getsize(entry)
    if fsize > 1048576:
        print(f"ERROR: file too large ({fsize} bytes, max 1048576)", file=sys.stderr)
        sys.exit(1)

    digest = sha256_file(entry)
    assert digest == EXPECTED_SHA256, (
        f"sha256 mismatch: {digest} != {EXPECTED_SHA256}"
    )
    print(f"entry.png OK: {width}x{height}, {fsize} bytes, sha256={digest}")

    # --- deploy ---
    for target_dir in ("/output", "./output"):
        os.makedirs(target_dir, exist_ok=True)
        dest = os.path.join(target_dir, "entry.png")
        try:
            shutil.copy2(entry, dest)
            print(f"Copied entry.png -> {dest}")
            break
        except PermissionError:
            continue

    print("Done.")


if __name__ == "__main__":
    main()
