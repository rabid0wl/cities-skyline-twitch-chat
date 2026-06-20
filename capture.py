"""Screen capture + perceptual hash.

Returns a base64 PNG plus an 8x8 dHash int for the primary monitor.
The hash is used for scene-change gating in the chatter loop.
"""

from __future__ import annotations

import base64
import io

import mss
from PIL import Image

from config import IMG_MAX_DIM


def _dhash(img: Image.Image, hash_size: int = 8) -> int:
    """Compute a difference hash on a grayscale, resized image.

    Standard dHash: resize to (hash_size+1, hash_size), compare adjacent
    pixels horizontally, set a bit per comparison. Returns the hash as an
    int so Hamming distance is a single XOR + popcount.
    """
    small = img.convert("L").resize(
        (hash_size + 1, hash_size), Image.Resampling.LANCZOS
    )
    px = small.load()
    bits = 0
    pos = 0
    for y in range(hash_size):
        for x in range(hash_size):
            if px[x, y] > px[x + 1, y]:
                bits |= 1 << pos
            pos += 1
    return bits


def _contain(img: Image.Image, max_dim: int) -> Image.Image:
    w, h = img.size
    longest = max(w, h)
    if longest <= max_dim:
        return img
    scale = max_dim / longest
    return img.resize((int(w * scale), int(h * scale)), Image.Resampling.LANCZOS)


def capture_primary() -> tuple[str, int]:
    """Returns (base64_png_str, dhash_int) for the primary monitor."""
    with mss.MSS() as sct:
        # monitors[0] is the union of all monitors; monitors[1] is primary.
        mon = sct.monitors[1]
        raw = sct.grab(mon)
        img = Image.frombytes("RGB", raw.size, raw.bgra, "raw", "BGRX")

    img = _contain(img, IMG_MAX_DIM)
    h = _dhash(img)

    buf = io.BytesIO()
    img.save(buf, format="PNG", optimize=True)
    b64 = base64.b64encode(buf.getvalue()).decode("ascii")
    return b64, h


def hamming(a: int, b: int) -> int:
    return bin(a ^ b).count("1")


if __name__ == "__main__":
    b64, h = capture_primary()
    print(f"png_b64_len={len(b64)} dhash=0x{h:016x}")
    b64b, hb = capture_primary()
    print(f"second capture: hamming={hamming(h, hb)}")
