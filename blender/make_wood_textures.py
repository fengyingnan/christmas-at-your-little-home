"""Tiling hardwood maps from the user's plank reference."""

import array
import math
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))), ".tmp_py"))
from PIL import Image, ImageFilter

HERE = os.path.dirname(os.path.abspath(__file__))
OUT = os.path.join(HERE, "textures")
REF = (
    "/Users/fengyingnan/.cursor/projects/Users-fengyingnan-christmas-at-your-little-home/"
    "assets/D199FECF-39D2-42AF-86E3-2A9609A49162_2-a928bf5b-53f0-42b2-a7c7-77dc847b1310.jpg"
)
W, H = 1024, 512


def offset(im, dx, dy):
    w, h = im.size
    out = Image.new(im.mode, (w, h))
    out.paste(im, (dx, dy))
    out.paste(im, (dx - w, dy))
    out.paste(im, (dx, dy - h))
    out.paste(im, (dx - w, dy - h))
    return out


def seamless_rgb(im):
    w, h = im.size
    rolled = offset(im, w // 2, h // 2)
    mask = Image.new("L", (w, h))
    data = array.array("B")
    for y in range(h):
        wy = 0.5 - 0.5 * math.cos(2 * math.pi * y / h)
        for x in range(w):
            wx = 0.5 - 0.5 * math.cos(2 * math.pi * x / w)
            data.append(int(wy * wx * 255 + 0.5))
    mask.putdata(data)
    return Image.composite(im, rolled, mask)


def luminance(im):
    px = im.tobytes()
    out = array.array("f")
    for i in range(0, len(px), 3):
        r, g, b = px[i] / 255.0, px[i + 1] / 255.0, px[i + 2] / 255.0
        out.append(0.2126 * r + 0.7152 * g + 0.0722 * b)
    return out


def main():
    os.makedirs(OUT, exist_ok=True)
    src = Image.open(REF).convert("RGB").resize((W, H), Image.Resampling.LANCZOS)
    base = seamless_rgb(src)

    # Soft local contrast keeps the plank seams while removing the photo's hard edge.
    soft = base.filter(ImageFilter.GaussianBlur(1.2))
    a = base.tobytes()
    b = soft.tobytes()
    color = array.array("B")
    for i in range(len(a)):
        # 85% photo, 15% soft blend so tiling does not look plastic.
        color.append(int(max(0, min(255, round(a[i] * 0.85 + b[i] * 0.15)))))

    lum = luminance(Image.frombytes("RGB", (W, H), color.tobytes()))
    mean = sum(lum) / len(lum)
    rough = array.array("B")
    for v in lum:
        # Satin hardwood: darker grain a bit rougher, overall 0.42–0.72.
        t = max(-1.0, min(1.0, (mean - v) * 3.2))
        rough.append(int(max(0, min(255, round((0.55 + t * 0.12) * 255)))))

    height = list(lum)
    slopes = []
    for y in range(H):
        for x in range(W):
            dx = (height[y * W + (x + 1) % W] - height[y * W + (x - 1) % W]) * 0.5
            dy = (height[((y + 1) % H) * W + x] - height[((y - 1) % H) * W + x]) * 0.5
            slopes.append((dx, dy))
    peak = sorted(max(abs(dx), abs(dy)) for dx, dy in slopes)[int(len(slopes) * 0.98)]
    # Plank grooves readable, not carved-stone strong.
    slope = 0.22 / max(peak, 1e-6)
    normal = array.array("B")
    for dx0, dy0 in slopes:
        dx = dx0 * slope
        dy = dy0 * slope
        nz = math.sqrt(max(0.0, 1.0 - dx * dx - dy * dy))
        normal.append(int(max(0, min(255, round((dx * 0.5 + 0.5) * 255)))))
        # File row 0 is top; Blender V goes up, so flip G.
        normal.append(int(max(0, min(255, round(((-dy) * 0.5 + 0.5) * 255)))))
        normal.append(int(max(0, min(255, round((nz * 0.5 + 0.5) * 255)))))

    Image.frombytes("RGB", (W, H), color.tobytes()).save(os.path.join(OUT, "T_Wood_BaseColor.png"))
    Image.frombytes("L", (W, H), rough.tobytes()).save(os.path.join(OUT, "T_Wood_Roughness.png"))
    Image.frombytes("RGB", (W, H), normal.tobytes()).save(os.path.join(OUT, "T_Wood_Normal.png"))
    rs = list(rough)
    print(
        "size",
        W,
        H,
        "rough",
        min(rs) / 255,
        max(rs) / 255,
        "normal g",
        min(normal[1::3]),
        max(normal[1::3]),
    )


if __name__ == "__main__":
    main()
