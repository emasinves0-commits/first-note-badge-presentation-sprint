#!/usr/bin/env python3
"""FIRST NOTE: Badge Presentation Sprint — make.fun entry program.

Reads a genuine screenshot of the FIRST NOTE stamp in the Detail Passport
section of a SYMPHONY Prelude profile page from assets/screenshot.png and
composes the judged image: the screenshot stays the unmistakable subject,
framed in SYMPHONY navy and gold, with a magnifier strip underneath that
re-shows four details cropped from the very same screenshot pixels (name,
Prelude Pass number, 8-note melody, FIRST NOTE stamp) at enlarged size so
each can be read without squinting. Numbered gold markers on the main
capture point at the exact regions the insets enlarge.

Everything is Python standard library only (PNG decode/compose/encode by
hand), so the program runs identically in the grader sandbox: no network,
no third-party packages, deterministic output for a given screenshot and
config.json.

Output: $MAKEFUN_OUTPUT_DIR/entry.png (fallback /output/entry.png),
at most 1024x1024 pixels and 1 MiB.
"""

import json
import os
import struct
import zlib

MAX_BYTES = 1_048_576
CANVAS = 1024

NAVY = (10, 22, 40)
NAVY_PANEL = (16, 32, 56)
GOLD = (201, 162, 39)
GOLD_LIGHT = (232, 197, 90)
IVORY = (245, 240, 225)
MUTED = (150, 163, 184)

# ---------------------------------------------------------------------------
# Tiny 5x7 bitmap font (uppercase letters, digits, basic punctuation).
# Each glyph is 7 rows of 5 bits, most significant bit leftmost.
# ---------------------------------------------------------------------------
FONT = {
    "A": [0x0E, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "B": [0x1E, 0x11, 0x11, 0x1E, 0x11, 0x11, 0x1E],
    "C": [0x0E, 0x11, 0x10, 0x10, 0x10, 0x11, 0x0E],
    "D": [0x1E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x1E],
    "E": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x1F],
    "F": [0x1F, 0x10, 0x10, 0x1E, 0x10, 0x10, 0x10],
    "G": [0x0E, 0x11, 0x10, 0x17, 0x11, 0x11, 0x0F],
    "H": [0x11, 0x11, 0x11, 0x1F, 0x11, 0x11, 0x11],
    "I": [0x0E, 0x04, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "J": [0x07, 0x02, 0x02, 0x02, 0x02, 0x12, 0x0C],
    "K": [0x11, 0x12, 0x14, 0x18, 0x14, 0x12, 0x11],
    "L": [0x10, 0x10, 0x10, 0x10, 0x10, 0x10, 0x1F],
    "M": [0x11, 0x1B, 0x15, 0x15, 0x11, 0x11, 0x11],
    "N": [0x11, 0x19, 0x15, 0x13, 0x11, 0x11, 0x11],
    "O": [0x0E, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "P": [0x1E, 0x11, 0x11, 0x1E, 0x10, 0x10, 0x10],
    "Q": [0x0E, 0x11, 0x11, 0x11, 0x15, 0x12, 0x0D],
    "R": [0x1E, 0x11, 0x11, 0x1E, 0x14, 0x12, 0x11],
    "S": [0x0F, 0x10, 0x10, 0x0E, 0x01, 0x01, 0x1E],
    "T": [0x1F, 0x04, 0x04, 0x04, 0x04, 0x04, 0x04],
    "U": [0x11, 0x11, 0x11, 0x11, 0x11, 0x11, 0x0E],
    "V": [0x11, 0x11, 0x11, 0x11, 0x11, 0x0A, 0x04],
    "W": [0x11, 0x11, 0x11, 0x15, 0x15, 0x1B, 0x11],
    "X": [0x11, 0x0A, 0x04, 0x04, 0x04, 0x0A, 0x11],
    "Y": [0x11, 0x11, 0x0A, 0x04, 0x04, 0x04, 0x04],
    "Z": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x10, 0x1F],
    "0": [0x0E, 0x11, 0x13, 0x15, 0x19, 0x11, 0x0E],
    "1": [0x04, 0x0C, 0x04, 0x04, 0x04, 0x04, 0x0E],
    "2": [0x0E, 0x11, 0x01, 0x06, 0x08, 0x10, 0x1F],
    "3": [0x1F, 0x02, 0x04, 0x02, 0x01, 0x11, 0x0E],
    "4": [0x02, 0x06, 0x0A, 0x12, 0x1F, 0x02, 0x02],
    "5": [0x1F, 0x10, 0x1E, 0x01, 0x01, 0x11, 0x0E],
    "6": [0x06, 0x08, 0x10, 0x1E, 0x11, 0x11, 0x0E],
    "7": [0x1F, 0x01, 0x02, 0x04, 0x08, 0x08, 0x08],
    "8": [0x0E, 0x11, 0x11, 0x0E, 0x11, 0x11, 0x0E],
    "9": [0x0E, 0x11, 0x11, 0x0F, 0x01, 0x02, 0x0C],
    " ": [0, 0, 0, 0, 0, 0, 0],
    ".": [0, 0, 0, 0, 0, 0x0C, 0x0C],
    ",": [0, 0, 0, 0, 0x0C, 0x04, 0x08],
    "-": [0, 0, 0, 0x1F, 0, 0, 0],
    ":": [0, 0x0C, 0x0C, 0, 0x0C, 0x0C, 0],
    "/": [0x01, 0x01, 0x02, 0x04, 0x08, 0x10, 0x10],
    "(": [0x02, 0x04, 0x08, 0x08, 0x08, 0x04, 0x02],
    ")": [0x08, 0x04, 0x02, 0x02, 0x02, 0x04, 0x08],
    "'": [0x04, 0x04, 0x08, 0, 0, 0, 0],
    "!": [0x04, 0x04, 0x04, 0x04, 0x04, 0, 0x04],
    "#": [0x0A, 0x0A, 0x1F, 0x0A, 0x1F, 0x0A, 0x0A],
    "+": [0, 0x04, 0x04, 0x1F, 0x04, 0x04, 0],
    "&": [0x0C, 0x12, 0x14, 0x08, 0x15, 0x12, 0x0D],
}


def text_width(text, scale):
    return len(text) * 6 * scale - scale


# ---------------------------------------------------------------------------
# Minimal PNG codec (decode: non-interlaced, 8/16-bit; encode: RGB 8-bit).
# Images are (width, height, bytearray of RGB triplets).
# ---------------------------------------------------------------------------

def _paeth(a, b, c):
    p = a + b - c
    pa, pb, pc = abs(p - a), abs(p - b), abs(p - c)
    if pa <= pb and pa <= pc:
        return a
    if pb <= pc:
        return b
    return c


def png_decode(data):
    if data[:8] != b"\x89PNG\r\n\x1a\n":
        raise ValueError("not a PNG")
    pos = 8
    width = height = bit_depth = color_type = interlace = None
    palette = None
    trns = None
    idat = bytearray()
    while pos < len(data):
        length = struct.unpack(">I", data[pos:pos + 4])[0]
        ctype = data[pos + 4:pos + 8]
        chunk = data[pos + 8:pos + 8 + length]
        pos += 12 + length
        if ctype == b"IHDR":
            width, height, bit_depth, color_type, _comp, _filt, interlace = struct.unpack(">IIBBBBB", chunk)
        elif ctype == b"PLTE":
            palette = [tuple(chunk[i:i + 3]) for i in range(0, len(chunk), 3)]
        elif ctype == b"tRNS":
            trns = chunk
        elif ctype == b"IDAT":
            idat.extend(chunk)
        elif ctype == b"IEND":
            break
    if interlace != 0:
        raise ValueError("interlaced PNG not supported")
    if bit_depth not in (8, 16):
        raise ValueError(f"bit depth {bit_depth} not supported")
    channels = {0: 1, 2: 3, 3: 1, 4: 2, 6: 4}[color_type]
    bpp = channels * (bit_depth // 8)
    stride = width * bpp
    raw = zlib.decompress(bytes(idat))
    out = bytearray(width * height * 3)
    prev = bytearray(stride)
    p = 0
    for y in range(height):
        ftype = raw[p]
        p += 1
        line = bytearray(raw[p:p + stride])
        p += stride
        if ftype == 1:
            for i in range(bpp, stride):
                line[i] = (line[i] + line[i - bpp]) & 0xFF
        elif ftype == 2:
            for i in range(stride):
                line[i] = (line[i] + prev[i]) & 0xFF
        elif ftype == 3:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + ((left + prev[i]) >> 1)) & 0xFF
        elif ftype == 4:
            for i in range(stride):
                left = line[i - bpp] if i >= bpp else 0
                up_left = prev[i - bpp] if i >= bpp else 0
                line[i] = (line[i] + _paeth(left, prev[i], up_left)) & 0xFF
        elif ftype != 0:
            raise ValueError(f"bad filter {ftype}")
        prev = line
        base = y * width * 3
        step = bit_depth // 8
        for x in range(width):
            s = x * bpp
            d = base + x * 3
            if color_type == 0:
                v = line[s]
                out[d] = out[d + 1] = out[d + 2] = v
            elif color_type == 2:
                out[d] = line[s]
                out[d + 1] = line[s + step]
                out[d + 2] = line[s + 2 * step]
            elif color_type == 3:
                idx = line[s]
                r, g, b = palette[idx] if palette and idx < len(palette) else (0, 0, 0)
                out[d], out[d + 1], out[d + 2] = r, g, b
            elif color_type == 4:
                v = line[s]
                a = line[s + step]
                out[d] = (v * a + 255 * (255 - a)) // 255
                out[d + 1] = out[d]
                out[d + 2] = out[d]
            else:  # RGBA: composite over white so dark UI stays true
                a = line[s + 3 * step]
                for k in range(3):
                    out[d + k] = (line[s + k * step] * a + 255 * (255 - a)) // 255
    return width, height, out


def png_encode(width, height, pixels):
    def chunk(ctype, payload):
        return (struct.pack(">I", len(payload)) + ctype + payload
                + struct.pack(">I", zlib.crc32(ctype + payload) & 0xFFFFFFFF))

    raw = bytearray()
    stride = width * 3
    prev = bytes(stride)
    for y in range(height):
        line = pixels[y * stride:(y + 1) * stride]
        # Choose between Sub and Up by summed absolute byte value heuristic.
        sub = bytearray(stride)
        for i in range(stride):
            left = line[i - 3] if i >= 3 else 0
            sub[i] = (line[i] - left) & 0xFF
        up = bytes((line[i] - prev[i]) & 0xFF for i in range(stride))
        cost_sub = sum(b if b < 128 else 256 - b for b in sub)
        cost_up = sum(b if b < 128 else 256 - b for b in up)
        if cost_sub <= cost_up:
            raw.append(1)
            raw.extend(sub)
        else:
            raw.append(2)
            raw.extend(up)
        prev = bytes(line)
    ihdr = struct.pack(">IIBBBBB", width, height, 8, 2, 0, 0, 0)
    return (b"\x89PNG\r\n\x1a\n" + chunk(b"IHDR", ihdr)
            + chunk(b"IDAT", zlib.compress(bytes(raw), 9)) + chunk(b"IEND", b""))


# ---------------------------------------------------------------------------
# Image helpers on (w, h, bytearray RGB).
# ---------------------------------------------------------------------------

def new_image(w, h, color):
    return w, h, bytearray(bytes(color) * (w * h))


def set_px(img, x, y, color):
    w, h, px = img
    if 0 <= x < w and 0 <= y < h:
        d = (y * w + x) * 3
        px[d], px[d + 1], px[d + 2] = color


def fill_rect(img, x0, y0, x1, y1, color):
    w, h, px = img
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w, x1), min(h, y1)
    row = bytes(color) * max(0, x1 - x0)
    for y in range(y0, y1):
        d = (y * w + x0) * 3
        px[d:d + len(row)] = row


def rect_outline(img, x0, y0, x1, y1, color, thick=2):
    fill_rect(img, x0, y0, x1, y0 + thick, color)
    fill_rect(img, x0, y1 - thick, x1, y1, color)
    fill_rect(img, x0, y0, x0 + thick, y1, color)
    fill_rect(img, x1 - thick, y0, x1, y1, color)


def crop(img, x0, y0, x1, y1):
    w, h, px = img
    x0, y0 = max(0, x0), max(0, y0)
    x1, y1 = min(w, x1), min(h, y1)
    cw, ch = x1 - x0, y1 - y0
    out = bytearray(cw * ch * 3)
    for y in range(ch):
        s = ((y0 + y) * w + x0) * 3
        out[y * cw * 3:(y + 1) * cw * 3] = px[s:s + cw * 3]
    return cw, ch, out


def resize_box(img, nw, nh):
    """Area-average downscale / nearest upscale, whichever applies per axis."""
    w, h, px = img
    out = bytearray(nw * nh * 3)
    for dy in range(nh):
        sy0 = dy * h // nh
        sy1 = max(sy0 + 1, (dy + 1) * h // nh)
        for dx in range(nw):
            sx0 = dx * w // nw
            sx1 = max(sx0 + 1, (dx + 1) * w // nw)
            r = g = b = n = 0
            for sy in range(sy0, sy1):
                base = sy * w * 3
                for sx in range(sx0, sx1):
                    s = base + sx * 3
                    r += px[s]
                    g += px[s + 1]
                    b += px[s + 2]
                    n += 1
            d = (dy * nw + dx) * 3
            out[d], out[d + 1], out[d + 2] = r // n, g // n, b // n
    return nw, nh, out


def paste(dst, src, x0, y0):
    dw, dh, dpx = dst
    sw, sh, spx = src
    for y in range(sh):
        ty = y0 + y
        if 0 <= ty < dh:
            s = y * sw * 3
            d = (ty * dw + x0) * 3
            dpx[d:d + sw * 3] = spx[s:s + sw * 3]


def draw_text(img, x, y, text, color, scale=2):
    cx = x
    for ch in text.upper():
        glyph = FONT.get(ch, FONT[" "])
        for row in range(7):
            bits = glyph[row]
            for col in range(5):
                if bits & (0x10 >> col):
                    fill_rect(img, cx + col * scale, y + row * scale,
                              cx + (col + 1) * scale, y + (row + 1) * scale, color)
        cx += 6 * scale
    return cx


def draw_text_centered(img, cx, y, text, color, scale=2):
    return draw_text(img, cx - text_width(text, scale) // 2, y, text, color, scale)


def trim_uniform(img, tolerance=10):
    """Trim near-uniform border rows/columns (screenshot margins)."""
    w, h, px = img

    def px_at(x, y):
        d = (y * w + x) * 3
        return px[d], px[d + 1], px[d + 2]

    def close(a, b):
        return all(abs(a[i] - b[i]) <= tolerance for i in range(3))

    corners = [px_at(0, 0), px_at(w - 1, 0), px_at(0, h - 1), px_at(w - 1, h - 1)]
    bg = corners[0]
    if not all(close(c, bg) for c in corners):
        return img
    top = 0
    while top < h - 1 and all(close(px_at(x, top), bg) for x in range(0, w, 7)):
        top += 1
    bottom = h - 1
    while bottom > top and all(close(px_at(x, bottom), bg) for x in range(0, w, 7)):
        bottom -= 1
    left = 0
    while left < w - 1 and all(close(px_at(left, y), bg) for y in range(top, bottom + 1, 7)):
        left += 1
    right = w - 1
    while right > left and all(close(px_at(right, y), bg) for y in range(top, bottom + 1, 7)):
        right -= 1
    pad = 4
    return crop(img, max(0, left - pad), max(0, top - pad),
                min(w, right + 1 + pad), min(h, bottom + 1 + pad))


# ---------------------------------------------------------------------------
# Composition.
# ---------------------------------------------------------------------------

DEFAULT_CONFIG = {
    "title": "FIRST NOTE",
    "subtitle": "DETAIL PASSPORT - SOUNDCHECK STAMP",
    "footer": "SYMPHONY PRELUDE - BNB CHAIN",
    # Crop of the screenshot (fractions) holding melody -> fields -> stamps.
    "crop": [0.02, 0.16, 0.98, 0.88],
    # Magnifier regions as fractions of the FULL screenshot: [x0,y0,x1,y1].
    # Tune these four boxes to the real capture: each must frame exactly the
    # detail its label names. "wide" regions get the full-width top row.
    "regions": [
        {"label": "1 NAME", "box": [0.04, 0.40, 0.32, 0.50]},
        {"label": "2 PASS", "box": [0.64, 0.40, 0.94, 0.50]},
        {"label": "3 MELODY", "box": [0.04, 0.18, 0.96, 0.38], "wide": True},
        {"label": "4 FIRST NOTE", "box": [0.04, 0.66, 0.30, 0.84]},
    ],
}


def frac_box(box, w, h):
    return (int(box[0] * w), int(box[1] * h), int(box[2] * w), int(box[3] * h))


def compose(shot, cfg):
    sw, sh, _ = shot
    cx0, cy0, cx1, cy1 = frac_box(cfg["crop"], sw, sh)
    main_src = trim_uniform(crop(shot, cx0, cy0, cx1, cy1))
    canvas = new_image(CANVAS, CANVAS, NAVY)
    rect_outline(canvas, 10, 10, CANVAS - 10, CANVAS - 10, GOLD, 2)
    rect_outline(canvas, 16, 16, CANVAS - 16, CANVAS - 16, GOLD, 1)

    draw_text_centered(canvas, CANVAS // 2, 34, cfg["title"], GOLD_LIGHT, 6)
    draw_text_centered(canvas, CANVAS // 2, 84, cfg["subtitle"], MUTED, 2)
    fill_rect(canvas, 300, 108, 724, 110, GOLD)

    # Main screenshot: fit inside the stage box, keep aspect.
    stage_x, stage_y, stage_w, stage_h = 36, 124, CANVAS - 72, 520
    mw, mh, _ = main_src
    scale = min(stage_w / mw, stage_h / mh)
    nw, nh = max(1, int(mw * scale)), max(1, int(mh * scale))
    main_img = resize_box(main_src, nw, nh)
    mx, my = (CANVAS - nw) // 2, stage_y + (stage_h - nh) // 2
    rect_outline(canvas, mx - 3, my - 3, mx + nw + 3, my + nh + 3, GOLD, 2)
    paste(canvas, main_img, mx, my)

    # Each magnified region is outlined on the main capture and numbered at
    # the outline's top-left corner: the eye is led to the detail without
    # any marker covering the text it identifies.
    regions = cfg["regions"]
    for i, region in enumerate(regions):
        bx0, by0, bx1, by1 = frac_box(region["box"], sw, sh)
        ox0 = mx + int((bx0 - cx0) / max(1, (cx1 - cx0)) * nw)
        oy0 = my + int((by0 - cy0) / max(1, (cy1 - cy0)) * nh)
        ox1 = mx + int((bx1 - cx0) / max(1, (cx1 - cx0)) * nw)
        oy1 = my + int((by1 - cy0) / max(1, (cy1 - cy0)) * nh)
        ox0, oy0 = max(mx + 2, ox0), max(my + 2, oy0)
        ox1, oy1 = min(mx + nw - 2, ox1), min(my + nh - 2, oy1)
        if ox1 - ox0 > 8 and oy1 - oy0 > 8:
            rect_outline(canvas, ox0, oy0, ox1, oy1, GOLD, 2)
        px_x = max(mx + 14, min(mx + nw - 14, ox0))
        px_y = max(my + 14, min(my + nh - 14, oy0))
        r = 12
        fill_rect(canvas, px_x - r, px_y - r, px_x + r, px_y + r, GOLD)
        rect_outline(canvas, px_x - r, px_y - r, px_x + r, px_y + r, NAVY, 2)
        draw_text(canvas, px_x - 5, px_y - 7, str(i + 1), NAVY, 2)

    # Magnifier strip, two rows: the wide melody enlargement on top, then
    # name / Pass / stamp cells. Every inset is cropped from the same
    # screenshot pixels shown above — enlarged, never re-typeset.
    strip_y = 668
    draw_text(canvas, 36, strip_y - 24, "MAGNIFIED FROM THE CAPTURE ABOVE", MUTED, 2)
    gap = 12
    wide = [r for r in regions if r.get("wide")]
    cells = [r for r in regions if not r.get("wide")]
    row_h = 128
    y = strip_y
    for region in wide:
        bx0, by0, bx1, by1 = frac_box(region["box"], sw, sh)
        inset_src = crop(shot, bx0, by0, bx1, by1)
        iw, ih, _ = inset_src
        cell_w = CANVAS - 72
        inner_w, inner_h = cell_w - 150, row_h - 10
        s = min(inner_w / iw, inner_h / ih)
        nw2, nh2 = max(1, int(iw * s)), max(1, int(ih * s))
        inset = resize_box(inset_src, nw2, nh2)
        fill_rect(canvas, 36, y, 36 + cell_w, y + row_h, NAVY_PANEL)
        rect_outline(canvas, 36, y, 36 + cell_w, y + row_h, GOLD, 2)
        paste(canvas, inset, 42, y + (row_h - nh2) // 2)
        draw_text(canvas, 36 + cell_w - 138, y + row_h // 2 - 8, region["label"], GOLD_LIGHT, 2)
        y += row_h + gap
    if cells:
        cell_w = (CANVAS - 72 - gap * (len(cells) - 1)) // len(cells)
        for i, region in enumerate(cells):
            bx0, by0, bx1, by1 = frac_box(region["box"], sw, sh)
            inset_src = crop(shot, bx0, by0, bx1, by1)
            iw, ih, _ = inset_src
            inner_w, inner_h = cell_w - 8, row_h - 32
            s = min(inner_w / iw, inner_h / ih)
            nw2, nh2 = max(1, int(iw * s)), max(1, int(ih * s))
            inset = resize_box(inset_src, nw2, nh2)
            x0 = 36 + i * (cell_w + gap)
            fill_rect(canvas, x0, y, x0 + cell_w, y + row_h, NAVY_PANEL)
            rect_outline(canvas, x0, y, x0 + cell_w, y + row_h, GOLD, 2)
            paste(canvas, inset, x0 + (cell_w - nw2) // 2, y + 4 + (inner_h - nh2) // 2)
            draw_text_centered(canvas, x0 + cell_w // 2, y + row_h - 24,
                               region["label"], GOLD_LIGHT, 2)

    draw_text_centered(canvas, CANVAS // 2, 972, cfg["footer"], MUTED, 2)
    return canvas


def placeholder_card():
    """Honest stand-in used only until the real screenshot is supplied."""
    canvas = new_image(CANVAS, CANVAS, NAVY)
    rect_outline(canvas, 10, 10, CANVAS - 10, CANVAS - 10, GOLD, 2)
    draw_text_centered(canvas, CANVAS // 2, 300, "FIRST NOTE", GOLD_LIGHT, 6)
    draw_text_centered(canvas, CANVAS // 2, 380, "SCREENSHOT NOT SUPPLIED YET", IVORY, 3)
    draw_text_centered(canvas, CANVAS // 2, 440, "PLACE THE DETAIL PASSPORT CAPTURE", MUTED, 2)
    draw_text_centered(canvas, CANVAS // 2, 470, "AT ASSETS/SCREENSHOT.PNG", MUTED, 2)
    draw_text_centered(canvas, CANVAS // 2, 500, "THEN RUN THIS PROGRAM AGAIN", MUTED, 2)
    return canvas


def main():
    here = os.path.dirname(os.path.abspath(__file__))
    cfg = dict(DEFAULT_CONFIG)
    cfg_path = os.path.join(here, "config.json")
    if os.path.exists(cfg_path):
        with open(cfg_path, "r", encoding="utf-8") as f:
            cfg.update(json.load(f))

    out_dir = os.environ.get("MAKEFUN_OUTPUT_DIR", "/output")
    os.makedirs(out_dir, exist_ok=True)
    out_path = os.path.join(out_dir, "entry.png")

    shot_path = os.path.join(here, "assets", "screenshot.png")
    jpg_path = os.path.join(here, "assets", "screenshot.jpg")
    if os.path.exists(shot_path):
        with open(shot_path, "rb") as f:
            data = f.read()
        try:
            shot = png_decode(data)
            canvas = compose(shot, cfg)
            encoded = png_encode(canvas[0], canvas[1], canvas[2])
            if len(encoded) > MAX_BYTES:
                small = resize_box(canvas, 768, 768)
                encoded = png_encode(small[0], small[1], small[2])
            if len(encoded) > MAX_BYTES:
                small = resize_box(canvas, 640, 640)
                encoded = png_encode(small[0], small[1], small[2])
        except Exception:
            # Undecodable variant (e.g. interlaced): ship the capture itself
            # if it already satisfies the gate caps.
            encoded = data if len(data) <= MAX_BYTES else None
            if encoded is None:
                raise
    elif os.path.exists(jpg_path):
        with open(jpg_path, "rb") as f:
            encoded = f.read()
        if len(encoded) > MAX_BYTES:
            raise ValueError("screenshot.jpg is over the 1 MiB gate cap; save a PNG instead")
    else:
        canvas = placeholder_card()
        encoded = png_encode(canvas[0], canvas[1], canvas[2])

    if len(encoded) > MAX_BYTES:
        raise ValueError(f"entry is {len(encoded)} bytes, over the {MAX_BYTES} cap")
    with open(out_path, "wb") as f:
        f.write(encoded)
    print(f"wrote {out_path} ({len(encoded)} bytes)")


if __name__ == "__main__":
    main()
