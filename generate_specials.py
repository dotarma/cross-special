#!/usr/bin/env python3
"""
Cross-Special — Super-HD Special Editions Windows Cursor Collection.

Generates 49 complete Super-HD Windows cursor packs (833 cursors total):

Root Standard Editions (13 packs):
  1. CrossPlus-White / CrossPlus-Black               (+)  — Architectural square cross in Solid White & Solid Black
  2. CrossPlus-Invert                                (+)  — Super-HD 1bpp Hardware XOR Invert up to 256x256 + 60 FPS .ani
  3. HyphenCross-White / HyphenCross-Black           (-)  — Wide aerodynamic horizon cross in Solid White & Solid Black
  4. StarCross-White / StarCross-Black               (✦)  — Sculpted 4-pointed astroid star with twinkling 60 FPS animations
  5. StarCross-Minimalist-White / Black              (✦)  — Stripped-back minimalist StarCross with restrained star accents
  6. CrossPixel-White / CrossPixel-Black             (+)  — Crisp HD pixel-art cursors scaled cleanly to 256x256
  7. Crossquare-White / Crossquare-Black             (▪)  — 100% square/orthogonal geometry (zero circles or round caps)

Variant Series (36 packs across all 6 solid families x White & Black):
  - NoShadows/          (Border ON,  Shadow OFF — flat crisp hairline rim, zero drop shadow)
  - NoBorders/          (Border OFF, Shadow ON  — frameless floating solid silhouette over soft drop shadow)
  - NoShadows+Borders/  (Border OFF, Shadow OFF — pure flat raw solid geometry with zero outline or shadow)

Every pack includes:
  - All 17 Windows cursor roles (13 static .cur up to 256x256 + 4 animated 60 FPS .ani up to 128x128)
  - Install.inf + zero-UAC Apply-Cursor.ps1 (with -RestoreDefault)
  - 1920x1080 animated showcase GIF & lossless PNG per family + Series Comparison showcase
"""

from __future__ import annotations

import argparse
import concurrent.futures
import io
import math
import os
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CUR_SIZES = (256, 128, 96, 64, 48, 32)
ANI_SIZES = (128, 96, 64, 48, 32)

# 1bpp Windows hardware cursor pixel states (AND / XOR truth table):
#   0 = Transparent  (AND=1, XOR=0)
#   1 = Inverted     (AND=1, XOR=1) -> ~ScreenColor
#   2 = Opaque Black (AND=0, XOR=0)
#   3 = Opaque White (AND=0, XOR=1)
TRANS = 0
INVERT = 1
BLACK = 2
WHITE = 3


@dataclass(frozen=True)
class SolidPalette:
    key: str
    label: str
    core_rgb: tuple[float, float, float]
    rim_rgb: tuple[float, float, float]
    shadow_rgb: tuple[float, float, float]
    shadow_alpha: float
    comet_rgb: tuple[float, float, float]
    comet_back_rgb: tuple[float, float, float]


@dataclass(frozen=True)
class StyleVariant:
    key: str
    subfolder: str
    label: str
    show_shadow: bool
    show_border: bool


SOLID_WHITE = SolidPalette(
    key="White",
    label="Solid White",
    core_rgb=(255.0, 255.0, 255.0),
    rim_rgb=(12.0, 14.0, 20.0),
    shadow_rgb=(0.0, 2.0, 8.0),
    shadow_alpha=0.34,
    comet_rgb=(255.0, 255.0, 255.0),
    comet_back_rgb=(12.0, 14.0, 20.0),
)

SOLID_BLACK = SolidPalette(
    key="Black",
    label="Solid Black",
    core_rgb=(12.0, 13.0, 18.0),
    rim_rgb=(255.0, 255.0, 255.0),
    shadow_rgb=(0.0, 2.0, 8.0),
    shadow_alpha=0.38,
    comet_rgb=(18.0, 20.0, 28.0),
    comet_back_rgb=(255.0, 255.0, 255.0),
)

STANDARD_VARIANT = StyleVariant("", "", "Standard", show_shadow=True, show_border=True)
VARIANT_SERIES = [
    StyleVariant("NoShadows", "NoShadows", "NoShadows", show_shadow=False, show_border=True),
    StyleVariant("NoBorders", "NoBorders", "NoBorders", show_shadow=True, show_border=False),
    StyleVariant("NoShadows+Borders", "NoShadows+Borders", "NoShadows+Borders", show_shadow=False, show_border=False),
]
ALL_VARIANTS = [STANDARD_VARIANT, *VARIANT_SERIES]


# ---------------------------------------------------------------------------
# Binary Encoders: PNG-in-CUR (32-bit RGBA), 1bpp Hardware XOR DIB, RIFF .ANI
# ---------------------------------------------------------------------------

def encode_png(img_rgba: Image.Image) -> bytes:
    buf = io.BytesIO()
    img_rgba.save(buf, format="PNG", compress_level=9, optimize=False)
    return buf.getvalue()


def encode_cur(entries: Sequence[tuple[Image.Image, tuple[int, int]]]) -> bytes:
    blobs = [encode_png(im) for im, _ in entries]
    count = len(entries)
    out = bytearray(struct.pack("<HHH", 0, 2, count))
    offset = 6 + count * 16
    for (im, (hx, hy)), blob in zip(entries, blobs):
        w, h = im.size
        bw = w if w < 256 else 0
        bh = h if h < 256 else 0
        out.extend(struct.pack("<BBBBHHII", bw, bh, 0, 0, hx, hy, len(blob), offset))
        offset += len(blob)
    for blob in blobs:
        out.extend(blob)
    return bytes(out)


def encode_1bpp_dib(grid: np.ndarray) -> bytes:
    """Encode an HxW uint8 array of {TRANS, INVERT, BLACK, WHITE} as 1bpp DIB."""
    h, w = grid.shape
    row_bytes = ((w + 31) // 32) * 4

    g = grid[::-1]
    xor_bits = (g == INVERT) | (g == WHITE)
    and_bits = (g == TRANS) | (g == INVERT)

    xor_packed = np.packbits(xor_bits, axis=1, bitorder="big")
    and_packed = np.packbits(and_bits, axis=1, bitorder="big")

    pad_cols = row_bytes - xor_packed.shape[1]
    if pad_cols > 0:
        pad = np.zeros((h, pad_cols), dtype=np.uint8)
        xor_packed = np.hstack([xor_packed, pad])
        and_packed = np.hstack([and_packed, pad])

    xor_bytes = xor_packed.tobytes()
    and_bytes = and_packed.tobytes()
    img_size = len(xor_bytes) + len(and_bytes)

    header = struct.pack(
        "<IiiHHIIiiII",
        40,
        w,
        h * 2,
        1,
        1,
        0,
        img_size,
        0, 0,
        0, 0,
    )
    palette = struct.pack("<BBBBBBBB", 0, 0, 0, 0, 255, 255, 255, 0)
    return header + palette + xor_bytes + and_bytes


def encode_cur_1bpp(entries: Sequence[tuple[np.ndarray, tuple[int, int]]]) -> bytes:
    dibs = [encode_1bpp_dib(grid) for grid, _ in entries]
    count = len(entries)
    out = bytearray(struct.pack("<HHH", 0, 2, count))
    offset = 6 + count * 16
    for (grid, (hx, hy)), dib in zip(entries, dibs):
        h, w = grid.shape
        bw = w if w < 256 else 0
        bh = h if h < 256 else 0
        out.extend(struct.pack("<BBBBHHII", bw, bh, 2, 0, hx, hy, len(dib), offset))
        offset += len(dib)
    for dib in dibs:
        out.extend(dib)
    return bytes(out)


def riff_chunk(fourcc: bytes, payload: bytes) -> bytes:
    pad = b"\x00" if (len(payload) & 1) else b""
    return fourcc + struct.pack("<I", len(payload)) + payload + pad


def encode_ani(frames: Sequence[bytes], jif_rate: int = 1, name: str = "Cross-Special", author: str = "Cross-Special") -> bytes:
    n = len(frames)
    anih_payload = struct.pack("<9I", 36, n, n, 0, 0, 32, 1, jif_rate, 0x1)
    info = riff_chunk(
        b"LIST",
        b"INFO"
        + riff_chunk(b"INAM", name.encode("ascii") + b"\x00")
        + riff_chunk(b"IART", author.encode("ascii") + b"\x00"),
    )
    fram = bytearray(b"fram")
    for cur in frames:
        fram.extend(riff_chunk(b"icon", cur))
    body = b"ACON" + info + riff_chunk(b"anih", anih_payload) + riff_chunk(b"LIST", bytes(fram))
    return b"RIFF" + struct.pack("<I", len(body)) + body


# ---------------------------------------------------------------------------
# Exact Analytical SDF Primitives (Logical [-16, +16] Coordinate Space)
# ---------------------------------------------------------------------------

_GRID_CACHE: dict[int, tuple[np.ndarray, np.ndarray, float]] = {}


def get_grid(size: int) -> tuple[np.ndarray, np.ndarray, float]:
    if size not in _GRID_CACHE:
        scale = size / 32.0
        c = size / 2.0 - 0.5
        p = np.arange(size, dtype=np.float32)
        lx = ((p[None, :] - c) / scale).astype(np.float32)
        ly = ((p[:, None] - c) / scale).astype(np.float32)
        _GRID_CACHE[size] = (lx, ly, scale)
    return _GRID_CACHE[size]


def smoothstep(edge0: float, edge1: float, x: np.ndarray) -> np.ndarray:
    t = np.clip((x - edge0) / (edge1 - edge0), 0.0, 1.0)
    return t * t * (3.0 - 2.0 * t)


def sd_capsule(lx: np.ndarray, ly: np.ndarray, x0: float, y0: float, x1: float, y1: float, r: float) -> np.ndarray:
    pax, pay = lx - x0, ly - y0
    bax, bay = x1 - x0, y1 - y0
    denom = bax * bax + bay * bay
    if denom < 1e-12:
        return np.hypot(pax, pay) - r
    h = np.clip((pax * bax + pay * bay) / denom, 0.0, 1.0)
    return np.hypot(pax - bax * h, pay - bay * h) - r


def sd_rbox(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, hx: float, hy: float, r: float = 0.0) -> np.ndarray:
    qx = np.abs(lx - cx) - (hx - r)
    qy = np.abs(ly - cy) - (hy - r)
    return np.hypot(np.maximum(qx, 0.0), np.maximum(qy, 0.0)) + np.minimum(np.maximum(qx, qy), 0.0) - r


def sd_circle(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, r: float) -> np.ndarray:
    return np.hypot(lx - cx, ly - cy) - r


def sd_ring(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, r: float, half_t: float) -> np.ndarray:
    return np.abs(np.hypot(lx - cx, ly - cy) - r) - half_t


def sd_union(*sdfs: np.ndarray) -> np.ndarray:
    res = sdfs[0]
    for d in sdfs[1:]:
        res = np.minimum(res, d)
    return res


def sd_sub(d_base: np.ndarray, d_cut: np.ndarray) -> np.ndarray:
    return np.maximum(d_base, -d_cut)


def rot_xy(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, angle_rad: float) -> tuple[np.ndarray, np.ndarray]:
    ca, sa = math.cos(angle_rad), math.sin(angle_rad)
    rx, ry = lx - cx, ly - cy
    return rx * ca + ry * sa, -rx * sa + ry * ca


def sd_chevron(lx: np.ndarray, ly: np.ndarray, tip_x: float, tip_y: float, dx: float, dy: float, wing: float, r: float) -> np.ndarray:
    mag = math.hypot(dx, dy)
    ux, uy = dx / mag, dy / mag
    px, py = -uy, ux
    return np.minimum(
        sd_capsule(lx, ly, tip_x, tip_y, tip_x - ux * wing + px * wing, tip_y - uy * wing + py * wing, r),
        sd_capsule(lx, ly, tip_x, tip_y, tip_x - ux * wing - px * wing, tip_y - uy * wing - py * wing, r),
    )


# ---------------------------------------------------------------------------
# 100% Square / Orthogonal SDF Primitives (Crossquare — Zero Round Geometry!)
# ---------------------------------------------------------------------------

def sd_sq_box(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, hx: float, hy: float) -> np.ndarray:
    return sd_rbox(lx, ly, cx, cy, hx, hy, 0.0)


def sd_sq_seg(lx: np.ndarray, ly: np.ndarray, x0: float, y0: float, x1: float, y1: float, half_t: float) -> np.ndarray:
    """Oriented sharp rectangle connecting (x0, y0) to (x1, y1) with flat 90-degree square end-caps."""
    cx, cy = 0.5 * (x0 + x1), 0.5 * (y0 + y1)
    dx, dy = x1 - x0, y1 - y0
    length = math.hypot(dx, dy)
    if length < 1e-9:
        return sd_sq_box(lx, ly, cx, cy, half_t, half_t)
    ang = math.atan2(dy, dx)
    rx, ry = rot_xy(lx, ly, cx, cy, ang)
    return sd_rbox(rx, ry, 0.0, 0.0, length * 0.5 + half_t, half_t, 0.0)


def sd_sq_chevron(lx: np.ndarray, ly: np.ndarray, tip_x: float, tip_y: float, dx: float, dy: float, wing: float, half_t: float) -> np.ndarray:
    """Razor-sharp 90-degree square-capped arrowhead chevron (zero rounded caps)."""
    mag = math.hypot(dx, dy)
    ux, uy = dx / mag, dy / mag
    px, py = -uy, ux
    return np.minimum(
        sd_sq_seg(lx, ly, tip_x, tip_y, tip_x - ux * wing + px * wing, tip_y - uy * wing + py * wing, half_t),
        sd_sq_seg(lx, ly, tip_x, tip_y, tip_x - ux * wing - px * wing, tip_y - uy * wing - py * wing, half_t),
    )


def sd_sq_ring(lx: np.ndarray, ly: np.ndarray, cx: float, cy: float, half_size: float, half_t: float) -> np.ndarray:
    """Hollow square frame with crisp 90-degree corners."""
    outer = sd_sq_box(lx, ly, cx, cy, half_size + half_t, half_size + half_t)
    inner = sd_sq_box(lx, ly, cx, cy, half_size - half_t, half_size - half_t)
    return sd_sub(outer, inner)


def sd_sq_question_mark(lx: np.ndarray, ly: np.ndarray, bx: float, by: float, t: float = 0.74) -> np.ndarray:
    """100% orthogonal squared-off question mark with a crisp square dot."""
    return sd_union(
        sd_sq_box(lx, ly, bx, by - 4.4, 2.55, t),        # Top horizontal bar
        sd_sq_box(lx, ly, bx - 1.85, by - 3.6, t, 1.5),  # Left top hook serif
        sd_sq_box(lx, ly, bx + 1.85, by - 2.3, t, 2.75), # Right vertical bar
        sd_sq_box(lx, ly, bx + 0.92, by - 0.25, 1.65, t),# Middle inward bar
        sd_sq_box(lx, ly, bx, by + 0.95, t, 1.45),       # Short vertical stem
        sd_sq_box(lx, ly, bx, by + 4.15, t * 1.12, t * 1.12),  # Square dot!
    )


def sd_sq_pin_badge(lx: np.ndarray, ly: np.ndarray, px: float = 7.0, py: float = 4.2) -> np.ndarray:
    """100% geometric square map pin: hollow square head + crisp squared V-tip."""
    head = sd_sq_ring(lx, ly, px, py, 2.45, 1.05)
    left_v = sd_sq_seg(lx, ly, px - 2.5, py + 2.8, px, py + 7.2, 0.85)
    right_v = sd_sq_seg(lx, ly, px + 2.5, py + 2.8, px, py + 7.2, 0.85)
    center_tip = sd_sq_seg(lx, ly, px, py + 3.0, px, py + 7.2, 0.88)
    return sd_union(head, left_v, right_v, center_tip)


def sd_sq_person_badge(lx: np.ndarray, ly: np.ndarray, ux: float = 6.8, uy: float = 3.2) -> np.ndarray:
    """100% geometric square person badge: square head + sharp rectangular shoulders."""
    head = sd_sq_box(lx, ly, ux, uy, 2.15, 2.15)
    body = sd_sq_box(lx, ly, ux, uy + 5.75, 4.15, 2.15)
    collar = sd_sq_box(lx, ly, ux, uy + 3.45, 2.75, 0.75)
    return sd_union(head, body, collar)


# ---------------------------------------------------------------------------
# Emblem & Badge Primitives (CrossPlus | HyphenCross | StarCross)
# ---------------------------------------------------------------------------

def sd_star4(
    lx: np.ndarray,
    ly: np.ndarray,
    cx: float = 0.0,
    cy: float = 0.0,
    radius: float = 11.0,
    concavity: float = 0.94,
    angle_rad: float = 0.0,
) -> np.ndarray:
    if abs(angle_rad) > 1e-6:
        rx, ry = rot_xy(lx, ly, cx, cy, angle_rad)
    else:
        rx, ry = lx - cx, ly - cy
    ax = np.abs(rx)
    ay = np.abs(ry)
    d_sq = sd_rbox(ax, ay, 0.0, 0.0, radius, radius, 0.0)
    r_cut = radius * concavity
    d_cut = np.hypot(ax - radius, ay - radius) - r_cut
    return np.maximum(d_sq, -d_cut)


def sd_plus_cross(
    lx: np.ndarray,
    ly: np.ndarray,
    cx: float = 0.0,
    cy: float = 0.0,
    arm: float = 9.4,
    half_t: float = 1.15,
    corner_r: float = 0.35,
    angle_rad: float = 0.0,
) -> np.ndarray:
    if abs(angle_rad) > 1e-6:
        rx, ry = rot_xy(lx, ly, cx, cy, angle_rad)
    else:
        rx, ry = lx - cx, ly - cy
    return np.minimum(
        sd_rbox(rx, ry, 0.0, 0.0, arm, half_t, corner_r),
        sd_rbox(rx, ry, 0.0, 0.0, half_t, arm, corner_r),
    )


def sd_hyphen_cross(
    lx: np.ndarray,
    ly: np.ndarray,
    cx: float = 0.0,
    cy: float = 0.0,
    h_arm: float = 11.0,
    v_arm: float = 5.2,
    gap: float = 2.6,
    h_rad: float = 1.05,
    v_rad: float = 0.65,
    angle_rad: float = 0.0,
) -> np.ndarray:
    if abs(angle_rad) > 1e-6:
        rx, ry = rot_xy(lx, ly, cx, cy, angle_rad)
    else:
        rx, ry = lx - cx, ly - cy
    return sd_union(
        sd_capsule(rx, ry, -h_arm, 0.0, -gap, 0.0, h_rad),
        sd_capsule(rx, ry, gap, 0.0, h_arm, 0.0, h_rad),
        sd_capsule(rx, ry, 0.0, -v_arm, 0.0, -gap, v_rad),
        sd_capsule(rx, ry, 0.0, gap, 0.0, v_arm, v_rad),
        sd_circle(rx, ry, 0.0, 0.0, 0.85),
    )


def sd_question_mark(lx: np.ndarray, ly: np.ndarray, bx: float, by: float, r: float = 0.72) -> np.ndarray:
    ax, ay = bx, by - 2.35
    dx, dy = lx - ax, ly - ay
    ang = np.degrees(np.arctan2(dy, dx))
    in_arc = (ang <= 45.0) | (ang >= 165.0)
    clamped = np.where(in_arc, ang, np.where(ang > 105.0, 165.0, 45.0))
    cl_rad = np.radians(clamped)
    d_arc = np.hypot(lx - (ax + 2.15 * np.cos(cl_rad)), ly - (ay + 2.15 * np.sin(cl_rad))) - r
    ex = ax + 2.15 * math.cos(math.radians(45.0))
    ey = ay + 2.15 * math.sin(math.radians(45.0))
    return sd_union(
        d_arc,
        sd_capsule(lx, ly, ex, ey, bx, by + 0.15, r),
        sd_capsule(lx, ly, bx, by + 0.15, bx, by + 1.55, r),
        sd_circle(lx, ly, bx, by + 3.95, r * 1.12),
    )


def sd_pin_badge(lx: np.ndarray, ly: np.ndarray, px: float = 7.0, py: float = 4.4) -> np.ndarray:
    head = sd_circle(lx, ly, px, py, 3.55)
    tail = sd_capsule(lx, ly, px, py + 1.4, px, py + 7.1, 0.92)
    l_s = sd_capsule(lx, ly, px - 2.55, py + 1.8, px, py + 7.1, 0.82)
    r_s = sd_capsule(lx, ly, px + 2.55, py + 1.8, px, py + 7.1, 0.82)
    return sd_sub(sd_union(head, tail, l_s, r_s), sd_circle(lx, ly, px, py, 1.42))


def sd_person_badge(lx: np.ndarray, ly: np.ndarray, ux: float = 6.8, uy: float = 3.4) -> np.ndarray:
    head = sd_circle(lx, ly, ux, uy, 2.32)
    sh = np.hypot((lx - ux) / 4.35, (ly - (uy + 7.2)) / 3.8) * 3.8 - 3.8
    sh = np.maximum(sh, ly - (uy + 7.4))
    sh = np.maximum(sh, (uy + 3.6) - ly)
    return sd_union(head, sh)


# ---------------------------------------------------------------------------
# Super-HD Compositors (Solid SDF | CrossPixel HD | Square Comet | 1bpp XOR)
# ---------------------------------------------------------------------------

def alpha_over(
    dst_rgb: np.ndarray,
    dst_a: np.ndarray,
    src_rgb: tuple[float, float, float] | np.ndarray,
    src_a: np.ndarray,
) -> tuple[np.ndarray, np.ndarray]:
    sa = np.clip(src_a, 0.0, 1.0)[..., None]
    da = np.clip(dst_a, 0.0, 1.0)[..., None]
    out_a = sa + da * (1.0 - sa)
    s_rgb = np.array(src_rgb, dtype=np.float32)[None, None, :] if isinstance(src_rgb, tuple) else src_rgb
    out_pre = s_rgb * sa + dst_rgb * da * (1.0 - sa)
    out_rgb = np.where(out_a > 1e-6, out_pre / np.maximum(out_a, 1e-6), 0.0)
    return out_rgb, out_a[..., 0]


def comet_arc(
    lx: np.ndarray,
    ly: np.ndarray,
    size: int,
    radius: float,
    half_t: float,
    head_deg: float,
    tail_deg: float = 215.0,
    track_alpha: float = 0.14,
) -> tuple[np.ndarray, np.ndarray]:
    scale = size / 32.0
    aa = 0.65 / scale
    r = np.hypot(lx, ly)
    ring_cov = smoothstep(half_t + aa, half_t - aa, np.abs(r - radius))
    ring_rim = smoothstep(half_t + 0.72 + aa, half_t + 0.72 - aa, np.abs(r - radius))
    ang = np.degrees(np.arctan2(lx, -ly)) % 360.0
    behind = (head_deg - ang) % 360.0
    in_tail = behind <= tail_deg
    norm = np.clip(1.0 - behind / tail_deg, 0.0, 1.0)
    tail_s = np.where(in_tail, norm ** 1.55, 0.0)

    hr = math.radians(head_deg)
    hx_t, hy_t = radius * math.sin(hr), -radius * math.cos(hr)
    d_cap = np.hypot(lx - hx_t, ly - hy_t)
    head_cap = smoothstep(half_t * 1.12 + aa, half_t * 1.12 - aa, d_cap)
    head_rim = smoothstep(half_t * 1.12 + 0.72 + aa, half_t * 1.12 + 0.72 - aa, d_cap)

    core_a = np.maximum(ring_cov * np.maximum(tail_s * 0.96, track_alpha), head_cap * 0.98)
    rim_a = np.maximum(ring_rim * np.maximum(tail_s * 0.75, track_alpha * 0.65), head_rim * 0.85)
    return core_a.astype(np.float32), rim_a.astype(np.float32)


def sq_comet_arc(
    lx: np.ndarray,
    ly: np.ndarray,
    size: int,
    radius: float,
    half_t: float,
    head_u: float,
    tail_frac: float = 0.60,
    track_alpha: float = 0.14,
) -> tuple[np.ndarray, np.ndarray]:
    """60 FPS glowing comet sliding seamlessly around a crisp 90-degree square perimeter!"""
    scale = size / 32.0
    aa = 0.62 / scale
    perim = 8.0 * radius

    # Exact square-ring distance (chebyshev metric for crisp square outline)
    d_ring = np.abs(np.maximum(np.abs(lx), np.abs(ly)) - radius)
    ring_cov = smoothstep(half_t + aa, half_t - aa, d_ring)
    ring_rim = smoothstep(half_t + 0.72 + aa, half_t + 0.72 - aa, d_ring)

    # Continuous clockwise perimeter coordinate s in [0, 8R) starting at top-center (0, -R)
    ax, ay = np.abs(lx), np.abs(ly)
    s_top = np.where(lx >= 0.0, lx, perim + lx)
    s_right = radius + (ly + radius)
    s_bot = 3.0 * radius + (radius - lx)
    s_left = 5.0 * radius + (radius - ly)

    s = np.where(
        ay >= ax,
        np.where(ly < 0.0, s_top, s_bot),
        np.where(lx >= 0.0, s_right, s_left),
    )

    head_s = (head_u % 1.0) * perim
    tail_len = tail_frac * perim
    behind = (head_s - s) % perim
    in_tail = behind <= tail_len
    norm = np.clip(1.0 - behind / tail_len, 0.0, 1.0)
    tail_s = np.where(in_tail, norm ** 1.55, 0.0)

    # Exact square head-cap coordinates along perimeter
    if head_s < radius:
        hx_t, hy_t = head_s, -radius
    elif head_s < 3.0 * radius:
        hx_t, hy_t = radius, -radius + (head_s - radius)
    elif head_s < 5.0 * radius:
        hx_t, hy_t = radius - (head_s - 3.0 * radius), radius
    elif head_s < 7.0 * radius:
        hx_t, hy_t = -radius, radius - (head_s - 5.0 * radius)
    else:
        hx_t, hy_t = -radius + (head_s - 7.0 * radius), -radius

    d_cap = sd_sq_box(lx, ly, hx_t, hy_t, half_t * 1.15, half_t * 1.15)
    head_cap = smoothstep(aa, -aa, d_cap)
    head_rim = smoothstep(0.72 + aa, 0.72 - aa, d_cap)

    core_a = np.maximum(ring_cov * np.maximum(tail_s * 0.96, track_alpha), head_cap * 0.98)
    rim_a = np.maximum(ring_rim * np.maximum(tail_s * 0.75, track_alpha * 0.65), head_rim * 0.85)
    return core_a.astype(np.float32), rim_a.astype(np.float32)


def sd_tapered_comet_xor(
    lx: np.ndarray,
    ly: np.ndarray,
    radius: float,
    max_half_t: float,
    min_half_t: float,
    head_deg: float,
    tail_deg: float = 220.0,
) -> np.ndarray:
    """Analytical tapered solid comet arc SDF for razor-sharp 1bpp hardware XOR animations!"""
    r = np.hypot(lx, ly)
    ang = np.degrees(np.arctan2(lx, -ly)) % 360.0
    behind = (head_deg - ang) % 360.0
    in_tail = behind <= tail_deg
    norm = np.clip(1.0 - behind / tail_deg, 0.0, 1.0)
    local_ht = min_half_t + (max_half_t - min_half_t) * (norm ** 1.15)
    d_arc = np.where(in_tail, np.abs(r - radius) - local_ht, 100.0)
    hr = math.radians(head_deg)
    d_head = np.hypot(lx - radius * math.sin(hr), ly + radius * math.cos(hr)) - max_half_t * 1.12
    return np.minimum(d_arc, d_head)


def sd_sq_tapered_comet_xor(
    lx: np.ndarray,
    ly: np.ndarray,
    radius: float,
    max_half_t: float,
    min_half_t: float,
    head_u: float,
    tail_frac: float = 0.60,
) -> np.ndarray:
    """100% Square-perimeter tapered comet SDF for Crossquare-Invert 1bpp hardware XOR!"""
    perim = 8.0 * radius
    d_ring = np.abs(np.maximum(np.abs(lx), np.abs(ly)) - radius)
    ax, ay = np.abs(lx), np.abs(ly)
    s_top = np.where(lx >= 0.0, lx, perim + lx)
    s_right = radius + (ly + radius)
    s_bot = 3.0 * radius + (radius - lx)
    s_left = 5.0 * radius + (radius - ly)
    s = np.where(ay >= ax, np.where(ly < 0.0, s_top, s_bot), np.where(lx >= 0.0, s_right, s_left))

    head_s = (head_u % 1.0) * perim
    tail_len = tail_frac * perim
    behind = (head_s - s) % perim
    in_tail = behind <= tail_len
    norm = np.clip(1.0 - behind / tail_len, 0.0, 1.0)
    local_ht = min_half_t + (max_half_t - min_half_t) * (norm ** 1.15)
    d_track = np.where(in_tail, d_ring - local_ht, 100.0)

    if head_s < radius:
        hx_t, hy_t = head_s, -radius
    elif head_s < 3.0 * radius:
        hx_t, hy_t = radius, -radius + (head_s - radius)
    elif head_s < 5.0 * radius:
        hx_t, hy_t = radius - (head_s - 3.0 * radius), radius
    elif head_s < 7.0 * radius:
        hx_t, hy_t = -radius, radius - (head_s - 5.0 * radius)
    else:
        hx_t, hy_t = -radius + (head_s - 7.0 * radius), -radius

    d_head = sd_sq_box(lx, ly, hx_t, hy_t, max_half_t * 1.15, max_half_t * 1.15)
    return np.minimum(d_track, d_head)


def shade_solid_sdf(
    size: int,
    d_body: np.ndarray,
    d_shadow: np.ndarray,
    pal: SolidPalette,
    variant: StyleVariant = STANDARD_VARIANT,
    comet: tuple[np.ndarray, np.ndarray] | None = None,
    rim_width: float = 0.82,
) -> Image.Image:
    _, _, scale = get_grid(size)
    aa = 0.60 / scale
    rim_w = max(rim_width, 0.92 / scale)

    rgb = np.zeros((size, size, 3), dtype=np.float32)
    alpha = np.zeros((size, size), dtype=np.float32)

    # 1) Optional soft ambient drop shadow
    if variant.show_shadow:
        sigma = 1.55
        base_off = rim_w * 0.5 if variant.show_border else 0.0
        ds = np.maximum(d_shadow - base_off, 0.0)
        sh_a = pal.shadow_alpha * np.exp(-(ds * ds) / (2.0 * sigma * sigma))
        sh_a = np.where(sh_a > 0.012, sh_a, 0.0)
        rgb, alpha = alpha_over(rgb, alpha, pal.shadow_rgb, sh_a)

    # 2) Optional monochrome solid comet trail
    if comet is not None:
        c_core, c_rim = comet
        if variant.show_border:
            rgb, alpha = alpha_over(rgb, alpha, pal.comet_back_rgb, c_rim)
        rgb, alpha = alpha_over(rgb, alpha, pal.comet_rgb, c_core)

    # 3) Optional razor-sharp opposite-polarity hairline rim
    if variant.show_border:
        rim_cov = smoothstep(rim_w + aa, rim_w - aa, d_body)
        rgb, alpha = alpha_over(rgb, alpha, pal.rim_rgb, rim_cov)

    # 4) Pure crisp solid core fill
    core_cov = smoothstep(aa, -aa, d_body)
    rgb, alpha = alpha_over(rgb, alpha, pal.core_rgb, core_cov)

    rgba = np.empty((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


def _dilate_8(mask: np.ndarray) -> np.ndarray:
    """Fast 3x3 8-connected binary dilation for authentic watertight 1px pixel-art borders."""
    p = np.pad(mask, 1, mode="constant", constant_values=False)
    h, w = mask.shape
    out = np.zeros_like(mask)
    for dy in range(3):
        for dx in range(3):
            out |= p[dy:dy + h, dx:dx + w]
    return out


def shade_pixel_hd(
    size: int,
    core_mask_32: np.ndarray,
    pal: SolidPalette,
    variant: StyleVariant = STANDARD_VARIANT,
    comet_tiers_32: np.ndarray | None = None,
) -> Image.Image:
    """
    Renders razor-sharp HD Pixel Art on a crisp 32x32 logical pixel grid (zero blur!),
    with authentic 1px 8-connected pixel outline, crisp (+1, +1) stepped pixel shadow,
    and exact Nearest-Neighbor scaling up to 256x256 (8x8 pixel blocks!).
    """
    g_sz = 32
    rgb = np.zeros((g_sz, g_sz, 3), dtype=np.float32)
    alpha = np.zeros((g_sz, g_sz), dtype=np.float32)

    rim_mask = _dilate_8(core_mask_32) & (~core_mask_32) if variant.show_border else np.zeros_like(core_mask_32)
    solid_sil = core_mask_32 | rim_mask

    if comet_tiers_32 is not None:
        comet_solid = comet_tiers_32 >= 0.40
        comet_rim = (_dilate_8(comet_solid) & (~comet_solid) & (~solid_sil)) if variant.show_border else np.zeros_like(core_mask_32)
    else:
        comet_solid = np.zeros_like(core_mask_32)
        comet_rim = np.zeros_like(core_mask_32)

    # 1) Optional crisp (+1, +1) stepped pixel-art drop shadow
    if variant.show_shadow:
        full_sil = solid_sil | comet_solid | comet_rim
        sh_mask = np.zeros_like(full_sil)
        sh_mask[1:, 1:] = full_sil[:-1, :-1]
        sh_a = np.where(sh_mask, pal.shadow_alpha, 0.0).astype(np.float32)
        rgb, alpha = alpha_over(rgb, alpha, pal.shadow_rgb, sh_a)

    # 2) Optional pixel-art stepped comet trail
    if comet_tiers_32 is not None:
        if variant.show_border:
            rgb, alpha = alpha_over(rgb, alpha, pal.comet_back_rgb, comet_rim.astype(np.float32) * 0.85)
        rgb, alpha = alpha_over(rgb, alpha, pal.comet_rgb, comet_tiers_32)

    # 3) Optional crisp 1px pixel-art border
    if variant.show_border:
        rgb, alpha = alpha_over(rgb, alpha, pal.rim_rgb, rim_mask.astype(np.float32))

    # 4) Pure hard-pixel solid core fill
    rgb, alpha = alpha_over(rgb, alpha, pal.core_rgb, core_mask_32.astype(np.float32))

    rgba = np.empty((g_sz, g_sz, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)
    im32 = Image.fromarray(rgba, mode="RGBA")
    if size == 32:
        return im32
    return im32.resize((size, size), Image.Resampling.NEAREST)


def pixel_comet_32(head_deg: float, radius: float = 11.4, tail_deg: float = 215.0) -> np.ndarray:
    """Quantized 4-tier pixel-art orbital comet on the crisp 32x32 grid."""
    lx, ly, _ = get_grid(32)
    r = np.hypot(lx, ly)
    on_ring = np.abs(r - radius) <= 0.72
    ang = np.degrees(np.arctan2(lx, -ly)) % 360.0
    behind = (head_deg - ang) % 360.0
    in_tail = on_ring & (behind <= tail_deg)
    norm = np.clip(1.0 - behind / tail_deg, 0.0, 1.0)
    # Quantize into 4 discrete pixel-art intensity steps (no murky gradients!)
    tiers = np.where(
        ~in_tail,
        0.0,
        np.where(norm > 0.72, 1.0, np.where(norm > 0.45, 0.72, np.where(norm > 0.22, 0.44, 0.22))),
    )
    hr = math.radians(head_deg)
    hx_t, hy_t = radius * math.sin(hr), -radius * math.cos(hr)
    head_px = (np.abs(lx - hx_t) <= 0.95) & (np.abs(ly - hy_t) <= 0.95)
    return np.maximum(tiers, head_px.astype(np.float32)).astype(np.float32)


def hotspot_px(size: int, lx: float = 0.0, ly: float = 0.0) -> tuple[int, int]:
    scale = size / 32.0
    c = size / 2.0 - 0.5
    return (
        max(0, min(size - 1, int(round(c + lx * scale)))),
        max(0, min(size - 1, int(round(c + ly * scale)))),
    )


def sh_xy(size: int, dx: float = 0.50, dy: float = 0.95) -> tuple[np.ndarray, np.ndarray]:
    lx, ly, _ = get_grid(size)
    return lx - dx, ly - dy


# ---------------------------------------------------------------------------
# Family-Specific Cursor Shape Builders (All 7 Families!)
# ---------------------------------------------------------------------------

def render_crosspixel(
    role_key: str,
    size: int,
    pal: SolidPalette,
    variant: StyleVariant,
    frame: int = 0,
    total: int = 1,
) -> tuple[Image.Image, tuple[int, int]]:
    """Artisan HD Pixel-Art Cross (+) evaluated cleanly on 32x32 logical grid, scaled NEAREST up to 256px."""
    lx, ly, _ = get_grid(32)
    t = frame / max(1, total)

    def px_cross(cx=0.0, cy=0.0, arm=9.5, ht=1.05, ang=0.0):
        return sd_plus_cross(lx, ly, cx, cy, arm=arm, half_t=ht, corner_r=0.0, angle_rad=ang) <= 0.0

    if role_key == "normal":
        mask = px_cross(0, 0, arm=9.6, ht=1.12)
        return shade_pixel_hd(size, mask, pal, variant), hotspot_px(size, 0, 0)

    if role_key == "precision":
        d = sd_union(
            sd_sq_box(lx, ly, -7.2, 0, 4.4, 0.55),
            sd_sq_box(lx, ly, 7.2, 0, 4.4, 0.55),
            sd_sq_box(lx, ly, 0, -7.2, 0.55, 4.4),
            sd_sq_box(lx, ly, 0, 7.2, 0.55, 4.4),
            sd_sq_box(lx, ly, 0, 0, 0.65, 0.65),
        )
        return shade_pixel_hd(size, d <= 0.0, pal, variant), hotspot_px(size, 0, 0)

    if role_key == "text":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 0.85, 10.2),
            sd_sq_box(lx, ly, 0, -10.2, 3.8, 0.85),
            sd_sq_box(lx, ly, 0, 10.2, 3.8, 0.85),
            sd_sq_box(lx, ly, 0, 0, 3.2, 0.85),
        )
        return shade_pixel_hd(size, d <= 0.0, pal, variant), hotspot_px(size, 0, 0)

    if role_key == "unavailable":
        d = sd_union(
            sd_ring(lx, ly, 0, 0, 9.6, 1.05),
            sd_plus_cross(lx, ly, 0, 0, arm=6.0, half_t=0.95, corner_r=0.0, angle_rad=math.pi / 4.0),
        )
        return shade_pixel_hd(size, d <= 0.0, pal, variant), hotspot_px(size, 0, 0)

    if role_key == "vertical":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 0.92, 10.4),
            sd_sq_chevron(lx, ly, 0, -11.4, 0, -1, 3.8, 0.85),
            sd_sq_chevron(lx, ly, 0, 11.4, 0, 1, 3.8, 0.85),
            sd_sq_box(lx, ly, 0, 0, 4.4, 0.92),
        )
        return shade_pixel_hd(size, d <= 0.0, pal, variant), hotspot_px(size, 0, 0)

    if role_key == "horizontal":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 10.6, 0.92),
            sd_sq_chevron(lx, ly, -11.6, 0, -1, 0, 3.8, 0.85),
            sd_sq_chevron(lx, ly, 11.6, 0, 1, 0, 3.8, 0.85),
            sd_sq_box(lx, ly, 0, 0, 0.92, 4.4),
        )
        return shade_pixel_hd(size, d <= 0.0, pal, variant), hotspot_px(size, 0, 0)

    if role_key in ("diagonal1", "diagonal2"):
        s = 1.0 if role_key == "diagonal1" else -1.0
        d = sd_union(
            sd_sq_seg(lx, ly, -8.2 * s, -8.2, 8.2 * s, 8.2, 0.95),
            sd_sq_chevron(lx, ly, -9.4 * s, -9.4, -1.0 * s, -1.0, 3.8, 0.88),
            sd_sq_chevron(lx, ly, 9.4 * s, 9.4, 1.0 * s, 1.0, 3.8, 0.88),
            sd_sq_seg(lx, ly, -3.5 * s, 3.5, 3.5 * s, -3.5, 0.85),
        )
        return shade_pixel_hd(size, d <= 0.0, pal, variant), hotspot_px(size, 0, 0)

    if role_key == "move":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 10.2, 0.90),
            sd_sq_box(lx, ly, 0, 0, 0.90, 10.2),
            sd_sq_chevron(lx, ly, -11.2, 0, -1, 0, 3.4, 0.85),
            sd_sq_chevron(lx, ly, 11.2, 0, 1, 0, 3.4, 0.85),
            sd_sq_chevron(lx, ly, 0, -11.2, 0, -1, 3.4, 0.85),
            sd_sq_chevron(lx, ly, 0, 11.2, 0, 1, 3.4, 0.85),
        )
        return shade_pixel_hd(size, d <= 0.0, pal, variant), hotspot_px(size, 0, 0)

    if role_key == "alternate":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0.4, 0.95, 10.2),
            sd_sq_chevron(lx, ly, 0, -11.2, 0, -1, 4.6, 0.92),
            sd_sq_box(lx, ly, 0, 3.0, 5.4, 0.95),
        )
        return shade_pixel_hd(size, d <= 0.0, pal, variant), hotspot_px(size, 0, -11.2)

    if role_key == "handwriting":
        barrel = sd_sq_seg(lx, ly, -6.2, 6.2, 7.8, -7.8, 1.55)
        nib = sd_sq_seg(lx, ly, -10.4, 10.4, -5.8, 5.8, 0.82)
        collar = sd_sq_seg(lx, ly, 2.8, -6.8, 6.8, -2.8, 0.72)
        acc = sd_plus_cross(lx, ly, -7.2, -5.2, arm=2.7, half_t=0.68, corner_r=0.0)
        d = sd_union(sd_sub(sd_union(barrel, nib), collar), acc)
        return shade_pixel_hd(size, d <= 0.0, pal, variant), hotspot_px(size, -10.4, 10.4)

    if role_key in ("pin", "person"):
        hx, hy = -3.8, -4.2
        emblem = sd_plus_cross(lx, ly, hx, hy, arm=6.5, half_t=1.02, corner_r=0.0)
        badge = sd_sq_pin_badge(lx, ly) if role_key == "pin" else sd_sq_person_badge(lx, ly)
        return shade_pixel_hd(size, sd_union(emblem, badge) <= 0.0, pal, variant), hotspot_px(size, hx, hy)

    if role_key == "working":
        head_deg = (t * 360.0) % 360.0
        mask = px_cross(0, 0, arm=6.4, ht=1.02)
        cm = pixel_comet_32(head_deg, radius=11.3, tail_deg=220.0)
        return shade_pixel_hd(size, mask, pal, variant, comet_tiers_32=cm), hotspot_px(size, 0, 0)

    if role_key == "busy":
        sine_ease = 0.5 * (1.0 - math.cos(math.pi * t))
        u = 0.28 * t + 0.72 * sine_ease
        angle = u * (math.pi / 2.0)
        arm = 8.0 - 0.6 * math.sin(2.0 * angle)
        c = sd_plus_cross(lx, ly, 0, 0, arm=arm, half_t=1.05, corner_r=0.0, angle_rad=angle)
        pips = [sd_sq_box(lx, ly, sx_i * 10.6, sy_i * 10.6, 0.95, 0.95) for sx_i in (-1, 1) for sy_i in (-1, 1)]
        return shade_pixel_hd(size, sd_union(c, *pips) <= 0.0, pal, variant), hotspot_px(size, 0, 0)

    if role_key == "link":
        breath = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))
        dist = round(11.2 - 1.8 * breath)
        leg = 3.6
        c = sd_plus_cross(lx, ly, 0, 0, arm=6.2, half_t=1.02, corner_r=0.0)
        parts = [c]
        for sx_i in (-1, 1):
            for sy_i in (-1, 1):
                parts.append(sd_sq_seg(lx, ly, sx_i * dist, sy_i * dist, sx_i * (dist - leg), sy_i * dist, 0.78))
                parts.append(sd_sq_seg(lx, ly, sx_i * dist, sy_i * dist, sx_i * dist, sy_i * (dist - leg), 0.78))
        return shade_pixel_hd(size, sd_union(*parts) <= 0.0, pal, variant), hotspot_px(size, 0, 0)

    if role_key == "help":
        hx, hy = -3.8, -4.2
        bob = round(-1.2 * math.sin(2.0 * math.pi * t))
        d = sd_union(
            sd_plus_cross(lx, ly, hx, hy, arm=6.5, half_t=1.02, corner_r=0.0),
            sd_sq_question_mark(lx, ly, 7.2, 6.2 + bob, t=0.80),
        )
        return shade_pixel_hd(size, d <= 0.0, pal, variant), hotspot_px(size, hx, hy)

    raise ValueError(f"Unknown role_key: {role_key}")


def render_crossquare(
    role_key: str,
    size: int,
    pal: SolidPalette,
    variant: StyleVariant,
    frame: int = 0,
    total: int = 1,
) -> tuple[Image.Image, tuple[int, int]]:
    """Crossquare — 100% razor-sharp square/orthogonal SDF geometry (ZERO circles, arcs, or round caps!)."""
    lx, ly, _ = get_grid(size)
    sx, sy = sh_xy(size)
    t = frame / max(1, total)

    if role_key == "normal":
        def shape(x, y):
            return sd_plus_cross(x, y, 0, 0, arm=9.6, half_t=1.18, corner_r=0.0)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    if role_key == "precision":
        def shape(x, y):
            return sd_union(
                sd_sq_box(x, y, -7.4, 0, 4.7, 0.56),
                sd_sq_box(x, y, 7.4, 0, 4.7, 0.56),
                sd_sq_box(x, y, 0, -7.4, 0.56, 4.7),
                sd_sq_box(x, y, 0, 7.4, 0.56, 4.7),
                sd_sq_box(x, y, 0, 0, 0.72, 0.72),
            )
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant, rim_width=0.65), hotspot_px(size, 0, 0)

    if role_key == "text":
        def shape(x, y):
            return sd_union(
                sd_sq_box(x, y, 0, 0, 0.78, 10.4),
                sd_sq_box(x, y, 0, -10.2, 4.1, 0.78),
                sd_sq_box(x, y, 0, 10.2, 4.1, 0.78),
                sd_sq_box(x, y, 0, 0, 3.4, 0.72),
            )
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    if role_key == "unavailable":
        def shape(x, y):
            frame_sq = sd_sq_ring(x, y, 0, 0, 9.2, 1.02)
            slash_x = sd_plus_cross(x, y, 0, 0, arm=6.2, half_t=0.95, corner_r=0.0, angle_rad=math.pi / 4.0)
            return sd_union(frame_sq, slash_x)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    if role_key == "vertical":
        def shape(x, y):
            return sd_union(
                sd_sq_box(x, y, 0, 0, 0.85, 10.4),
                sd_sq_chevron(x, y, 0, -11.4, 0, -1, 3.6, 0.84),
                sd_sq_chevron(x, y, 0, 11.4, 0, 1, 3.6, 0.84),
                sd_sq_box(x, y, 0, 0, 4.6, 0.85),
            )
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    if role_key == "horizontal":
        def shape(x, y):
            return sd_union(
                sd_sq_box(x, y, 0, 0, 10.8, 0.85),
                sd_sq_chevron(x, y, -11.8, 0, -1, 0, 3.6, 0.84),
                sd_sq_chevron(x, y, 11.8, 0, 1, 0, 3.6, 0.84),
                sd_sq_box(x, y, 0, 0, 0.85, 4.6),
            )
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    if role_key in ("diagonal1", "diagonal2"):
        s = 1.0 if role_key == "diagonal1" else -1.0
        def shape(x, y):
            return sd_union(
                sd_sq_seg(x, y, -8.4 * s, -8.4, 8.4 * s, 8.4, 0.86),
                sd_sq_chevron(x, y, -9.6 * s, -9.6, -1.0 * s, -1.0, 3.6, 0.84),
                sd_sq_chevron(x, y, 9.6 * s, 9.6, 1.0 * s, 1.0, 3.6, 0.84),
                sd_sq_seg(x, y, -3.5 * s, 3.5, 3.5 * s, -3.5, 0.74),
            )
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    if role_key == "move":
        def shape(x, y):
            return sd_union(
                sd_sq_box(x, y, 0, 0, 10.2, 0.84),
                sd_sq_box(x, y, 0, 0, 0.84, 10.2),
                sd_sq_chevron(x, y, -11.2, 0, -1, 0, 3.2, 0.82),
                sd_sq_chevron(x, y, 11.2, 0, 1, 0, 3.2, 0.82),
                sd_sq_chevron(x, y, 0, -11.2, 0, -1, 3.2, 0.82),
                sd_sq_chevron(x, y, 0, 11.2, 0, 1, 3.2, 0.82),
            )
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    if role_key == "alternate":
        def shape(x, y):
            return sd_union(
                sd_sq_box(x, y, 0, 0.4, 0.88, 10.2),
                sd_sq_chevron(x, y, 0, -11.2, 0, -1, 4.6, 0.88),
                sd_sq_box(x, y, 0, 3.0, 5.6, 0.88),
            )
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, -11.2)

    if role_key == "handwriting":
        def shape(x, y):
            barrel = sd_sq_seg(x, y, -6.2, 6.2, 8.0, -8.0, 1.50)
            nib = sd_sq_seg(x, y, -10.5, 10.5, -5.8, 5.8, 0.72)
            collar = sd_sq_seg(x, y, 2.8, -6.8, 6.8, -2.8, 0.65)
            acc = sd_plus_cross(x, y, -7.2, -5.2, arm=2.6, half_t=0.58, corner_r=0.0)
            return sd_union(sd_sub(sd_union(barrel, nib), collar), acc)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, -10.5, 10.5)

    if role_key in ("pin", "person"):
        hx, hy = -3.8, -4.2
        def shape(x, y):
            emblem = sd_plus_cross(x, y, hx, hy, arm=6.6, half_t=1.0, corner_r=0.0)
            badge = sd_sq_pin_badge(x, y) if role_key == "pin" else sd_sq_person_badge(x, y)
            return sd_union(emblem, badge)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, hx, hy)

    if role_key == "working":
        def shape(x, y):
            return sd_plus_cross(x, y, 0, 0, arm=6.2, half_t=1.0, corner_r=0.0)
        cm = sq_comet_arc(lx, ly, size, radius=10.8, half_t=0.88, head_u=t, tail_frac=0.60, track_alpha=0.12)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant, comet=cm), hotspot_px(size, 0, 0)

    if role_key == "busy":
        sine_ease = 0.5 * (1.0 - math.cos(math.pi * t))
        u = 0.28 * t + 0.72 * sine_ease
        angle = u * (math.pi / 2.0)
        arm = 8.2 - 0.65 * math.sin(2.0 * angle)
        def shape(x, y):
            c = sd_plus_cross(x, y, 0, 0, arm=arm, half_t=1.08, corner_r=0.0, angle_rad=angle)
            pips = [sd_sq_box(x, y, sx_i * 10.4, sy_i * 10.4, 0.98, 0.98) for sx_i in (-1, 1) for sy_i in (-1, 1)]
            return sd_union(c, *pips)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    if role_key == "link":
        breath = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))
        dist = 11.2 - 1.8 * breath
        leg = 3.6
        def shape(x, y):
            c = sd_plus_cross(x, y, 0, 0, arm=6.2, half_t=1.0, corner_r=0.0)
            parts = [c]
            for sx_i in (-1, 1):
                for sy_i in (-1, 1):
                    parts.append(sd_sq_seg(x, y, sx_i * dist, sy_i * dist, sx_i * (dist - leg), sy_i * dist, 0.72))
                    parts.append(sd_sq_seg(x, y, sx_i * dist, sy_i * dist, sx_i * dist, sy_i * (dist - leg), 0.72))
            return sd_union(*parts)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    if role_key == "help":
        hx, hy = -3.8, -4.2
        bob = -1.15 * math.sin(2.0 * math.pi * t)
        def shape(x, y):
            return sd_union(
                sd_plus_cross(x, y, hx, hy, arm=6.6, half_t=1.0, corner_r=0.0),
                sd_sq_question_mark(x, y, 7.2, 6.2 + bob, t=0.74),
            )
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, hx, hy)

    raise ValueError(f"Unknown role_key: {role_key}")


def render_crossplus_invert_hd(
    role_key: str,
    size: int,
    frame: int = 0,
    total: int = 1,
) -> tuple[np.ndarray, tuple[int, int]]:
    """
    Super-HD 1bpp Hardware XOR Invert CrossPlus (+) evaluated analytically at native DPI up to 256x256!
    Returns (grid_uint8 of {TRANS, INVERT}, (hx, hy)).
    """
    lx, ly, _ = get_grid(size)
    t = frame / max(1, total)

    if role_key == "normal":
        d = sd_plus_cross(lx, ly, 0, 0, arm=9.8, half_t=1.22, corner_r=0.35)
        hx, hy = 0.0, 0.0
    elif role_key == "precision":
        d = sd_union(
            sd_capsule(lx, ly, -12.2, 0, -2.5, 0, 0.58),
            sd_capsule(lx, ly, 2.5, 0, 12.2, 0, 0.58),
            sd_capsule(lx, ly, 0, -12.2, 0, -2.5, 0.58),
            sd_capsule(lx, ly, 0, 2.5, 0, 12.2, 0.58),
            sd_circle(lx, ly, 0, 0, 0.68),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "text":
        d = sd_union(
            sd_capsule(lx, ly, 0, -10.0, 0, 10.0, 0.82),
            sd_capsule(lx, ly, -3.9, -10.2, 3.9, -10.2, 0.82),
            sd_capsule(lx, ly, -3.9, 10.2, 3.9, 10.2, 0.82),
            sd_capsule(lx, ly, -3.3, 0, 3.3, 0, 0.76),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "unavailable":
        d = sd_union(
            sd_ring(lx, ly, 0, 0, 9.8, 1.08),
            sd_plus_cross(lx, ly, 0, 0, arm=6.2, half_t=1.0, corner_r=0.25, angle_rad=math.pi / 4.0),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "vertical":
        d = sd_union(
            sd_capsule(lx, ly, 0, -10.2, 0, 10.2, 0.90),
            sd_chevron(lx, ly, 0, -11.5, 0, -1, 3.7, 0.90),
            sd_chevron(lx, ly, 0, 11.5, 0, 1, 3.7, 0.90),
            sd_capsule(lx, ly, -4.5, 0, 4.5, 0, 0.90),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "horizontal":
        d = sd_union(
            sd_capsule(lx, ly, -10.6, 0, 10.6, 0, 0.92),
            sd_chevron(lx, ly, -11.8, 0, -1, 0, 3.7, 0.90),
            sd_chevron(lx, ly, 11.8, 0, 1, 0, 3.7, 0.90),
            sd_capsule(lx, ly, 0, -4.5, 0, 4.5, 0.90),
        )
        hx, hy = 0.0, 0.0
    elif role_key in ("diagonal1", "diagonal2"):
        s = 1.0 if role_key == "diagonal1" else -1.0
        d = sd_union(
            sd_capsule(lx, ly, -8.5 * s, -8.5, 8.5 * s, 8.5, 0.92),
            sd_chevron(lx, ly, -9.7 * s, -9.7, -1.0 * s, -1.0, 3.7, 0.90),
            sd_chevron(lx, ly, 9.7 * s, 9.7, 1.0 * s, 1.0, 3.7, 0.90),
            sd_capsule(lx, ly, -3.6 * s, 3.6, 3.6 * s, -3.6, 0.78),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "move":
        d = sd_union(
            sd_capsule(lx, ly, -10.2, 0, 10.2, 0, 0.90),
            sd_capsule(lx, ly, 0, -10.2, 0, 10.2, 0.90),
            sd_chevron(lx, ly, -11.2, 0, -1, 0, 3.3, 0.86),
            sd_chevron(lx, ly, 11.2, 0, 1, 0, 3.3, 0.86),
            sd_chevron(lx, ly, 0, -11.2, 0, -1, 3.3, 0.86),
            sd_chevron(lx, ly, 0, 11.2, 0, 1, 3.3, 0.86),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "alternate":
        d = sd_union(
            sd_capsule(lx, ly, 0, -9.8, 0, 10.6, 0.92),
            sd_chevron(lx, ly, 0, -11.2, 0, -1, 4.7, 0.94),
            sd_capsule(lx, ly, -5.5, 3.0, 5.5, 3.0, 0.92),
        )
        hx, hy = 0.0, -11.2
    elif role_key == "handwriting":
        barrel = sd_capsule(lx, ly, -6.4, 6.4, 8.0, -8.0, 1.60)
        nib = sd_capsule(lx, ly, -10.5, 10.5, -6.0, 6.0, 0.78)
        collar = sd_capsule(lx, ly, 2.8, -6.8, 6.8, -2.8, 0.70)
        acc = sd_plus_cross(lx, ly, -7.2, -5.2, arm=2.7, half_t=0.62, corner_r=0.15)
        d = sd_union(sd_sub(sd_union(barrel, nib), collar), acc)
        hx, hy = -10.5, 10.5
    elif role_key in ("pin", "person"):
        hx, hy = -3.8, -4.2
        emblem = sd_plus_cross(lx, ly, hx, hy, arm=6.7, half_t=1.05, corner_r=0.3)
        badge = sd_pin_badge(lx, ly) if role_key == "pin" else sd_person_badge(lx, ly)
        d = sd_union(emblem, badge)
    elif role_key == "working":
        head_deg = (t * 360.0) % 360.0
        cross = sd_plus_cross(lx, ly, 0, 0, arm=6.4, half_t=1.04, corner_r=0.3)
        comet = sd_tapered_comet_xor(lx, ly, radius=11.4, max_half_t=1.12, min_half_t=0.30, head_deg=head_deg, tail_deg=220.0)
        d = sd_union(cross, comet)
        hx, hy = 0.0, 0.0
    elif role_key == "busy":
        sine_ease = 0.5 * (1.0 - math.cos(math.pi * t))
        u = 0.28 * t + 0.72 * sine_ease
        angle = u * (math.pi / 2.0)
        arm = 8.4 - 0.65 * math.sin(2.0 * angle)
        c = sd_plus_cross(lx, ly, 0, 0, arm=arm, half_t=1.12, corner_r=0.3, angle_rad=angle)
        dots = [sd_circle(lx, ly, sx_i * 10.6, sy_i * 10.6, 1.02) for sx_i in (-1, 1) for sy_i in (-1, 1)]
        d = sd_union(c, *dots)
        hx, hy = 0.0, 0.0
    elif role_key == "link":
        breath = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))
        dist = 11.2 - 1.8 * breath
        leg = 3.7
        c = sd_plus_cross(lx, ly, 0, 0, arm=6.3, half_t=1.04, corner_r=0.3)
        parts = [c]
        for sx_i in (-1, 1):
            for sy_i in (-1, 1):
                parts.append(sd_capsule(lx, ly, sx_i * dist, sy_i * dist, sx_i * (dist - leg), sy_i * dist, 0.78))
                parts.append(sd_capsule(lx, ly, sx_i * dist, sy_i * dist, sx_i * dist, sy_i * (dist - leg), 0.78))
        d = sd_union(*parts)
        hx, hy = 0.0, 0.0
    elif role_key == "help":
        hx, hy = -3.8, -4.2
        bob = -1.15 * math.sin(2.0 * math.pi * t)
        d = sd_union(
            sd_plus_cross(lx, ly, hx, hy, arm=6.7, half_t=1.05, corner_r=0.3),
            sd_question_mark(lx, ly, 7.2, 6.2 + bob, r=0.78),
        )
    else:
        raise ValueError(f"Unknown role_key: {role_key}")

    grid = np.where(d <= 0.0, INVERT, TRANS).astype(np.uint8)
    return grid, hotspot_px(size, hx, hy)


def render_crosspixel_invert_hd(
    role_key: str,
    size: int,
    frame: int = 0,
    total: int = 1,
) -> tuple[np.ndarray, tuple[int, int]]:
    """Crisp 32x32 HD Pixel-Art 1bpp Hardware XOR Invert scaled Nearest-Neighbor up to 256x256."""
    lx, ly, _ = get_grid(32)
    t = frame / max(1, total)

    if role_key == "normal":
        d = sd_plus_cross(lx, ly, 0, 0, arm=9.6, half_t=1.15, corner_r=0.0)
        hx, hy = 0.0, 0.0
    elif role_key == "precision":
        d = sd_union(
            sd_sq_box(lx, ly, -7.2, 0, 4.4, 0.58),
            sd_sq_box(lx, ly, 7.2, 0, 4.4, 0.58),
            sd_sq_box(lx, ly, 0, -7.2, 0.58, 4.4),
            sd_sq_box(lx, ly, 0, 7.2, 0.58, 4.4),
            sd_sq_box(lx, ly, 0, 0, 0.68, 0.68),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "text":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 0.88, 10.2),
            sd_sq_box(lx, ly, 0, -10.2, 3.8, 0.88),
            sd_sq_box(lx, ly, 0, 10.2, 3.8, 0.88),
            sd_sq_box(lx, ly, 0, 0, 3.2, 0.88),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "unavailable":
        d = sd_union(
            sd_ring(lx, ly, 0, 0, 9.6, 1.08),
            sd_plus_cross(lx, ly, 0, 0, arm=6.0, half_t=0.98, corner_r=0.0, angle_rad=math.pi / 4.0),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "vertical":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 0.95, 10.4),
            sd_sq_chevron(lx, ly, 0, -11.4, 0, -1, 3.8, 0.88),
            sd_sq_chevron(lx, ly, 0, 11.4, 0, 1, 3.8, 0.88),
            sd_sq_box(lx, ly, 0, 0, 4.4, 0.95),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "horizontal":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 10.6, 0.95),
            sd_sq_chevron(lx, ly, -11.6, 0, -1, 0, 3.8, 0.88),
            sd_sq_chevron(lx, ly, 11.6, 0, 1, 0, 3.8, 0.88),
            sd_sq_box(lx, ly, 0, 0, 0.95, 4.4),
        )
        hx, hy = 0.0, 0.0
    elif role_key in ("diagonal1", "diagonal2"):
        s = 1.0 if role_key == "diagonal1" else -1.0
        d = sd_union(
            sd_sq_seg(lx, ly, -8.2 * s, -8.2, 8.2 * s, 8.2, 0.98),
            sd_sq_chevron(lx, ly, -9.4 * s, -9.4, -1.0 * s, -1.0, 3.8, 0.90),
            sd_sq_chevron(lx, ly, 9.4 * s, 9.4, 1.0 * s, 1.0, 3.8, 0.90),
            sd_sq_seg(lx, ly, -3.5 * s, 3.5, 3.5 * s, -3.5, 0.88),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "move":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 10.2, 0.92),
            sd_sq_box(lx, ly, 0, 0, 0.92, 10.2),
            sd_sq_chevron(lx, ly, -11.2, 0, -1, 0, 3.4, 0.88),
            sd_sq_chevron(lx, ly, 11.2, 0, 1, 0, 3.4, 0.88),
            sd_sq_chevron(lx, ly, 0, -11.2, 0, -1, 3.4, 0.88),
            sd_sq_chevron(lx, ly, 0, 11.2, 0, 1, 3.4, 0.88),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "alternate":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0.4, 0.95, 10.2),
            sd_sq_chevron(lx, ly, 0, -11.2, 0, -1, 4.6, 0.95),
            sd_sq_box(lx, ly, 0, 3.0, 5.4, 0.95),
        )
        hx, hy = 0.0, -11.2
    elif role_key == "handwriting":
        barrel = sd_sq_seg(lx, ly, -6.2, 6.2, 7.8, -7.8, 1.55)
        nib = sd_sq_seg(lx, ly, -10.4, 10.4, -5.8, 5.8, 0.85)
        collar = sd_sq_seg(lx, ly, 2.8, -6.8, 6.8, -2.8, 0.75)
        acc = sd_plus_cross(lx, ly, -7.2, -5.2, arm=2.7, half_t=0.70, corner_r=0.0)
        d = sd_union(sd_sub(sd_union(barrel, nib), collar), acc)
        hx, hy = -10.4, 10.4
    elif role_key in ("pin", "person"):
        hx, hy = -3.8, -4.2
        emblem = sd_plus_cross(lx, ly, hx, hy, arm=6.5, half_t=1.05, corner_r=0.0)
        badge = sd_sq_pin_badge(lx, ly) if role_key == "pin" else sd_sq_person_badge(lx, ly)
        d = sd_union(emblem, badge)
    elif role_key == "working":
        head_deg = (t * 360.0) % 360.0
        cross = sd_plus_cross(lx, ly, 0, 0, arm=6.4, half_t=1.05, corner_r=0.0)
        comet = sd_tapered_comet_xor(lx, ly, radius=11.3, max_half_t=1.18, min_half_t=0.52, head_deg=head_deg, tail_deg=210.0)
        d = sd_union(cross, comet)
        hx, hy = 0.0, 0.0
    elif role_key == "busy":
        sine_ease = 0.5 * (1.0 - math.cos(math.pi * t))
        u = 0.28 * t + 0.72 * sine_ease
        angle = u * (math.pi / 2.0)
        arm = 8.0 - 0.6 * math.sin(2.0 * angle)
        c = sd_plus_cross(lx, ly, 0, 0, arm=arm, half_t=1.08, corner_r=0.0, angle_rad=angle)
        pips = [sd_sq_box(lx, ly, sx_i * 10.6, sy_i * 10.6, 0.98, 0.98) for sx_i in (-1, 1) for sy_i in (-1, 1)]
        d = sd_union(c, *pips)
        hx, hy = 0.0, 0.0
    elif role_key == "link":
        breath = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))
        dist = round(11.2 - 1.8 * breath)
        leg = 3.6
        c = sd_plus_cross(lx, ly, 0, 0, arm=6.2, half_t=1.05, corner_r=0.0)
        parts = [c]
        for sx_i in (-1, 1):
            for sy_i in (-1, 1):
                parts.append(sd_sq_seg(lx, ly, sx_i * dist, sy_i * dist, sx_i * (dist - leg), sy_i * dist, 0.80))
                parts.append(sd_sq_seg(lx, ly, sx_i * dist, sy_i * dist, sx_i * dist, sy_i * (dist - leg), 0.80))
        d = sd_union(*parts)
        hx, hy = 0.0, 0.0
    elif role_key == "help":
        hx, hy = -3.8, -4.2
        bob = round(-1.2 * math.sin(2.0 * math.pi * t))
        d = sd_union(
            sd_plus_cross(lx, ly, hx, hy, arm=6.5, half_t=1.05, corner_r=0.0),
            sd_sq_question_mark(lx, ly, 7.2, 6.2 + bob, t=0.82),
        )
    else:
        raise ValueError(f"Unknown role_key: {role_key}")

    g32 = np.where(d <= 0.0, INVERT, TRANS).astype(np.uint8)
    if size == 32:
        grid = g32
    else:
        grid = np.array(Image.fromarray(g32, mode="L").resize((size, size), Image.Resampling.NEAREST), dtype=np.uint8)
    return grid, hotspot_px(size, hx, hy)


def render_crossquare_invert_hd(
    role_key: str,
    size: int,
    frame: int = 0,
    total: int = 1,
) -> tuple[np.ndarray, tuple[int, int]]:
    """100% Square/Orthogonal Super-HD 1bpp Hardware XOR Invert up to 256x256 (zero circles!)."""
    lx, ly, _ = get_grid(size)
    t = frame / max(1, total)

    if role_key == "normal":
        d = sd_plus_cross(lx, ly, 0, 0, arm=9.8, half_t=1.22, corner_r=0.0)
        hx, hy = 0.0, 0.0
    elif role_key == "precision":
        d = sd_union(
            sd_sq_box(lx, ly, -7.4, 0, 4.7, 0.58),
            sd_sq_box(lx, ly, 7.4, 0, 4.7, 0.58),
            sd_sq_box(lx, ly, 0, -7.4, 0.58, 4.7),
            sd_sq_box(lx, ly, 0, 7.4, 0.58, 4.7),
            sd_sq_box(lx, ly, 0, 0, 0.74, 0.74),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "text":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 0.82, 10.4),
            sd_sq_box(lx, ly, 0, -10.2, 4.1, 0.82),
            sd_sq_box(lx, ly, 0, 10.2, 4.1, 0.82),
            sd_sq_box(lx, ly, 0, 0, 3.4, 0.76),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "unavailable":
        d = sd_union(
            sd_sq_ring(lx, ly, 0, 0, 9.2, 1.06),
            sd_plus_cross(lx, ly, 0, 0, arm=6.2, half_t=0.98, corner_r=0.0, angle_rad=math.pi / 4.0),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "vertical":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 0.88, 10.4),
            sd_sq_chevron(lx, ly, 0, -11.4, 0, -1, 3.7, 0.88),
            sd_sq_chevron(lx, ly, 0, 11.4, 0, 1, 3.7, 0.88),
            sd_sq_box(lx, ly, 0, 0, 4.6, 0.88),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "horizontal":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 10.8, 0.88),
            sd_sq_chevron(lx, ly, -11.8, 0, -1, 0, 3.7, 0.88),
            sd_sq_chevron(lx, ly, 11.8, 0, 1, 0, 3.7, 0.88),
            sd_sq_box(lx, ly, 0, 0, 0.88, 4.6),
        )
        hx, hy = 0.0, 0.0
    elif role_key in ("diagonal1", "diagonal2"):
        s = 1.0 if role_key == "diagonal1" else -1.0
        d = sd_union(
            sd_sq_seg(lx, ly, -8.4 * s, -8.4, 8.4 * s, 8.4, 0.90),
            sd_sq_chevron(lx, ly, -9.6 * s, -9.6, -1.0 * s, -1.0, 3.7, 0.88),
            sd_sq_chevron(lx, ly, 9.6 * s, 9.6, 1.0 * s, 1.0, 3.7, 0.88),
            sd_sq_seg(lx, ly, -3.5 * s, 3.5, 3.5 * s, -3.5, 0.78),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "move":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0, 10.2, 0.88),
            sd_sq_box(lx, ly, 0, 0, 0.88, 10.2),
            sd_sq_chevron(lx, ly, -11.2, 0, -1, 0, 3.3, 0.86),
            sd_sq_chevron(lx, ly, 11.2, 0, 1, 0, 3.3, 0.86),
            sd_sq_chevron(lx, ly, 0, -11.2, 0, -1, 3.3, 0.86),
            sd_sq_chevron(lx, ly, 0, 11.2, 0, 1, 3.3, 0.86),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "alternate":
        d = sd_union(
            sd_sq_box(lx, ly, 0, 0.4, 0.92, 10.2),
            sd_sq_chevron(lx, ly, 0, -11.2, 0, -1, 4.7, 0.92),
            sd_sq_box(lx, ly, 0, 3.0, 5.6, 0.92),
        )
        hx, hy = 0.0, -11.2
    elif role_key == "handwriting":
        barrel = sd_sq_seg(lx, ly, -6.2, 6.2, 8.0, -8.0, 1.55)
        nib = sd_sq_seg(lx, ly, -10.5, 10.5, -5.8, 5.8, 0.76)
        collar = sd_sq_seg(lx, ly, 2.8, -6.8, 6.8, -2.8, 0.68)
        acc = sd_plus_cross(lx, ly, -7.2, -5.2, arm=2.7, half_t=0.62, corner_r=0.0)
        d = sd_union(sd_sub(sd_union(barrel, nib), collar), acc)
        hx, hy = -10.5, 10.5
    elif role_key in ("pin", "person"):
        hx, hy = -3.8, -4.2
        emblem = sd_plus_cross(lx, ly, hx, hy, arm=6.7, half_t=1.05, corner_r=0.0)
        badge = sd_sq_pin_badge(lx, ly) if role_key == "pin" else sd_sq_person_badge(lx, ly)
        d = sd_union(emblem, badge)
    elif role_key == "working":
        cross = sd_plus_cross(lx, ly, 0, 0, arm=6.2, half_t=1.04, corner_r=0.0)
        comet = sd_sq_tapered_comet_xor(lx, ly, radius=10.8, max_half_t=1.08, min_half_t=0.30, head_u=t, tail_frac=0.60)
        d = sd_union(cross, comet)
        hx, hy = 0.0, 0.0
    elif role_key == "busy":
        sine_ease = 0.5 * (1.0 - math.cos(math.pi * t))
        u = 0.28 * t + 0.72 * sine_ease
        angle = u * (math.pi / 2.0)
        arm = 8.4 - 0.65 * math.sin(2.0 * angle)
        c = sd_plus_cross(lx, ly, 0, 0, arm=arm, half_t=1.12, corner_r=0.0, angle_rad=angle)
        pips = [sd_sq_box(lx, ly, sx_i * 10.4, sy_i * 10.4, 1.02, 1.02) for sx_i in (-1, 1) for sy_i in (-1, 1)]
        d = sd_union(c, *pips)
        hx, hy = 0.0, 0.0
    elif role_key == "link":
        breath = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))
        dist = 11.2 - 1.8 * breath
        leg = 3.7
        c = sd_plus_cross(lx, ly, 0, 0, arm=6.3, half_t=1.04, corner_r=0.0)
        parts = [c]
        for sx_i in (-1, 1):
            for sy_i in (-1, 1):
                parts.append(sd_sq_seg(lx, ly, sx_i * dist, sy_i * dist, sx_i * (dist - leg), sy_i * dist, 0.76))
                parts.append(sd_sq_seg(lx, ly, sx_i * dist, sy_i * dist, sx_i * dist, sy_i * (dist - leg), 0.76))
        d = sd_union(*parts)
        hx, hy = 0.0, 0.0
    elif role_key == "help":
        hx, hy = -3.8, -4.2
        bob = -1.15 * math.sin(2.0 * math.pi * t)
        d = sd_union(
            sd_plus_cross(lx, ly, hx, hy, arm=6.7, half_t=1.05, corner_r=0.0),
            sd_sq_question_mark(lx, ly, 7.2, 6.2 + bob, t=0.78),
        )
    else:
        raise ValueError(f"Unknown role_key: {role_key}")

    grid = np.where(d <= 0.0, INVERT, TRANS).astype(np.uint8)
    return grid, hotspot_px(size, hx, hy)


def render_hyphencross_invert_hd(
    role_key: str,
    size: int,
    frame: int = 0,
    total: int = 1,
) -> tuple[np.ndarray, tuple[int, int]]:
    """Wide Aerodynamic Horizon Cross (-) Super-HD 1bpp Hardware XOR Invert up to 256x256."""
    lx, ly, _ = get_grid(size)
    t = frame / max(1, total)

    if role_key == "normal":
        d = sd_hyphen_cross(lx, ly, 0, 0, h_arm=11.2, v_arm=5.3, gap=2.7, h_rad=1.08, v_rad=0.68)
        hx, hy = 0.0, 0.0
    elif role_key == "precision":
        d = sd_union(
            sd_hyphen_cross(lx, ly, 0, 0, h_arm=12.6, v_arm=6.6, gap=2.3, h_rad=0.62, v_rad=0.52),
            sd_capsule(lx, ly, -7.8, -1.6, -7.8, 1.6, 0.46),
            sd_capsule(lx, ly, 7.8, -1.6, 7.8, 1.6, 0.46),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "text":
        d = sd_union(
            sd_capsule(lx, ly, 0, -10.0, 0, 10.0, 0.82),
            sd_capsule(lx, ly, -3.9, -10.2, 3.9, -10.2, 0.82),
            sd_capsule(lx, ly, -3.9, 10.2, 3.9, 10.2, 0.82),
            sd_capsule(lx, ly, -4.8, 0, 4.8, 0, 0.76),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "unavailable":
        d = sd_union(
            sd_ring(lx, ly, 0, 0, 9.8, 1.06),
            sd_capsule(lx, ly, -6.3, -6.3, 6.3, 6.3, 1.02),
            sd_capsule(lx, ly, -6.2, 0, 6.2, 0, 0.62),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "vertical":
        d = sd_union(
            sd_capsule(lx, ly, 0, -10.2, 0, 10.2, 0.90),
            sd_chevron(lx, ly, 0, -11.5, 0, -1, 3.7, 0.90),
            sd_chevron(lx, ly, 0, 11.5, 0, 1, 3.7, 0.90),
            sd_capsule(lx, ly, -6.6, 0, 6.6, 0, 0.92),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "horizontal":
        d = sd_union(
            sd_capsule(lx, ly, -10.8, 0, 10.8, 0, 0.92),
            sd_chevron(lx, ly, -12.0, 0, -1, 0, 3.7, 0.90),
            sd_chevron(lx, ly, 12.0, 0, 1, 0, 3.7, 0.90),
            sd_capsule(lx, ly, 0, -4.3, 0, 4.3, 0.70),
        )
        hx, hy = 0.0, 0.0
    elif role_key in ("diagonal1", "diagonal2"):
        s = 1.0 if role_key == "diagonal1" else -1.0
        d = sd_union(
            sd_capsule(lx, ly, -8.5 * s, -8.5, 8.5 * s, 8.5, 0.92),
            sd_chevron(lx, ly, -9.7 * s, -9.7, -1.0 * s, -1.0, 3.7, 0.90),
            sd_chevron(lx, ly, 9.7 * s, 9.7, 1.0 * s, 1.0, 3.7, 0.90),
            sd_capsule(lx, ly, -3.8 * s, 3.8, 3.8 * s, -3.8, 0.78),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "move":
        d = sd_union(
            sd_capsule(lx, ly, -11.0, 0, 11.0, 0, 0.90),
            sd_capsule(lx, ly, 0, -9.0, 0, 9.0, 0.86),
            sd_chevron(lx, ly, -12.0, 0, -1, 0, 3.3, 0.86),
            sd_chevron(lx, ly, 12.0, 0, 1, 0, 3.3, 0.86),
            sd_chevron(lx, ly, 0, -10.0, 0, -1, 3.3, 0.86),
            sd_chevron(lx, ly, 0, 10.0, 0, 1, 3.3, 0.86),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "alternate":
        d = sd_union(
            sd_capsule(lx, ly, 0, -9.8, 0, 10.6, 0.92),
            sd_chevron(lx, ly, 0, -11.2, 0, -1, 4.7, 0.94),
            sd_capsule(lx, ly, -7.2, 3.2, 7.2, 3.2, 0.94),
        )
        hx, hy = 0.0, -11.2
    elif role_key == "handwriting":
        barrel = sd_capsule(lx, ly, -6.4, 6.4, 8.0, -8.0, 1.60)
        nib = sd_capsule(lx, ly, -10.5, 10.5, -6.0, 6.0, 0.78)
        collar = sd_capsule(lx, ly, 2.8, -6.8, 6.8, -2.8, 0.70)
        acc = sd_capsule(lx, ly, -9.6, -5.2, -4.6, -5.2, 0.64)
        d = sd_union(sd_sub(sd_union(barrel, nib), collar), acc)
        hx, hy = -10.5, 10.5
    elif role_key in ("pin", "person"):
        hx, hy = -3.8, -4.2
        emblem = sd_hyphen_cross(lx, ly, hx, hy, h_arm=7.7, v_arm=3.9, gap=2.1, h_rad=0.95, v_rad=0.60)
        badge = sd_pin_badge(lx, ly) if role_key == "pin" else sd_person_badge(lx, ly)
        d = sd_union(emblem, badge)
    elif role_key == "working":
        head_deg = (t * 360.0) % 360.0
        hc = sd_hyphen_cross(lx, ly, 0, 0, h_arm=7.6, v_arm=3.7, gap=2.1, h_rad=0.95, v_rad=0.58)
        comet = sd_tapered_comet_xor(lx, ly, radius=11.4, max_half_t=1.08, min_half_t=0.30, head_deg=head_deg, tail_deg=220.0)
        d = sd_union(hc, comet)
        hx, hy = 0.0, 0.0
    elif role_key == "busy":
        sine_ease = 0.5 * (1.0 - math.cos(math.pi * t))
        u = 0.28 * t + 0.72 * sine_ease
        angle = u * math.pi
        breath = math.sin(math.pi * u)
        hc = sd_hyphen_cross(lx, ly, 0, 0, h_arm=9.4 - 0.8 * breath, v_arm=4.2 + 0.6 * breath, gap=2.5, h_rad=1.02, v_rad=0.62, angle_rad=angle)
        t1 = (90.0 + math.degrees(angle)) % 360.0
        t2 = (270.0 + math.degrees(angle)) % 360.0
        c1 = sd_tapered_comet_xor(lx, ly, radius=11.7, max_half_t=0.82, min_half_t=0.26, head_deg=t1, tail_deg=115.0)
        c2 = sd_tapered_comet_xor(lx, ly, radius=11.7, max_half_t=0.82, min_half_t=0.26, head_deg=t2, tail_deg=115.0)
        d = sd_union(hc, c1, c2)
        hx, hy = 0.0, 0.0
    elif role_key == "link":
        breath = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))
        bx = 11.8 - 1.8 * breath
        by = 6.2 - 0.6 * breath
        hook = 2.7
        hc = sd_hyphen_cross(lx, ly, 0, 0, h_arm=7.3, v_arm=3.7, gap=2.1, h_rad=0.95, v_rad=0.58)
        d = sd_union(
            hc,
            sd_capsule(lx, ly, -bx, -by, -bx, by, 0.78),
            sd_capsule(lx, ly, -bx, -by, -bx + hook, -by, 0.78),
            sd_capsule(lx, ly, -bx, by, -bx + hook, by, 0.78),
            sd_capsule(lx, ly, bx, -by, bx, by, 0.78),
            sd_capsule(lx, ly, bx, -by, bx - hook, -by, 0.78),
            sd_capsule(lx, ly, bx, by, bx - hook, by, 0.78),
        )
        hx, hy = 0.0, 0.0
    elif role_key == "help":
        hx, hy = -3.8, -4.2
        bob = -1.15 * math.sin(2.0 * math.pi * t)
        d = sd_union(
            sd_hyphen_cross(lx, ly, hx, hy, h_arm=7.7, v_arm=3.9, gap=2.1, h_rad=0.95, v_rad=0.60),
            sd_question_mark(lx, ly, 7.2, 6.2 + bob, r=0.78),
        )
    else:
        raise ValueError(f"Unknown role_key: {role_key}")

    grid = np.where(d <= 0.0, INVERT, TRANS).astype(np.uint8)
    return grid, hotspot_px(size, hx, hy)


def render_invert_for_family(
    inv_key: str,
    role_key: str,
    size: int,
    frame: int = 0,
    total: int = 1,
) -> tuple[np.ndarray, tuple[int, int]]:
    if inv_key == "crosspixel_invert":
        return render_crosspixel_invert_hd(role_key, size, frame, total)
    if inv_key == "crossquare_invert":
        return render_crossquare_invert_hd(role_key, size, frame, total)
    if inv_key == "hyphencross_invert":
        return render_hyphencross_invert_hd(role_key, size, frame, total)
    return render_crossplus_invert_hd(role_key, size, frame, total)


INVERT_FAMILIES = [
    ("crossplus_invert",   "CrossPlus-Invert",   "CrossPlus Invert HD",   "CrossPlus-Invert HD",   "Super-HD Analytical SDF Hardware XOR Invert (+)"),
    ("crosspixel_invert",  "CrossPixel-Invert",  "CrossPixel Invert HD",  "CrossPixel-Invert HD",  "Crisp 32x32 HD Pixel-Art Hardware XOR Invert (+)"),
    ("crossquare_invert",  "Crossquare-Invert",  "Crossquare Invert HD",  "Crossquare-Invert HD",  "100% Square & Orthogonal Hardware XOR Invert"),
    ("hyphencross_invert", "HyphenCross-Invert", "HyphenCross Invert HD", "HyphenCross-Invert HD", "Aerodynamic Horizon Cross (-) Hardware XOR Invert"),
]


def render_cursor_for_family(
    family: str,
    role_key: str,
    size: int,
    pal: SolidPalette,
    variant: StyleVariant = STANDARD_VARIANT,
    frame: int = 0,
    total: int = 1,
) -> tuple[Image.Image, tuple[int, int]]:
    if family == "crosspixel":
        return render_crosspixel(role_key, size, pal, variant, frame, total)
    if family == "crossquare":
        return render_crossquare(role_key, size, pal, variant, frame, total)

    lx, ly, _ = get_grid(size)
    sx, sy = sh_xy(size)
    t = frame / max(1, total)

    def primary_badge(x, y, hx, hy):
        if family == "crossplus":
            return sd_plus_cross(x, y, hx, hy, arm=6.6, half_t=1.0, corner_r=0.3)
        elif family == "hyphencross":
            return sd_hyphen_cross(x, y, hx, hy, h_arm=7.6, v_arm=3.8, gap=2.1, h_rad=0.92, v_rad=0.56)
        elif family == "starcross_minimalist":
            return sd_star4(x, y, hx, hy, radius=6.9, concavity=0.945)
        else:  # starcross
            return sd_star4(x, y, hx, hy, radius=7.8, concavity=0.93)

    # --- 1. NORMAL SELECT ---
    if role_key == "normal":
        def shape(x, y):
            if family == "crossplus":
                return sd_plus_cross(x, y, 0, 0, arm=9.6, half_t=1.18, corner_r=0.35)
            elif family == "hyphencross":
                return sd_hyphen_cross(x, y, 0, 0, h_arm=11.0, v_arm=5.2, gap=2.7, h_rad=1.05, v_rad=0.65)
            elif family == "starcross_minimalist":
                return sd_star4(x, y, 0, 0, radius=10.6, concavity=0.945)
            else:
                return sd_star4(x, y, 0, 0, radius=11.4, concavity=0.93)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    # --- 2. PRECISION SELECT ---
    if role_key == "precision":
        def shape(x, y):
            if family == "crossplus":
                return sd_union(
                    sd_capsule(x, y, -12.0, 0, -2.6, 0, 0.55),
                    sd_capsule(x, y, 2.6, 0, 12.0, 0, 0.55),
                    sd_capsule(x, y, 0, -12.0, 0, -2.6, 0.55),
                    sd_capsule(x, y, 0, 2.6, 0, 12.0, 0.55),
                    sd_circle(x, y, 0, 0, 0.65),
                )
            elif family == "hyphencross":
                return sd_union(
                    sd_hyphen_cross(x, y, 0, 0, h_arm=12.6, v_arm=6.6, gap=2.3, h_rad=0.58, v_rad=0.48),
                    sd_capsule(x, y, -7.8, -1.6, -7.8, 1.6, 0.42),
                    sd_capsule(x, y, 7.8, -1.6, 7.8, 1.6, 0.42),
                )
            elif family == "starcross_minimalist":
                # Clean hairline open crosshair with only a delicate tiny central ✦ pinpoint!
                return sd_union(
                    sd_capsule(x, y, -11.8, 0, -3.4, 0, 0.48),
                    sd_capsule(x, y, 3.4, 0, 11.8, 0, 0.48),
                    sd_capsule(x, y, 0, -11.8, 0, -3.4, 0.48),
                    sd_capsule(x, y, 0, 3.4, 0, 11.8, 0.48),
                    sd_star4(x, y, 0, 0, radius=2.3, concavity=0.90),
                )
            else:  # starcross
                outer = sd_sub(sd_star4(x, y, 0, 0, radius=12.6, concavity=0.965), sd_circle(x, y, 0, 0, 3.0))
                center = sd_star4(x, y, 0, 0, radius=2.1, concavity=0.88)
                return sd_union(outer, center)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant, rim_width=0.65), hotspot_px(size, 0, 0)

    # --- 3. TEXT SELECT (IBEAM) ---
    if role_key == "text":
        def shape(x, y):
            stem = sd_capsule(x, y, 0, -9.8, 0, 9.8, 0.78)
            top = sd_capsule(x, y, -3.8, -10.2, 3.8, -10.2, 0.78)
            bot = sd_capsule(x, y, -3.8, 10.2, 3.8, 10.2, 0.78)
            if family == "crossplus":
                mid = sd_capsule(x, y, -3.2, 0, 3.2, 0, 0.72)
            elif family == "hyphencross":
                mid = sd_capsule(x, y, -4.6, 0, 4.6, 0, 0.72)
            elif family == "starcross_minimalist":
                # Minimal slender tick instead of bulky star!
                mid = sd_capsule(x, y, -2.2, 0, 2.2, 0, 0.62)
            else:
                mid = sd_star4(x, y, 0, 0, radius=4.2, concavity=0.88)
            return sd_union(stem, top, bot, mid)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    # --- 4. UNAVAILABLE ---
    if role_key == "unavailable":
        def shape(x, y):
            ring = sd_ring(x, y, 0, 0, 9.6, 1.02)
            if family == "crossplus":
                inner = sd_plus_cross(x, y, 0, 0, arm=6.0, half_t=0.95, corner_r=0.25, angle_rad=math.pi / 4.0)
            elif family == "hyphencross":
                inner = sd_union(sd_capsule(x, y, -6.3, -6.3, 6.3, 6.3, 0.98), sd_capsule(x, y, -6.2, 0, 6.2, 0, 0.58))
            elif family == "starcross_minimalist":
                # Clean pure diagonal slash — no extra star inside!
                inner = sd_capsule(x, y, -6.5, -6.5, 6.5, 6.5, 0.96)
            else:
                inner = sd_union(
                    sd_capsule(x, y, -6.4, -6.4, 6.4, 6.4, 0.96),
                    sd_star4(x, y, 0, 0, radius=5.6, concavity=0.90, angle_rad=math.pi / 4.0),
                )
            return sd_union(ring, inner)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    # --- 5. VERTICAL RESIZE ---
    if role_key == "vertical":
        def shape(x, y):
            shaft = sd_capsule(x, y, 0, -10.2, 0, 10.2, 0.85)
            up = sd_chevron(x, y, 0, -11.4, 0, -1, 3.6, 0.85)
            dn = sd_chevron(x, y, 0, 11.4, 0, 1, 3.6, 0.85)
            if family == "crossplus":
                mid = sd_capsule(x, y, -4.4, 0, 4.4, 0, 0.85)
            elif family == "hyphencross":
                mid = sd_capsule(x, y, -6.5, 0, 6.5, 0, 0.88)
            elif family == "starcross_minimalist":
                # Clean slender midpoint tick (no bulky star!)
                mid = sd_capsule(x, y, -2.6, 0, 2.6, 0, 0.68)
            else:
                mid = sd_star4(x, y, 0, 0, radius=5.4, concavity=0.88)
            return sd_union(shaft, up, dn, mid)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    # --- 6. HORIZONTAL RESIZE ---
    if role_key == "horizontal":
        def shape(x, y):
            shaft = sd_capsule(x, y, -10.6, 0, 10.6, 0, 0.88)
            lt = sd_chevron(x, y, -11.8, 0, -1, 0, 3.6, 0.85)
            rt = sd_chevron(x, y, 11.8, 0, 1, 0, 3.6, 0.85)
            if family == "crossplus":
                mid = sd_capsule(x, y, 0, -4.4, 0, 4.4, 0.85)
            elif family == "hyphencross":
                mid = sd_capsule(x, y, 0, -4.2, 0, 4.2, 0.66)
            elif family == "starcross_minimalist":
                mid = sd_capsule(x, y, 0, -2.6, 0, 2.6, 0.68)
            else:
                mid = sd_star4(x, y, 0, 0, radius=5.4, concavity=0.88)
            return sd_union(shaft, lt, rt, mid)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    # --- 7. DIAGONAL 1 (\) & 8. DIAGONAL 2 (/) ---
    if role_key in ("diagonal1", "diagonal2"):
        s = 1.0 if role_key == "diagonal1" else -1.0
        def shape(x, y):
            shaft = sd_capsule(x, y, -8.4 * s, -8.4, 8.4 * s, 8.4, 0.88)
            a1 = sd_chevron(x, y, -9.6 * s, -9.6, -1.0 * s, -1.0, 3.6, 0.85)
            a2 = sd_chevron(x, y, 9.6 * s, 9.6, 1.0 * s, 1.0, 3.6, 0.85)
            if family == "starcross":
                mid = sd_star4(x, y, 0, 0, radius=5.2, concavity=0.88, angle_rad=math.pi / 4.0)
            elif family == "starcross_minimalist":
                mid = sd_capsule(x, y, -2.2 * s, 2.2, 2.2 * s, -2.2, 0.64)
            else:
                mid = sd_capsule(x, y, -3.5 * s, 3.5, 3.5 * s, -3.5, 0.74)
            return sd_union(shaft, a1, a2, mid)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    # --- 9. MOVE (SIZEALL) ---
    if role_key == "move":
        def shape(x, y):
            hx_a = 11.0 if family == "hyphencross" else 10.2
            vy_a = 9.0 if family == "hyphencross" else 10.2
            h_bar = sd_capsule(x, y, -hx_a, 0, hx_a, 0, 0.86)
            v_bar = sd_capsule(x, y, 0, -vy_a, 0, vy_a, 0.82)
            l_a = sd_chevron(x, y, -(hx_a + 1.0), 0, -1, 0, 3.2, 0.82)
            r_a = sd_chevron(x, y, (hx_a + 1.0), 0, 1, 0, 3.2, 0.82)
            u_a = sd_chevron(x, y, 0, -(vy_a + 1.0), 0, -1, 3.2, 0.82)
            d_a = sd_chevron(x, y, 0, (vy_a + 1.0), 0, 1, 3.2, 0.82)
            base = sd_union(h_bar, v_bar, l_a, r_a, u_a, d_a)
            if family == "starcross":
                base = sd_union(base, sd_star4(x, y, 0, 0, radius=5.8, concavity=0.88))
            return base
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    # --- 10. ALTERNATE (UPARROW) ---
    if role_key == "alternate":
        def shape(x, y):
            shaft = sd_capsule(x, y, 0, -9.8, 0, 10.6, 0.88)
            head = sd_chevron(x, y, 0, -11.2, 0, -1, 4.6, 0.90)
            if family == "crossplus":
                guard = sd_capsule(x, y, -5.4, 3.0, 5.4, 3.0, 0.88)
            elif family == "hyphencross":
                guard = sd_capsule(x, y, -7.0, 3.2, 7.0, 3.2, 0.90)
            elif family == "starcross_minimalist":
                guard = sd_capsule(x, y, -4.0, 3.2, 4.0, 3.2, 0.72)
            else:
                guard = sd_star4(x, y, 0, 3.4, radius=5.6, concavity=0.88)
            return sd_union(shaft, head, guard)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, -11.2)

    # --- 11. HANDWRITING ---
    if role_key == "handwriting":
        def shape(x, y):
            barrel = sd_capsule(x, y, -6.4, 6.4, 8.0, -8.0, 1.55)
            nib = sd_capsule(x, y, -10.5, 10.5, -6.0, 6.0, 0.72)
            collar = sd_capsule(x, y, 2.8, -6.8, 6.8, -2.8, 0.65)
            pen = sd_sub(sd_union(barrel, nib), collar)
            if family == "crossplus":
                return sd_union(pen, sd_plus_cross(x, y, -7.2, -5.2, arm=2.6, half_t=0.58, corner_r=0.15))
            elif family == "hyphencross":
                return sd_union(pen, sd_capsule(x, y, -9.6, -5.2, -4.6, -5.2, 0.58))
            elif family == "starcross_minimalist":
                # Pure sleek minimalist pen (no extra floating star!)
                return pen
            else:
                return sd_union(pen, sd_star4(x, y, -7.0, -5.2, radius=3.6, concavity=0.88))
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, -10.5, 10.5)

    # --- 12. PIN & 13. PERSON ---
    if role_key in ("pin", "person"):
        hx, hy = -3.8, -4.2
        def shape(x, y):
            emblem = primary_badge(x, y, hx, hy)
            badge = sd_pin_badge(x, y) if role_key == "pin" else sd_person_badge(x, y)
            return sd_union(emblem, badge)
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, hx, hy)

    # --- 14. WORKING IN BACKGROUND (60fps .ani) ---
    if role_key == "working":
        head_deg = (t * 360.0) % 360.0
        if family == "starcross":
            def shape(x, y):
                main = sd_star4(x, y, 0, 0, radius=7.8, concavity=0.92)
                a1 = math.radians(head_deg)
                a2 = math.radians(head_deg - 46.0)
                r_orb = 11.2
                tw1 = 2.5 + 0.55 * math.sin(4.0 * math.pi * t)
                tw2 = 1.85 + 0.45 * math.cos(4.0 * math.pi * t)
                s1 = sd_star4(x, y, r_orb * math.sin(a1), -r_orb * math.cos(a1), radius=tw1, concavity=0.86)
                s2 = sd_star4(x, y, r_orb * math.sin(a2), -r_orb * math.cos(a2), radius=tw2, concavity=0.86)
                return sd_union(main, s1, s2)
            cm = comet_arc(lx, ly, size, radius=11.2, half_t=0.72, head_deg=head_deg, tail_deg=210.0, track_alpha=0.10)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant, comet=cm), hotspot_px(size, 0, 0)
        elif family == "starcross_minimalist":
            # Minimalist: ONE quiet steady ✦ + silky comet arc ONLY (zero orbiting mini-stars!)
            def shape(x, y):
                return sd_star4(x, y, 0, 0, radius=7.2, concavity=0.945)
            cm = comet_arc(lx, ly, size, radius=11.2, half_t=0.78, head_deg=head_deg, tail_deg=215.0, track_alpha=0.10)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant, comet=cm), hotspot_px(size, 0, 0)
        else:
            def shape(x, y):
                if family == "crossplus":
                    return sd_plus_cross(x, y, 0, 0, arm=6.4, half_t=1.0, corner_r=0.3)
                return sd_hyphen_cross(x, y, 0, 0, h_arm=7.6, v_arm=3.6, gap=2.1, h_rad=0.92, v_rad=0.55)
            cm = comet_arc(lx, ly, size, radius=11.3, half_t=0.92, head_deg=head_deg, tail_deg=225.0, track_alpha=0.12)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant, comet=cm), hotspot_px(size, 0, 0)

    # --- 15. BUSY (60fps .ani) ---
    if role_key == "busy":
        sine_ease = 0.5 * (1.0 - math.cos(math.pi * t))
        u = 0.28 * t + 0.72 * sine_ease
        if family == "crossplus":
            angle = u * (math.pi / 2.0)
            arm = 8.2 - 0.65 * math.sin(2.0 * angle)
            def shape(x, y):
                c = sd_plus_cross(x, y, 0, 0, arm=arm, half_t=1.08, corner_r=0.3, angle_rad=angle)
                dots = [sd_circle(x, y, sx_i * 10.6, sy_i * 10.6, 0.95) for sx_i in (-1, 1) for sy_i in (-1, 1)]
                return sd_union(c, *dots)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

        elif family == "hyphencross":
            angle = u * math.pi
            breath = math.sin(math.pi * u)
            def shape(x, y):
                return sd_hyphen_cross(x, y, 0, 0, h_arm=9.4 - 0.8 * breath, v_arm=4.2 + 0.6 * breath, gap=2.5, h_rad=0.98, v_rad=0.58, angle_rad=angle)
            t1 = (90.0 + math.degrees(angle)) % 360.0
            t2 = (270.0 + math.degrees(angle)) % 360.0
            c1_c, c1_r = comet_arc(lx, ly, size, radius=11.6, half_t=0.68, head_deg=t1, tail_deg=110.0, track_alpha=0.08)
            c2_c, c2_r = comet_arc(lx, ly, size, radius=11.6, half_t=0.68, head_deg=t2, tail_deg=110.0, track_alpha=0.08)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant, comet=(np.maximum(c1_c, c2_c), np.maximum(c1_r, c2_r))), hotspot_px(size, 0, 0)

        elif family == "starcross_minimalist":
            # Minimalist: ONE solitary breathing & gracefully turning ✦ (no 4 corner mini-stars!)
            angle = u * (math.pi / 2.0)
            pulse = math.sin(math.pi * u)
            r_main = 9.4 + 1.0 * pulse
            def shape(x, y):
                return sd_star4(x, y, 0, 0, radius=r_main, concavity=0.945, angle_rad=angle)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

        else:  # starcross
            angle = u * (math.pi / 2.0)
            pulse = math.sin(math.pi * u)
            r_main = 9.8 + 1.2 * pulse
            r_mini = 2.6 - 0.8 * pulse
            def shape(x, y):
                main = sd_star4(x, y, 0, 0, radius=r_main, concavity=0.93, angle_rad=angle)
                minis = [
                    sd_star4(x, y, sx_i * 9.8, sy_i * 9.8, radius=r_mini, concavity=0.86, angle_rad=-angle)
                    for sx_i in (-1, 1)
                    for sy_i in (-1, 1)
                ]
                return sd_union(main, *minis)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    # --- 16. LINK SELECT (60fps .ani) ---
    if role_key == "link":
        breath = 0.5 * (1.0 - math.cos(2.0 * math.pi * t))
        if family == "crossplus":
            dist = 11.2 - 1.8 * breath
            leg = 3.6
            def shape(x, y):
                c = sd_plus_cross(x, y, 0, 0, arm=6.2, half_t=1.0, corner_r=0.3)
                parts = [c]
                for sx_i in (-1, 1):
                    for sy_i in (-1, 1):
                        parts.append(sd_capsule(x, y, sx_i * dist, sy_i * dist, sx_i * (dist - leg), sy_i * dist, 0.72))
                        parts.append(sd_capsule(x, y, sx_i * dist, sy_i * dist, sx_i * dist, sy_i * (dist - leg), 0.72))
                return sd_union(*parts)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

        elif family == "hyphencross":
            bx = 11.8 - 1.8 * breath
            by = 6.2 - 0.6 * breath
            hook = 2.6
            def shape(x, y):
                hc = sd_hyphen_cross(x, y, 0, 0, h_arm=7.2, v_arm=3.6, gap=2.1, h_rad=0.92, v_rad=0.55)
                return sd_union(
                    hc,
                    sd_capsule(x, y, -bx, -by, -bx, by, 0.72),
                    sd_capsule(x, y, -bx, -by, -bx + hook, -by, 0.72),
                    sd_capsule(x, y, -bx, by, -bx + hook, by, 0.72),
                    sd_capsule(x, y, bx, -by, bx, by, 0.72),
                    sd_capsule(x, y, bx, -by, bx - hook, -by, 0.72),
                    sd_capsule(x, y, bx, by, bx - hook, by, 0.72),
                )
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

        elif family == "starcross_minimalist":
            # Minimalist: ONE sleek central ✦ + ultra-clean breathing corner brackets (no 4 corner stars!)
            dist = 10.8 - 1.6 * breath
            leg = 3.0
            def shape(x, y):
                main = sd_star4(x, y, 0, 0, radius=7.4 + 0.45 * breath, concavity=0.945)
                parts = [main]
                for sx_i in (-1, 1):
                    for sy_i in (-1, 1):
                        parts.append(sd_capsule(x, y, sx_i * dist, sy_i * dist, sx_i * (dist - leg), sy_i * dist, 0.60))
                        parts.append(sd_capsule(x, y, sx_i * dist, sy_i * dist, sx_i * dist, sy_i * (dist - leg), 0.60))
                return sd_union(*parts)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

        else:  # starcross
            d = 10.6 - 1.6 * breath
            r_s = 2.4 + 0.55 * breath
            def shape(x, y):
                main = sd_star4(x, y, 0, 0, radius=8.0 + 0.6 * breath, concavity=0.92)
                sparks = [
                    sd_star4(x, y, sx_i * d, sy_i * d, radius=r_s, concavity=0.86)
                    for sx_i in (-1, 1)
                    for sy_i in (-1, 1)
                ]
                return sd_union(main, *sparks)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, 0, 0)

    # --- 17. HELP SELECT (60fps .ani) ---
    if role_key == "help":
        hx, hy = -3.8, -4.2
        bob = -1.15 * math.sin(2.0 * math.pi * t)
        def shape(x, y):
            return sd_union(primary_badge(x, y, hx, hy), sd_question_mark(x, y, 7.2, 6.2 + bob, r=0.72))
        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, variant), hotspot_px(size, hx, hy)

    raise ValueError(f"Unknown role_key: {role_key}")


# ---------------------------------------------------------------------------
# Pack Specs, Installers, and 1920x1080 Showcase Renderers
# ---------------------------------------------------------------------------

CURSOR_SPECS = [
    ("normal.cur",      "Arrow",       "Normal Select",         "cur", "normal",      1, 0),
    ("help.ani",        "Help",        "Help Select",           "ani", "help",       60, 1),
    ("working.ani",     "AppStarting", "Working in Background", "ani", "working",    48, 1),
    ("busy.ani",        "Wait",        "Busy",                  "ani", "busy",       48, 1),
    ("precision.cur",   "Crosshair",   "Precision Select",      "cur", "precision",   1, 0),
    ("text.cur",        "IBeam",       "Text Select",           "cur", "text",        1, 0),
    ("handwriting.cur", "NWPen",       "Handwriting",           "cur", "handwriting", 1, 0),
    ("unavailable.cur", "No",          "Unavailable",           "cur", "unavailable", 1, 0),
    ("vertical.cur",    "SizeNS",      "Vertical Resize",       "cur", "vertical",    1, 0),
    ("horizontal.cur",  "SizeWE",      "Horizontal Resize",     "cur", "horizontal",  1, 0),
    ("diagonal1.cur",   "SizeNWSE",    "Diagonal Resize 1",     "cur", "diagonal1",   1, 0),
    ("diagonal2.cur",   "SizeNESW",    "Diagonal Resize 2",     "cur", "diagonal2",   1, 0),
    ("move.cur",        "SizeAll",     "Move",                  "cur", "move",        1, 0),
    ("alternate.cur",   "UpArrow",     "Alternate Select",      "cur", "alternate",   1, 0),
    ("link.ani",        "Hand",        "Link Select",           "ani", "link",       48, 1),
    ("pin.cur",         "Pin",         "Location Select",       "cur", "pin",         1, 0),
    ("person.cur",      "Person",      "Person Select",         "cur", "person",      1, 0),
]

SOLID_FAMILIES = [
    ("crossplus",            "CrossPlus",            "Cross+ Solid",         "Architectural Square Cross (+) in Super-HD Solid White & Solid Black"),
    ("hyphencross",          "HyphenCross",          "HyphenCross Solid",    "Wide Horizon Cross (-) in Super-HD Solid White & Solid Black"),
    ("starcross",            "StarCross",            "StarCross Special",    "Sculpted 4-Pointed Star in Super-HD Solid White & Solid Black"),
    ("starcross_minimalist", "StarCross-Minimalist", "StarCross Minimalist", "Restrained Minimalist 4-Pointed Star with Clean Utility Cursors"),
    ("crosspixel",           "CrossPixel",           "CrossPixel HD",        "Artisan High-Definition Pixel Art Cross (+) Scaled Cleanly to 256px"),
    ("crossquare",           "Crossquare",           "Crossquare",           "100% Square & Orthogonal Geometry - Zero Circles or Round Caps"),
]


def write_install_inf(out_dir: Path, scheme_name: str, install_folder: str) -> None:
    keys = [
        ("pointer",      "normal.cur"),
        ("help",         "help.ani"),
        ("work",         "working.ani"),
        ("busy",         "busy.ani"),
        ("cross",        "precision.cur"),
        ("text",         "text.cur"),
        ("hand",         "handwriting.cur"),
        ("unavailiable", "unavailable.cur"),
        ("vert",         "vertical.cur"),
        ("horz",         "horizontal.cur"),
        ("dgn1",         "diagonal1.cur"),
        ("dgn2",         "diagonal2.cur"),
        ("move",         "move.cur"),
        ("alternate",    "alternate.cur"),
        ("link",         "link.ani"),
        ("pin",          "pin.cur"),
        ("person",       "person.cur"),
    ]
    scheme_list = ",".join(f"%10%\\%CUR_DIR%\\%{k}%" for k, _ in keys)
    copy_lines = "\n".join(f"%{k}%" for k, _ in keys)
    str_lines = "\n".join(f'{k:<13} = "{fn}"' for k, fn in keys)

    inf = f"""; {scheme_name} - Cross-Special Super-HD Windows Cursor Scheme
; Right-click -> Install (Windows 11: Show more options -> Install)
; Then select "{scheme_name}" in Mouse Properties -> Pointers.

[Version]
signature="$CHICAGO$"

[DefaultInstall]
CopyFiles = Scheme.Cur
AddReg    = Scheme.Reg

[DestinationDirs]
Scheme.Cur = 10,"%CUR_DIR%"

[Scheme.Reg]
HKCU,"Control Panel\\Cursors\\Schemes","%SCHEME_NAME%",,"{scheme_list}"

[Scheme.Cur]
{copy_lines}

[Strings]
CUR_DIR       = "Cursors\\{install_folder}"
SCHEME_NAME   = "{scheme_name}"
{str_lines}
"""
    (out_dir / "Install.inf").write_text(inf, encoding="utf-8", newline="\r\n")


def write_apply_ps1(out_dir: Path, scheme_name: str, install_folder: str) -> None:
    reg_entries = "\n".join(
        f'    "{role}" = Join-Path $InstallDir "{fn}"'
        for fn, role, _, _, _, _, _ in CURSOR_SPECS
    )
    scheme_order = ", ".join(f'"{fn}"' for fn, _, _, _, _, _, _ in CURSOR_SPECS)

    ps1 = f"""<#
.SYNOPSIS
    Installs and immediately activates the "{scheme_name}" cursor scheme (no Admin required).
.EXAMPLE
    powershell -ExecutionPolicy Bypass -File .\\Apply-Cursor.ps1
    powershell -ExecutionPolicy Bypass -File .\\Apply-Cursor.ps1 -RestoreDefault
#>
param(
    [switch]$RestoreDefault
)

$ErrorActionPreference = "Stop"

Add-Type -TypeDefinition @"
using System;
using System.Runtime.InteropServices;
public class CursorRefresh {{
    [DllImport("user32.dll", SetLastError = true)]
    public static extern bool SystemParametersInfo(uint uiAction, uint uiParam, IntPtr pvParam, uint fWinIni);
    public static void Reload() {{
        SystemParametersInfo(0x0057, 0, IntPtr.Zero, 0x01 | 0x02);
    }}
}}
"@

$RegPath = "HKCU:\\Control Panel\\Cursors"

if ($RestoreDefault) {{
    $roles = @("Arrow","Help","AppStarting","Wait","Crosshair","IBeam","NWPen","No","SizeNS","SizeWE","SizeNWSE","SizeNESW","SizeAll","UpArrow","Hand","Pin","Person")
    foreach ($r in $roles) {{
        Set-ItemProperty -Path $RegPath -Name $r -Value "" -Type ExpandString
    }}
    Set-ItemProperty -Path $RegPath -Name "(Default)" -Value "Windows Default"
    Set-ItemProperty -Path $RegPath -Name "Scheme Source" -Value 0
    [CursorRefresh]::Reload()
    Write-Host "Restored Windows Default cursor scheme." -ForegroundColor Green
    exit 0
}}

$SrcDir = Split-Path -Parent $MyInvocation.MyCommand.Path
$InstallDir = Join-Path $env:LOCALAPPDATA "Cursors\\{install_folder}"
New-Item -ItemType Directory -Path $InstallDir -Force | Out-Null

$Files = @({scheme_order})
foreach ($f in $Files) {{
    Copy-Item -Path (Join-Path $SrcDir $f) -Destination (Join-Path $InstallDir $f) -Force
}}

$Map = @{{
{reg_entries}
}}

foreach ($kv in $Map.GetEnumerator()) {{
    Set-ItemProperty -Path $RegPath -Name $kv.Key -Value $kv.Value -Type ExpandString
}}

$SchemePath = "HKCU:\\Control Panel\\Cursors\\Schemes"
if (-not (Test-Path $SchemePath)) {{
    New-Item -Path $SchemePath -Force | Out-Null
}}
$SchemeValue = ($Files | ForEach-Object {{ Join-Path $InstallDir $_ }}) -join ","
Set-ItemProperty -Path $SchemePath -Name "{scheme_name}" -Value $SchemeValue -Type ExpandString
Set-ItemProperty -Path $RegPath -Name "(Default)" -Value "{scheme_name}"
Set-ItemProperty -Path $RegPath -Name "Scheme Source" -Value 1

[CursorRefresh]::Reload()
Write-Host "Applied '{scheme_name}' cursor scheme! Installed to: $InstallDir" -ForegroundColor Cyan
"""
    (out_dir / "Apply-Cursor.ps1").write_text(ps1, encoding="utf-8")


def _load_font(candidates: Sequence[str], size: int):
    fonts_dir = Path(r"C:\Windows\Fonts")
    for name in candidates:
        p = fonts_dir / name
        if p.exists():
            return ImageFont.truetype(str(p), size=size)
    return ImageFont.load_default()


def _apply_xor_grid_onto_rgb(canvas_arr: np.ndarray, grid: np.ndarray, x0: int, y0: int) -> None:
    """Applies true bitwise XOR screen inversion (~bg) onto an RGB uint8 numpy canvas."""
    h, w = grid.shape
    region = canvas_arr[y0:y0 + h, x0:x0 + w]
    inv_mask = (grid == INVERT)
    region[inv_mask] = 255 - region[inv_mask]


def render_family_showcase_1080p(
    family_key: str,
    title: str,
    subtitle: str,
    white_96: list[tuple[str, str, str, list[Image.Image], int]],
    black_96: list[tuple[str, str, str, list[Image.Image], int]],
    out_gif: Path,
    out_png: Path,
) -> None:
    W, H = 1920, 1080
    total_steps = 48

    f_title = _load_font(["segoeuib.ttf", "arialbd.ttf"], 34)
    f_sub = _load_font(["segoeui.ttf", "arial.ttf"], 16)
    f_pill = _load_font(["segoeuib.ttf", "arialbd.ttf"], 13)
    f_label = _load_font(["segoeuib.ttf", "arialbd.ttf"], 18)
    f_file = _load_font(["CascadiaMono.ttf", "consola.ttf", "segoeui.ttf"], 14)
    f_footer = _load_font(["segoeui.ttf", "arial.ttf"], 14)

    bg_col = (11, 13, 18)
    card_bg = (20, 23, 32)
    border_dim = (40, 46, 62)
    border_ani = (148, 163, 184)
    dark_bg = (16, 18, 25)
    light_bg = (242, 244, 248)
    mid_bg = (128, 132, 142)
    text_main = (242, 245, 250)
    text_muted = (140, 150, 172)
    accent = (226, 232, 240)

    base = Image.new("RGBA", (W, H), bg_col + (255,))
    draw = ImageDraw.Draw(base)

    emblem_im, _ = render_cursor_for_family(family_key, "normal", 48, SOLID_WHITE, STANDARD_VARIANT)
    base.alpha_composite(emblem_im, (54, 32))

    draw.text((112, 27), title, fill=text_main, font=f_title)
    draw.text((112, 68), f"{subtitle}  |  17 Cursors  |  32-256px 32-bit RGBA", fill=text_muted, font=f_sub)

    badge_mid = "HD Pixel Art" if family_key == "crosspixel" else ("100% Square SDF" if family_key == "crossquare" else "SDF Super-HD")
    pills = [
        ("Solid White & Black", (30, 35, 48), text_main),
        (badge_mid, (36, 42, 58), accent),
        ("60 FPS .ani", (30, 35, 48), text_main),
    ]
    px_right = W - 55
    for ptext, pfill, ptcol in reversed(pills):
        bb = draw.textbbox((0, 0), ptext, font=f_pill)
        pw = (bb[2] - bb[0]) + 24
        px0 = px_right - pw
        draw.rounded_rectangle([px0, 41, px_right, 71], radius=15, fill=pfill, outline=(66, 74, 96))
        draw.text((px0 + 12, 47), ptext, fill=ptcol, font=f_pill)
        px_right = px0 - 10
    draw.line([(55, 102), (W - 55, 102)], fill=(30, 35, 48), width=1)

    cols = 6
    start_x, start_y = 55, 118
    gap_x, gap_y = 20, 20
    card_w, card_h = 285, 294
    stage_pad = 14
    stage_w = card_w - 2 * stage_pad
    stage_h = 196
    half_w = stage_w // 2

    ani_slots = []

    def draw_chrome(slot_idx: int, label: str, sublabel: str, is_ani: bool = False, is_macro: bool = False):
        r, c = divmod(slot_idx, cols)
        x0 = start_x + c * (card_w + gap_x)
        y0 = start_y + r * (card_h + gap_y)
        draw.rounded_rectangle(
            [x0, y0, x0 + card_w, y0 + card_h],
            radius=14,
            fill=card_bg,
            outline=border_ani if (is_ani or is_macro) else border_dim,
            width=1,
        )
        sx0, sy0 = x0 + stage_pad, y0 + stage_pad
        if is_macro:
            draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], fill=mid_bg)
            draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], outline=border_ani, width=1)
        else:
            draw.rectangle([sx0, sy0, sx0 + half_w - 1, sy0 + stage_h - 1], fill=dark_bg)
            draw.rectangle([sx0 + half_w, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], fill=light_bg)
            draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], outline=(46, 52, 68), width=1)

        if is_ani:
            bx1 = sx0 + stage_w - 8
            by0 = sy0 + 8
            btxt = "60 FPS"
            bb = draw.textbbox((0, 0), btxt, font=f_pill)
            bw = (bb[2] - bb[0]) + 14
            draw.rounded_rectangle([bx1 - bw, by0, bx1, by0 + 22], radius=6, fill=(24, 28, 38), outline=(96, 108, 134))
            draw.text((bx1 - bw + 7, by0 + 2), btxt, fill=text_main, font=f_pill)

        cx_card = x0 + card_w // 2
        lb = draw.textbbox((0, 0), label, font=f_label)
        draw.text((cx_card - (lb[2] - lb[0]) // 2, y0 + stage_pad + stage_h + 14), label, fill=text_main, font=f_label)
        sb = draw.textbbox((0, 0), sublabel, font=f_file)
        draw.text(
            (cx_card - (sb[2] - sb[0]) // 2, y0 + stage_pad + stage_h + 44),
            sublabel,
            fill=accent if (is_ani or is_macro) else text_muted,
            font=f_file,
        )
        return sx0, sy0

    cur_size = 96
    for idx, ((fn, label, kind, w_imgs, jif), (_, _, _, b_imgs, _)) in enumerate(zip(white_96, black_96)):
        is_ani = kind == "ani"
        sub = f"{fn}  ({60 // jif}fps)" if is_ani else fn
        sx0, sy0 = draw_chrome(idx, label, sub, is_ani=is_ani)
        left_x = sx0 + (half_w - cur_size) // 2
        right_x = sx0 + half_w + ((stage_w - half_w) - cur_size) // 2
        cy = sy0 + (stage_h - cur_size) // 2
        if not is_ani:
            base.alpha_composite(w_imgs[0], (left_x, cy))
            base.alpha_composite(b_imgs[0], (right_x, cy))
        else:
            ani_slots.append((left_x, right_x, cy, w_imgs, b_imgs))

    m_sx0, m_sy0 = draw_chrome(17, "White & Black on 50% Gray", "Standard + NoShadows/Borders", is_macro=True)
    m_sz = 116
    resample_m = Image.Resampling.NEAREST if family_key == "crosspixel" else Image.Resampling.LANCZOS
    w_macro = [render_cursor_for_family(family_key, "busy", 128, SOLID_WHITE, STANDARD_VARIANT, f, total_steps)[0].resize((m_sz, m_sz), resample_m) for f in range(total_steps)]
    b_macro = [render_cursor_for_family(family_key, "busy", 128, SOLID_BLACK, STANDARD_VARIANT, f, total_steps)[0].resize((m_sz, m_sz), resample_m) for f in range(total_steps)]
    m_lx = m_sx0 + 10
    m_rx = m_sx0 + stage_w - m_sz - 10
    m_cy = m_sy0 + (stage_h - m_sz) // 2

    ftxt = "github.com/dotarma/cross-special   |   Left: Solid White (on Dark UI)   |   Right: Solid Black (on Light UI)"
    fb = draw.textbbox((0, 0), ftxt, font=f_footer)
    draw.text(((W - (fb[2] - fb[0])) // 2, H - 30), ftxt, fill=(104, 114, 136), font=f_footer)

    def compose_step(step: int) -> Image.Image:
        fr = base.copy()
        for lx_p, rx_p, cy_p, w_im, b_im in ani_slots:
            fi = int((step / total_steps) * len(w_im)) % len(w_im)
            fr.alpha_composite(w_im[fi], (lx_p, cy_p))
            fr.alpha_composite(b_im[fi], (rx_p, cy_p))
        fr.alpha_composite(w_macro[step], (m_lx, m_cy))
        fr.alpha_composite(b_macro[step], (m_rx, m_cy))
        return fr.convert("RGB")

    still_rgb = compose_step(12)
    still_rgb.save(out_png, optimize=True)

    pal_img = still_rgb.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    gif_frames = [compose_step(s).quantize(palette=pal_img, dither=Image.Dither.NONE) for s in range(total_steps)]
    gif_frames[0].save(
        out_gif,
        save_all=True,
        append_images=gif_frames[1:],
        duration=20,
        loop=0,
        optimize=True,
        disposal=1,
    )


def render_invert_showcase_1080p(
    inv_key: str,
    title: str,
    subtitle: str,
    grids_96: list[tuple[str, str, str, list[np.ndarray], int]],
    out_gif: Path,
    out_png: Path,
) -> None:
    """1920x1080 real hardware-XOR simulation showcase for any Super-HD Invert family."""
    W, H = 1920, 1080
    total_steps = 48

    f_title = _load_font(["segoeuib.ttf", "arialbd.ttf"], 34)
    f_sub = _load_font(["segoeui.ttf", "arial.ttf"], 16)
    f_pill = _load_font(["segoeuib.ttf", "arialbd.ttf"], 13)
    f_label = _load_font(["segoeuib.ttf", "arialbd.ttf"], 18)
    f_file = _load_font(["CascadiaMono.ttf", "consola.ttf", "segoeui.ttf"], 14)
    f_footer = _load_font(["segoeui.ttf", "arial.ttf"], 14)

    bg_col = (11, 13, 18)
    card_bg = (20, 23, 32)
    border_dim = (40, 46, 62)
    border_ani = (148, 163, 184)
    dark_bg = (14, 16, 22)
    light_bg = (244, 246, 250)
    text_main = (242, 245, 250)
    text_muted = (140, 150, 172)
    accent = (125, 211, 252)

    base = Image.new("RGB", (W, H), bg_col)
    draw = ImageDraw.Draw(base)

    # Split emblem box demonstrating real XOR right in header
    draw.rectangle([54, 32, 78, 80], fill=dark_bg)
    draw.rectangle([78, 32, 102, 80], fill=light_bg)
    draw.rectangle([54, 32, 102, 80], outline=(80, 90, 114))
    emblem_g, _ = render_invert_for_family(inv_key, "normal", 48)

    draw.text((114, 27), title, fill=text_main, font=f_title)
    draw.text((114, 68), f"{subtitle}  |  17 Cursors  |  32-256px True 1bpp XOR", fill=text_muted, font=f_sub)

    mid_badge = "32-256px Pixel XOR" if inv_key == "crosspixel_invert" else ("100% Square XOR" if inv_key == "crossquare_invert" else "32-256px Native SDF")
    pills = [
        ("True Hardware XOR", (24, 38, 54), accent),
        (mid_badge, (30, 35, 48), text_main),
        ("60 FPS .ani", (30, 35, 48), text_main),
    ]
    px_right = W - 55
    for ptext, pfill, ptcol in reversed(pills):
        bb = draw.textbbox((0, 0), ptext, font=f_pill)
        pw = (bb[2] - bb[0]) + 24
        px0 = px_right - pw
        draw.rounded_rectangle([px0, 41, px_right, 71], radius=15, fill=pfill, outline=(66, 74, 96))
        draw.text((px0 + 12, 47), ptext, fill=ptcol, font=f_pill)
        px_right = px0 - 10
    draw.line([(55, 102), (W - 55, 102)], fill=(30, 35, 48), width=1)

    cols = 6
    start_x, start_y = 55, 118
    gap_x, gap_y = 20, 20
    card_w, card_h = 285, 294
    stage_pad = 14
    stage_w = card_w - 2 * stage_pad
    stage_h = 196
    half_w = stage_w // 2

    base_arr = np.array(base, dtype=np.uint8)
    _apply_xor_grid_onto_rgb(base_arr, emblem_g, 54, 32)
    base = Image.fromarray(base_arr, mode="RGB")
    draw = ImageDraw.Draw(base)

    ani_slots = []

    def draw_chrome(slot_idx: int, label: str, sublabel: str, is_ani: bool = False, is_spectrum: bool = False):
        r, c = divmod(slot_idx, cols)
        x0 = start_x + c * (card_w + gap_x)
        y0 = start_y + r * (card_h + gap_y)
        draw.rounded_rectangle(
            [x0, y0, x0 + card_w, y0 + card_h],
            radius=14,
            fill=card_bg,
            outline=border_ani if (is_ani or is_spectrum) else border_dim,
            width=1,
        )
        sx0, sy0 = x0 + stage_pad, y0 + stage_pad
        if not is_spectrum:
            draw.rectangle([sx0, sy0, sx0 + half_w - 1, sy0 + stage_h - 1], fill=dark_bg)
            draw.rectangle([sx0 + half_w, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], fill=light_bg)
            draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], outline=(46, 52, 68), width=1)
        else:
            # 4 crisp vivid color quadrants proving true RGB bitwise XOR (~R, ~G, ~B)
            qw, qh = stage_w // 2, stage_h // 2
            draw.rectangle([sx0, sy0, sx0 + qw - 1, sy0 + qh - 1], fill=(220, 48, 64))
            draw.rectangle([sx0 + qw, sy0, sx0 + stage_w - 1, sy0 + qh - 1], fill=(32, 130, 235))
            draw.rectangle([sx0, sy0 + qh, sx0 + qw - 1, sy0 + stage_h - 1], fill=(24, 178, 96))
            draw.rectangle([sx0 + qw, sy0 + qh, sx0 + stage_w - 1, sy0 + stage_h - 1], fill=(242, 196, 36))
            draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], outline=border_ani, width=1)

        if is_ani:
            bx1 = sx0 + stage_w - 8
            by0 = sy0 + 8
            btxt = "60 FPS"
            bb = draw.textbbox((0, 0), btxt, font=f_pill)
            bw = (bb[2] - bb[0]) + 14
            draw.rounded_rectangle([bx1 - bw, by0, bx1, by0 + 22], radius=6, fill=(24, 28, 38), outline=(96, 108, 134))
            draw.text((bx1 - bw + 7, by0 + 2), btxt, fill=text_main, font=f_pill)

        cx_card = x0 + card_w // 2
        lb = draw.textbbox((0, 0), label, font=f_label)
        draw.text((cx_card - (lb[2] - lb[0]) // 2, y0 + stage_pad + stage_h + 14), label, fill=text_main, font=f_label)
        sb = draw.textbbox((0, 0), sublabel, font=f_file)
        draw.text(
            (cx_card - (sb[2] - sb[0]) // 2, y0 + stage_pad + stage_h + 44),
            sublabel,
            fill=accent if (is_ani or is_spectrum) else text_muted,
            font=f_file,
        )
        return sx0, sy0

    cur_size = 96
    static_ops = []
    for idx, (fn, label, kind, g_list, jif) in enumerate(grids_96):
        is_ani = kind == "ani"
        sub = f"{fn}  ({60 // jif}fps)" if is_ani else fn
        sx0, sy0 = draw_chrome(idx, label, sub, is_ani=is_ani)
        cx = sx0 + (stage_w - cur_size) // 2
        cy = sy0 + (stage_h - cur_size) // 2
        if not is_ani:
            static_ops.append((g_list[0], cx, cy))
        else:
            ani_slots.append((cx, cy, g_list))

    m_sx0, m_sy0 = draw_chrome(17, "Live RGB Color XOR", "128px Native Hardware Invert", is_spectrum=True)
    m_grids = [render_invert_for_family(inv_key, "busy", 128, f, total_steps)[0] for f in range(total_steps)]
    m_cx = m_sx0 + (stage_w - 128) // 2
    m_cy = m_sy0 + (stage_h - 128) // 2

    ftxt = f"github.com/dotarma/cross-special   |   {title}: True 1bpp Hardware XOR (~ScreenColor) up to 256x256"
    fb = draw.textbbox((0, 0), ftxt, font=f_footer)
    draw.text(((W - (fb[2] - fb[0])) // 2, H - 30), ftxt, fill=(104, 114, 136), font=f_footer)

    base_arr = np.array(base, dtype=np.uint8)
    for g, cx, cy in static_ops:
        _apply_xor_grid_onto_rgb(base_arr, g, cx, cy)

    def compose_step(step: int) -> Image.Image:
        arr = base_arr.copy()
        for cx, cy, g_list in ani_slots:
            fi = int((step / total_steps) * len(g_list)) % len(g_list)
            _apply_xor_grid_onto_rgb(arr, g_list[fi], cx, cy)
        _apply_xor_grid_onto_rgb(arr, m_grids[step], m_cx, m_cy)
        return Image.fromarray(arr, mode="RGB")

    still_rgb = compose_step(12)
    still_rgb.save(out_png, optimize=True)

    pal_img = still_rgb.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    gif_frames = [compose_step(s).quantize(palette=pal_img, dither=Image.Dither.NONE) for s in range(total_steps)]
    gif_frames[0].save(
        out_gif,
        save_all=True,
        append_images=gif_frames[1:],
        duration=20,
        loop=0,
        optimize=True,
        disposal=1,
    )


def render_series_comparison_1080p(out_gif: Path, out_png: Path) -> None:
    """
    1920x1080 side-by-side matrix comparing all 4 Style Series:
      Columns: Standard | NoShadows | NoBorders | NoShadows+Borders
      Rows:    All 6 Solid Families (showing Normal + Live Busy animation on Dark | Mid-Gray | Light!)
    """
    W, H = 1920, 1080
    total_steps = 36

    f_title = _load_font(["segoeuib.ttf", "arialbd.ttf"], 32)
    f_sub = _load_font(["segoeui.ttf", "arial.ttf"], 15)
    f_col = _load_font(["segoeuib.ttf", "arialbd.ttf"], 18)
    f_col_sub = _load_font(["segoeui.ttf", "arial.ttf"], 13)
    f_row = _load_font(["segoeuib.ttf", "arialbd.ttf"], 16)
    f_footer = _load_font(["segoeui.ttf", "arial.ttf"], 14)

    bg_col = (11, 13, 18)
    card_bg = (20, 23, 32)
    text_main = (242, 245, 250)
    text_muted = (140, 150, 172)
    accent = (125, 211, 252)

    base = Image.new("RGBA", (W, H), bg_col + (255,))
    draw = ImageDraw.Draw(base)

    draw.text((55, 24), "Cross-Special — Variant Series Matrix", fill=text_main, font=f_title)
    draw.text(
        (55, 62),
        "Direct comparison of Standard vs NoShadows vs NoBorders vs NoShadows+Borders across all 6 solid families (White & Black)",
        fill=text_muted,
        font=f_sub,
    )
    draw.line([(55, 92), (W - 55, 92)], fill=(30, 35, 48), width=1)

    label_w = 215
    start_x = 55 + label_w
    col_gap = 16
    col_w = (W - 55 - start_x - 3 * col_gap) // 4  # ~388
    header_y = 104
    grid_y = 158
    row_gap = 12
    row_h = (H - grid_y - 46 - 5 * row_gap) // 6  # ~136

    col_meta = [
        (STANDARD_VARIANT, "Standard", "Border ON  |  Shadow ON"),
        (VARIANT_SERIES[0], "NoShadows Series", "Border ON  |  Shadow OFF"),
        (VARIANT_SERIES[1], "NoBorders Series", "Border OFF  |  Shadow ON"),
        (VARIANT_SERIES[2], "NoShadows+Borders", "Border OFF  |  Shadow OFF"),
    ]

    for ci, (_, ctitle, csub) in enumerate(col_meta):
        cx0 = start_x + ci * (col_w + col_gap)
        cx_mid = cx0 + col_w // 2
        tb = draw.textbbox((0, 0), ctitle, font=f_col)
        draw.text((cx_mid - (tb[2] - tb[0]) // 2, header_y), ctitle, fill=accent if ci > 0 else text_main, font=f_col)
        sb = draw.textbbox((0, 0), csub, font=f_col_sub)
        draw.text((cx_mid - (sb[2] - sb[0]) // 2, header_y + 24), csub, fill=text_muted, font=f_col_sub)

    cur_sz = 96
    ani_placements = []

    for ri, (fam_key, _, fam_title, _) in enumerate(SOLID_FAMILIES):
        ry0 = grid_y + ri * (row_h + row_gap)
        # Row label card
        draw.rounded_rectangle([55, ry0, 55 + label_w - 14, ry0 + row_h], radius=10, fill=card_bg, outline=(40, 46, 62))
        draw.text((70, ry0 + row_h // 2 - 19), fam_title, fill=text_main, font=f_row)
        draw.text((70, ry0 + row_h // 2 + 5), "Normal + Busy 60fps", fill=text_muted, font=f_col_sub)

        for ci, (var, _, _) in enumerate(col_meta):
            cx0 = start_x + ci * (col_w + col_gap)
            # 3 backdrop bands inside each cell: Dark (left 1/3), Mid-Gray (mid 1/3), Light (right 1/3)
            tw = col_w // 3
            draw.rectangle([cx0, ry0, cx0 + tw - 1, ry0 + row_h - 1], fill=(16, 18, 25))
            draw.rectangle([cx0 + tw, ry0, cx0 + 2 * tw - 1, ry0 + row_h - 1], fill=(128, 132, 142))
            draw.rectangle([cx0 + 2 * tw, ry0, cx0 + col_w - 1, ry0 + row_h - 1], fill=(242, 244, 248))
            draw.rectangle([cx0, ry0, cx0 + col_w - 1, ry0 + row_h - 1], outline=(52, 60, 80), width=1)

            cy = ry0 + (row_h - cur_sz) // 2
            # Left (Dark): Solid White Normal
            w_norm, _ = render_cursor_for_family(fam_key, "normal", cur_sz, SOLID_WHITE, var)
            base.alpha_composite(w_norm, (cx0 + (tw - cur_sz) // 2, cy))
            # Right (Light): Solid Black Normal
            b_norm, _ = render_cursor_for_family(fam_key, "normal", cur_sz, SOLID_BLACK, var)
            base.alpha_composite(b_norm, (cx0 + 2 * tw + ((col_w - 2 * tw) - cur_sz) // 2, cy))
            # Center (50% Gray): Animated Solid White Busy (proves shadow/border behavior on neutral gray!)
            busy_frames = [
                render_cursor_for_family(fam_key, "busy", cur_sz, SOLID_WHITE, var, f, total_steps)[0]
                for f in range(total_steps)
            ]
            ani_placements.append((cx0 + tw + (tw - cur_sz) // 2, cy, busy_frames))

    ftxt = "github.com/dotarma/cross-special   |   Each cell: Solid White on Dark (Left)  •  Animated White Busy on 50% Gray (Center)  •  Solid Black on Light (Right)"
    fb = draw.textbbox((0, 0), ftxt, font=f_footer)
    draw.text(((W - (fb[2] - fb[0])) // 2, H - 30), ftxt, fill=(104, 114, 136), font=f_footer)

    def compose_step(step: int) -> Image.Image:
        fr = base.copy()
        for px, py, frames in ani_placements:
            fr.alpha_composite(frames[step], (px, py))
        return fr.convert("RGB")

    still_rgb = compose_step(9)
    still_rgb.save(out_png, optimize=True)

    pal_img = still_rgb.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
    gif_frames = [compose_step(s).quantize(palette=pal_img, dither=Image.Dither.NONE) for s in range(total_steps)]
    gif_frames[0].save(
        out_gif,
        save_all=True,
        append_images=gif_frames[1:],
        duration=25,
        loop=0,
        optimize=True,
        disposal=1,
    )


# ---------------------------------------------------------------------------
# Parallel Pack Builders
# ---------------------------------------------------------------------------

def build_solid_pack(
    root_dir: Path,
    family_key: str,
    folder_prefix: str,
    pal: SolidPalette,
    variant: StyleVariant,
    return_preview: bool = False,
) -> list[tuple[str, str, str, list[Image.Image], int]] | None:
    folder_name = f"{folder_prefix}-{pal.key}"
    if variant.subfolder:
        out_dir = root_dir / variant.subfolder / folder_name
        install_folder = f"{folder_name}-{variant.key}"
        scheme_name = f"{folder_prefix.replace('-', ' ')} {pal.key} ({variant.label})"
    else:
        out_dir = root_dir / folder_name
        install_folder = folder_name
        scheme_name = f"{folder_prefix.replace('-', ' ')} {pal.key}"

    out_dir.mkdir(parents=True, exist_ok=True)
    imgs_96_list: list[tuple[str, str, str, list[Image.Image], int]] = []

    for fn, _role, label, kind, role_key, n_frames, jif_rate in CURSOR_SPECS:
        target = out_dir / fn
        if kind == "cur":
            entries = [render_cursor_for_family(family_key, role_key, s, pal, variant) for s in CUR_SIZES]
            target.write_bytes(encode_cur(entries))
            if return_preview:
                imgs_96_list.append((fn, label, kind, [entries[2][0]], jif_rate))
        else:
            ani_frames: list[bytes] = []
            imgs96: list[Image.Image] = []
            for f in range(n_frames):
                entries = [render_cursor_for_family(family_key, role_key, s, pal, variant, f, n_frames) for s in ANI_SIZES]
                ani_frames.append(encode_cur(entries))
                if return_preview:
                    imgs96.append(entries[1][0])
            target.write_bytes(encode_ani(ani_frames, jif_rate=jif_rate, name=f"{scheme_name} - {label}", author=scheme_name))
            if return_preview:
                imgs_96_list.append((fn, label, kind, imgs96, jif_rate))

    write_install_inf(out_dir, scheme_name, install_folder)
    write_apply_ps1(out_dir, scheme_name, install_folder)
    return imgs_96_list if return_preview else None


def _build_family_job(args_tuple: tuple[Path, str, str, str, str, bool]) -> str:
    root_dir, fam_key, prefix, title, subtitle, build_series = args_tuple
    prev_dir = root_dir / "previews"
    prev_dir.mkdir(parents=True, exist_ok=True)

    # 1. Standard Edition (White & Black) + 1920x1080 Showcase GIF/PNG
    w96 = build_solid_pack(root_dir, fam_key, prefix, SOLID_WHITE, STANDARD_VARIANT, return_preview=True)
    b96 = build_solid_pack(root_dir, fam_key, prefix, SOLID_BLACK, STANDARD_VARIANT, return_preview=True)
    assert w96 is not None and b96 is not None
    render_family_showcase_1080p(
        fam_key,
        title,
        subtitle,
        w96,
        b96,
        prev_dir / f"{fam_key}_1920x1080.gif",
        prev_dir / f"{fam_key}_1920x1080.png",
    )

    # 2. All 3 Variant Series (NoShadows, NoBorders, NoShadows+Borders) x White & Black
    if build_series:
        for var in VARIANT_SERIES:
            build_solid_pack(root_dir, fam_key, prefix, SOLID_WHITE, var, return_preview=False)
            build_solid_pack(root_dir, fam_key, prefix, SOLID_BLACK, var, return_preview=False)

    return f"Completed family '{prefix}' (Standard + {'3 Series' if build_series else 'Standard only'}) + 1080p preview"


def _build_invert_job(args_tuple: tuple[Path, str, str, str, str, str]) -> str:
    root_dir, inv_key, folder_name, scheme_name, title, subtitle = args_tuple
    out_dir = root_dir / folder_name
    out_dir.mkdir(parents=True, exist_ok=True)
    prev_dir = root_dir / "previews"
    prev_dir.mkdir(parents=True, exist_ok=True)

    grids_96: list[tuple[str, str, str, list[np.ndarray], int]] = []
    for fn, _role, label, kind, role_key, n_frames, jif_rate in CURSOR_SPECS:
        target = out_dir / fn
        if kind == "cur":
            entries = [render_invert_for_family(inv_key, role_key, s) for s in CUR_SIZES]
            target.write_bytes(encode_cur_1bpp(entries))
            grids_96.append((fn, label, kind, [entries[2][0]], jif_rate))
        else:
            ani_frames: list[bytes] = []
            g96: list[np.ndarray] = []
            for f in range(n_frames):
                entries = [render_invert_for_family(inv_key, role_key, s, f, n_frames) for s in ANI_SIZES]
                ani_frames.append(encode_cur_1bpp(entries))
                g96.append(entries[1][0])
            target.write_bytes(encode_ani(ani_frames, jif_rate=jif_rate, name=f"{scheme_name} - {label}", author=scheme_name))
            grids_96.append((fn, label, kind, g96, jif_rate))

    write_install_inf(out_dir, scheme_name, folder_name)
    write_apply_ps1(out_dir, scheme_name, folder_name)
    render_invert_showcase_1080p(
        inv_key,
        title,
        subtitle,
        grids_96,
        prev_dir / f"{inv_key}_1920x1080.gif",
        prev_dir / f"{inv_key}_1920x1080.png",
    )
    return f"Completed '{folder_name}' (Super-HD 1bpp Hardware XOR up to 256px) + 1080p preview"


def _build_series_matrix_job(root_dir: Path) -> str:
    prev_dir = root_dir / "previews"
    prev_dir.mkdir(parents=True, exist_ok=True)
    render_series_comparison_1080p(
        prev_dir / "series_comparison_1920x1080.gif",
        prev_dir / "series_comparison_1920x1080.png",
    )
    return "Completed 1920x1080 Series Comparison Matrix showcase"


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Cross-Special Super-HD Windows cursors & variant series.")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    parser.add_argument("--workers", type=int, default=min(8, max(1, os.cpu_count() or 4)))
    parser.add_argument("--no-series", action="store_true", help="Skip NoShadows/NoBorders/NoShadows+Borders series")
    parser.add_argument("--only-invert", action="store_true", help="Only build the 4 Super-HD Hardware XOR Invert packs")
    args = parser.parse_args()

    build_series = not args.no_series
    jobs = [(args.out, k, p, t, s, build_series) for k, p, t, s in SOLID_FAMILIES]
    inv_jobs = [(args.out, ik, fn, sn, ti, sub) for ik, fn, sn, ti, sub in INVERT_FAMILIES]

    print(f"Building Cross-Special collection with {args.workers} worker processes...")
    with concurrent.futures.ProcessPoolExecutor(max_workers=args.workers) as ex:
        futs = [ex.submit(_build_invert_job, ij) for ij in inv_jobs]
        if not args.only_invert:
            futs.extend(ex.submit(_build_family_job, j) for j in jobs)
            if build_series:
                futs.append(ex.submit(_build_series_matrix_job, args.out))
        for fut in concurrent.futures.as_completed(futs):
            print("  [OK]", fut.result(), flush=True)

    print("All Cross-Special packs and 1920x1080 previews generated successfully!")


if __name__ == "__main__":
    main()
