"""Tiling plaster maps for the cabin walls.

Base color stays cream sRGB 245, 240, 230. Roughness breaks between 0.80 and
0.95. The normal is a weak fine grain, not the snowflake relief in the reference.
"""

import array
import math
import os
import random
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".tmp_py"))
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "textures")
REF = (
    "/Users/fengyingnan/.cursor/projects/Users-fengyingnan-christmas-at-your-little-home/"
    "assets/A9056194-9B10-40C7-937F-8F00EC6C3C86-908adb5b-7722-40af-9f15-409fc0d0bf2d.jpg"
)
SIZE = 1024
CREAM = (245, 240, 230)


def tile_blur(im, radius):
    w, h = im.size
    pad = max(8, int(radius * 3) + 2)
    big = Image.new(im.mode, (w + pad * 2, h + pad * 2))
    for dy in (-1, 0, 1):
        for dx in (-1, 0, 1):
            big.paste(im, (pad + dx * w, pad + dy * h))
    return big.filter(ImageFilter.GaussianBlur(radius)).crop((pad, pad, pad + w, pad + h))


def seamless(im):
    w, h = im.size
    rolled = ImageChops_offset(im, w // 2, h // 2)
    mask = Image.new("L", (w, h))
    data = array.array("B")
    for y in range(h):
        wy = 0.5 - 0.5 * math.cos(2 * math.pi * y / h)
        for x in range(w):
            wx = 0.5 - 0.5 * math.cos(2 * math.pi * x / w)
            data.append(int(wy * wx * 255 + 0.5))
    mask.putdata(data)
    return Image.composite(im, rolled, mask)


def ImageChops_offset(im, dx, dy):
    w, h = im.size
    out = Image.new(im.mode, (w, h))
    out.paste(im, (dx, dy))
    out.paste(im, (dx - w, dy))
    out.paste(im, (dx, dy - h))
    out.paste(im, (dx - w, dy - h))
    return out


def floats_from(im):
    raw = im.tobytes()
    return array.array("f", (b / 255.0 for b in raw))


def stats(values):
    n = len(values)
    mean = sum(values) / n
    var = sum((v - mean) * (v - mean) for v in values) / n
    return mean, math.sqrt(var)


def normalize(values):
    mean, std = stats(values)
    std = max(std, 1e-6)
    return array.array("f", ((v - mean) / std for v in values))


def pack_signed(values, scale=28.0):
    im = Image.new("L", (SIZE, SIZE))
    im.putdata(array.array("B", (int(max(0, min(255, round(v * scale + 128)))) for v in values)))
    return im


def unpack_signed(im, scale=28.0):
    return array.array("f", ((b - 128) / scale for b in im.tobytes()))


def procedural_grain():
    """Wrap-blurred noise. Already tiles, and it has no snowflake shapes."""
    rng = random.Random(11)
    raw = array.array("B", (rng.randrange(256) for _ in range(SIZE * SIZE)))
    im = Image.new("L", (SIZE, SIZE))
    im.putdata(raw)
    bands = ((0.8, 0.62), (2.4, 0.28), (6.0, 0.10))
    acc = array.array("f", [0.0]) * (SIZE * SIZE)
    for radius, weight in bands:
        sample = floats_from(tile_blur(im, radius))
        for i, value in enumerate(sample):
            acc[i] += value * weight
    return normalize(acc)


def main():
    os.makedirs(OUT, exist_ok=True)
    # The reference photo sets the cream, matte, fine-tooth look. Its snowflake
    # relief stays out of the maps: the normal is only this fine grain.
    grain = procedural_grain()
    # Keep the tooth small so the albedo stays on the cream target.
    clamped = array.array("f", (max(-1.6, min(1.6, v)) / 1.6 for v in grain))

    color = array.array("B")
    rough = array.array("B")
    normal = array.array("B")
    height = list(clamped)
    slopes = []
    for y in range(SIZE):
        for x in range(SIZE):
            dx = (height[y * SIZE + (x + 1) % SIZE] - height[y * SIZE + (x - 1) % SIZE]) * 0.5
            dy = (height[((y + 1) % SIZE) * SIZE + x] - height[((y - 1) % SIZE) * SIZE + x]) * 0.5
            slopes.append((dx, dy))
    peak = sorted(max(abs(dx), abs(dy)) for dx, dy in slopes)[int(len(slopes) * 0.98)]
    # 98th percentile lands near ±8/255 in the normal, so the grain stays faint.
    slope = 0.06 / max(peak, 1e-6)
    for g in clamped:
        for channel, amp in zip(CREAM, (4.5, 4.0, 3.5)):
            color.append(int(max(0, min(255, round(channel + g * amp)))))
        rough.append(int(max(0, min(255, round((0.875 + g * 0.07) * 255)))))
    for dx0, dy0 in slopes:
            dx = dx0 * slope
            dy = dy0 * slope
            # Saved row 0 is the top of the file. Blender samples +V upward, so flip G.
            nz = math.sqrt(max(0.0, 1.0 - dx * dx - dy * dy))
            normal.append(int(max(0, min(255, round((dx * 0.5 + 0.5) * 255)))))
            normal.append(int(max(0, min(255, round(((-dy) * 0.5 + 0.5) * 255)))))
            normal.append(int(max(0, min(255, round((nz * 0.5 + 0.5) * 255)))))

    Image.frombytes("RGB", (SIZE, SIZE), color.tobytes()).save(os.path.join(OUT, "T_Wall_BaseColor.png"))
    Image.frombytes("L", (SIZE, SIZE), rough.tobytes()).save(os.path.join(OUT, "T_Wall_Roughness.png"))
    Image.frombytes("RGB", (SIZE, SIZE), normal.tobytes()).save(os.path.join(OUT, "T_Wall_Normal.png"))
    rs = list(rough)
    print(
        "base mean",
        [sum(color[c::3]) / SIZE / SIZE for c in range(3)],
        "rough min/max",
        min(rs) / 255,
        max(rs) / 255,
        "normal g span",
        min(normal[1::3]),
        max(normal[1::3]),
    )


if __name__ == "__main__":
    main()
