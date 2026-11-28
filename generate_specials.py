#!/usr/bin/env python3
"""
Cross-Special — Super-HD Solid White & Solid Black Windows Cursor Collection.

Generates 6 complete Super-HD 32-bit RGBA Windows cursor packs (3 geometric families x 2 solid colorways):
  1. CrossPlus-White   & CrossPlus-Black   (+)  — Architectural square cross in crisp Solid White / Solid Black
  2. HyphenCross-White & HyphenCross-Black (-)  — Wide aerodynamic horizon cross in crisp Solid White / Solid Black
  3. StarCross-White   & StarCross-Black   (✦)  — Sculpted 4-pointed astroid star with twinkling 60 FPS animations

Every pack includes:
  - 17 Windows cursor roles (13 static .cur up to 256x256 + 4 animated 60 FPS .ani up to 128x128)
  - Analytical Signed Distance Field (SDF) sub-pixel anti-aliasing + crisp opposite hairline rim + soft drop shadow
  - Install.inf + zero-UAC Apply-Cursor.ps1 (with -RestoreDefault)
  - 1920x1080 animated showcase GIF & lossless PNG per family showing both Solid White & Solid Black editions
"""

from __future__ import annotations

import argparse
import io
import math
import struct
from dataclasses import dataclass
from pathlib import Path
from typing import Sequence

import numpy as np
from PIL import Image, ImageDraw, ImageFont

CUR_SIZES = (256, 128, 96, 64, 48, 32)
ANI_SIZES = (128, 96, 64, 48, 32)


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


# ---------------------------------------------------------------------------
# Binary Encoders: PNG-in-CUR (32-bit RGBA) & RIFF ACON .ANI
# ---------------------------------------------------------------------------

def encode_png(img_rgba: Image.Image) -> bytes:
    buf = io.BytesIO()
    img_rgba.save(buf, format="PNG", compress_level=6, optimize=False)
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


def sd_star4(
    lx: np.ndarray,
    ly: np.ndarray,
    cx: float = 0.0,
    cy: float = 0.0,
    radius: float = 11.0,
    concavity: float = 0.94,
    angle_rad: float = 0.0,
) -> np.ndarray:
    """
    Exact Euclidean SDF for a sculpted 4-pointed astroid sparkle star (✦)!
    Constructed by subtracting 4 circular arcs centered at (±radius, ±radius) of radius
    (concavity * radius) from a bounding square [-radius, +radius]^2.
    Produces razor-sharp sweeping concave waists and crisp 4-way star points with uniform rim width!
    """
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
# Super-HD Solid Compositor (Pure Solid Core + Crisp Opposite Rim + Soft Shadow)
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


def shade_solid_sdf(
    size: int,
    d_body: np.ndarray,
    d_shadow: np.ndarray,
    pal: SolidPalette,
    comet: tuple[np.ndarray, np.ndarray] | None = None,
    rim_width: float = 0.82,
) -> Image.Image:
    _, _, scale = get_grid(size)
    aa = 0.60 / scale
    rim_w = max(rim_width, 0.92 / scale)

    rgb = np.zeros((size, size, 3), dtype=np.float32)
    alpha = np.zeros((size, size), dtype=np.float32)

    # 1) Soft ambient drop shadow
    sigma = 1.55
    ds = np.maximum(d_shadow - rim_w * 0.5, 0.0)
    sh_a = pal.shadow_alpha * np.exp(-(ds * ds) / (2.0 * sigma * sigma))
    sh_a = np.where(sh_a > 0.012, sh_a, 0.0)
    rgb, alpha = alpha_over(rgb, alpha, pal.shadow_rgb, sh_a)

    # 2) Optional monochrome solid comet trail (opposite rim backing + pure solid core)
    if comet is not None:
        c_core, c_rim = comet
        rgb, alpha = alpha_over(rgb, alpha, pal.comet_back_rgb, c_rim)
        rgb, alpha = alpha_over(rgb, alpha, pal.comet_rgb, c_core)

    # 3) Razor-sharp opposite-polarity hairline rim
    rim_cov = smoothstep(rim_w + aa, rim_w - aa, d_body)
    rgb, alpha = alpha_over(rgb, alpha, pal.rim_rgb, rim_cov)

    # 4) Pure crisp solid core fill (flat 100% solid White or solid Black!)
    core_cov = smoothstep(aa, -aa, d_body)
    rgb, alpha = alpha_over(rgb, alpha, pal.core_rgb, core_cov)

    rgba = np.empty((size, size, 4), dtype=np.uint8)
    rgba[..., :3] = np.clip(np.round(rgb), 0, 255).astype(np.uint8)
    rgba[..., 3] = np.clip(np.round(alpha * 255.0), 0, 255).astype(np.uint8)
    return Image.fromarray(rgba, mode="RGBA")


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
# Family-Specific Cursor Shape Builders (CrossPlus | HyphenCross | StarCross)
# ---------------------------------------------------------------------------

def render_cursor_for_family(
    family: str,
    role_key: str,
    size: int,
    pal: SolidPalette,
    frame: int = 0,
    total: int = 1,
) -> tuple[Image.Image, tuple[int, int]]:
    lx, ly, _ = get_grid(size)
    sx, sy = sh_xy(size)
    t = frame / max(1, total)

    # Helper: compact primary emblem at (hx, hy) for badge cursors (help / pin / person)
    def primary_badge(x, y, hx, hy):
        if family == "crossplus":
            return sd_plus_cross(x, y, hx, hy, arm=6.6, half_t=1.0, corner_r=0.3)
        elif family == "hyphencross":
            return sd_hyphen_cross(x, y, hx, hy, h_arm=7.6, v_arm=3.8, gap=2.1, h_rad=0.92, v_rad=0.56)
        else:  # starcross
            return sd_star4(x, y, hx, hy, radius=7.8, concavity=0.93)

    # --- 1. NORMAL SELECT ---
    if role_key == "normal":
        def shape(x, y):
            if family == "crossplus":
                return sd_plus_cross(x, y, 0, 0, arm=9.6, half_t=1.18, corner_r=0.35)
            elif family == "hyphencross":
                return sd_hyphen_cross(x, y, 0, 0, h_arm=11.0, v_arm=5.2, gap=2.7, h_rad=1.05, v_rad=0.65)
            else:  # starcross ✦
                return sd_star4(x, y, 0, 0, radius=11.4, concavity=0.93)

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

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
            else:  # starcross: open precision star reticle + central micro-star ✦
                outer = sd_sub(sd_star4(x, y, 0, 0, radius=12.6, concavity=0.965), sd_circle(x, y, 0, 0, 3.0))
                center = sd_star4(x, y, 0, 0, radius=2.1, concavity=0.88)
                return sd_union(outer, center)

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, rim_width=0.65), hotspot_px(size, 0, 0)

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
            else:  # starcross: sleek mini ✦ jewel centered on the I-beam!
                mid = sd_star4(x, y, 0, 0, radius=4.2, concavity=0.88)
            return sd_union(stem, top, bot, mid)

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

    # --- 4. UNAVAILABLE ---
    if role_key == "unavailable":
        def shape(x, y):
            ring = sd_ring(x, y, 0, 0, 9.6, 1.02)
            if family == "crossplus":
                inner = sd_plus_cross(x, y, 0, 0, arm=6.0, half_t=0.95, corner_r=0.25, angle_rad=math.pi / 4.0)
            elif family == "hyphencross":
                inner = sd_union(sd_capsule(x, y, -6.3, -6.3, 6.3, 6.3, 0.98), sd_capsule(x, y, -6.2, 0, 6.2, 0, 0.58))
            else:  # starcross: circle + rotated ✦ slash
                inner = sd_union(
                    sd_capsule(x, y, -6.4, -6.4, 6.4, 6.4, 0.96),
                    sd_star4(x, y, 0, 0, radius=5.6, concavity=0.90, angle_rad=math.pi / 4.0),
                )
            return sd_union(ring, inner)

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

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
            else:  # starcross: ✦ hub at midpoint
                mid = sd_star4(x, y, 0, 0, radius=5.4, concavity=0.88)
            return sd_union(shaft, up, dn, mid)

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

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
            else:  # starcross
                mid = sd_star4(x, y, 0, 0, radius=5.4, concavity=0.88)
            return sd_union(shaft, lt, rt, mid)

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

    # --- 7. DIAGONAL 1 (\) & 8. DIAGONAL 2 (/) ---
    if role_key in ("diagonal1", "diagonal2"):
        s = 1.0 if role_key == "diagonal1" else -1.0

        def shape(x, y):
            shaft = sd_capsule(x, y, -8.4 * s, -8.4, 8.4 * s, 8.4, 0.88)
            a1 = sd_chevron(x, y, -9.6 * s, -9.6, -1.0 * s, -1.0, 3.6, 0.85)
            a2 = sd_chevron(x, y, 9.6 * s, 9.6, 1.0 * s, 1.0, 3.6, 0.85)
            if family == "starcross":
                mid = sd_star4(x, y, 0, 0, radius=5.2, concavity=0.88, angle_rad=math.pi / 4.0)
            else:
                mid = sd_capsule(x, y, -3.5 * s, 3.5, 3.5 * s, -3.5, 0.74)
            return sd_union(shaft, a1, a2, mid)

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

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

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

    # --- 10. ALTERNATE (UPARROW) ---
    if role_key == "alternate":
        def shape(x, y):
            shaft = sd_capsule(x, y, 0, -9.8, 0, 10.6, 0.88)
            head = sd_chevron(x, y, 0, -11.2, 0, -1, 4.6, 0.90)
            if family == "crossplus":
                guard = sd_capsule(x, y, -5.4, 3.0, 5.4, 3.0, 0.88)
            elif family == "hyphencross":
                guard = sd_capsule(x, y, -7.0, 3.2, 7.0, 3.2, 0.90)
            else:  # starcross
                guard = sd_star4(x, y, 0, 3.4, radius=5.6, concavity=0.88)
            return sd_union(shaft, head, guard)

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, -11.2)

    # --- 11. HANDWRITING ---
    if role_key == "handwriting":
        def shape(x, y):
            barrel = sd_capsule(x, y, -6.4, 6.4, 8.0, -8.0, 1.55)
            nib = sd_capsule(x, y, -10.5, 10.5, -6.0, 6.0, 0.72)
            collar = sd_capsule(x, y, 2.8, -6.8, 6.8, -2.8, 0.65)
            pen = sd_sub(sd_union(barrel, nib), collar)
            if family == "crossplus":
                acc = sd_plus_cross(x, y, -7.2, -5.2, arm=2.6, half_t=0.58, corner_r=0.15)
            elif family == "hyphencross":
                acc = sd_capsule(x, y, -9.6, -5.2, -4.6, -5.2, 0.58)
            else:  # starcross: twinkling mini ✦ accent beside pen!
                acc = sd_star4(x, y, -7.0, -5.2, radius=3.6, concavity=0.88)
            return sd_union(pen, acc)

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, -10.5, 10.5)

    # --- 12. PIN & 13. PERSON ---
    if role_key in ("pin", "person"):
        hx, hy = -3.8, -4.2

        def shape(x, y):
            emblem = primary_badge(x, y, hx, hy)
            badge = sd_pin_badge(x, y) if role_key == "pin" else sd_person_badge(x, y)
            return sd_union(emblem, badge)

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, hx, hy)

    # --- 14. WORKING IN BACKGROUND (60fps .ani) ---
    if role_key == "working":
        head_deg = (t * 360.0) % 360.0
        if family == "starcross":
            # Steady central ✦ + orbiting constellation of 2 twinkling micro-stars + silky comet!
            def shape(x, y):
                main = sd_star4(x, y, 0, 0, radius=7.8, concavity=0.92)
                # Lead mini-star riding the comet head + trailing smaller sparkle 42 deg behind
                a1 = math.radians(head_deg)
                a2 = math.radians(head_deg - 46.0)
                r_orb = 11.2
                tw1 = 2.5 + 0.55 * math.sin(4.0 * math.pi * t)
                tw2 = 1.85 + 0.45 * math.cos(4.0 * math.pi * t)
                s1 = sd_star4(x, y, r_orb * math.sin(a1), -r_orb * math.cos(a1), radius=tw1, concavity=0.86)
                s2 = sd_star4(x, y, r_orb * math.sin(a2), -r_orb * math.cos(a2), radius=tw2, concavity=0.86)
                return sd_union(main, s1, s2)

            cm = comet_arc(lx, ly, size, radius=11.2, half_t=0.72, head_deg=head_deg, tail_deg=210.0, track_alpha=0.10)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, comet=cm), hotspot_px(size, 0, 0)
        else:
            def shape(x, y):
                if family == "crossplus":
                    return sd_plus_cross(x, y, 0, 0, arm=6.4, half_t=1.0, corner_r=0.3)
                return sd_hyphen_cross(x, y, 0, 0, h_arm=7.6, v_arm=3.6, gap=2.1, h_rad=0.92, v_rad=0.55)

            cm = comet_arc(lx, ly, size, radius=11.3, half_t=0.92, head_deg=head_deg, tail_deg=225.0, track_alpha=0.12)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, comet=cm), hotspot_px(size, 0, 0)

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

            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

        elif family == "hyphencross":
            angle = u * math.pi
            breath = math.sin(math.pi * u)

            def shape(x, y):
                return sd_hyphen_cross(x, y, 0, 0, h_arm=9.4 - 0.8 * breath, v_arm=4.2 + 0.6 * breath, gap=2.5, h_rad=0.98, v_rad=0.58, angle_rad=angle)

            t1 = (90.0 + math.degrees(angle)) % 360.0
            t2 = (270.0 + math.degrees(angle)) % 360.0
            c1_c, c1_r = comet_arc(lx, ly, size, radius=11.6, half_t=0.68, head_deg=t1, tail_deg=110.0, track_alpha=0.08)
            c2_c, c2_r = comet_arc(lx, ly, size, radius=11.6, half_t=0.68, head_deg=t2, tail_deg=110.0, track_alpha=0.08)
            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal, comet=(np.maximum(c1_c, c2_c), np.maximum(c1_r, c2_r))), hotspot_px(size, 0, 0)

        else:  # starcross: Twinkling spinning ✦ star + 4 counter-breathing corner micro-stars!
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

            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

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

            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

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

            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

        else:  # starcross: Steady ✦ with 4 breathing diamond-constellation sparkle ticks locking inward!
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

            return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, 0, 0)

    # --- 17. HELP SELECT (60fps .ani) ---
    if role_key == "help":
        hx, hy = -3.8, -4.2
        bob = -1.15 * math.sin(2.0 * math.pi * t)

        def shape(x, y):
            return sd_union(primary_badge(x, y, hx, hy), sd_question_mark(x, y, 7.2, 6.2 + bob, r=0.72))

        return shade_solid_sdf(size, shape(lx, ly), shape(sx, sy), pal), hotspot_px(size, hx, hy)

    raise ValueError(f"Unknown role_key: {role_key}")


# ---------------------------------------------------------------------------
# Pack Specs, Installers, and 1920x1080 Dual-Colorway Showcase GIF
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

FAMILIES = [
    ("crossplus",   "CrossPlus",   "Cross+ Solid",       "Architectural Square Cross (+) in Super-HD Solid White & Solid Black"),
    ("hyphencross", "HyphenCross", "HyphenCross Solid",  "Wide Horizon Cross (-) in Super-HD Solid White & Solid Black"),
    ("starcross",   "StarCross",   "StarCross Special",  "Sculpted 4-Pointed Star (*) in Super-HD Solid White & Solid Black"),
]


def write_install_inf(out_dir: Path, scheme_name: str, folder_name: str) -> None:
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

    inf = f"""; {scheme_name} - Cross-Special Super-HD 32-bit RGBA Windows Cursor Scheme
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
CUR_DIR       = "Cursors\\{folder_name}"
SCHEME_NAME   = "{scheme_name}"
{str_lines}
"""
    (out_dir / "Install.inf").write_text(inf, encoding="utf-8", newline="\r\n")


def write_apply_ps1(out_dir: Path, scheme_name: str, folder_name: str) -> None:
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
$InstallDir = Join-Path $env:LOCALAPPDATA "Cursors\\{folder_name}"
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


def render_family_showcase_1080p(
    family_key: str,
    title: str,
    subtitle: str,
    white_96: list[tuple[str, str, str, list[Image.Image], int]],
    black_96: list[tuple[str, str, str, list[Image.Image], int]],
    out_gif: Path,
    out_png: Path,
) -> None:
    """
    1920x1080 animated showcase GIF displaying ALL 17 cursors (labels below):
      - Left half (Dark UI #111319)  -> Solid White edition
      - Right half (Light UI #F2F4F8) -> Solid Black edition
      - Slot #18 -> Live 50%-Gray Dual-Contrast Macro Zoom of both White & Black!
    """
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

    # Render crisp native emblem for the family right into the header!
    emblem_im, _ = render_cursor_for_family(family_key, "normal", 48, SOLID_WHITE)
    base.alpha_composite(emblem_im, (54, 32))

    draw.text((112, 27), title, fill=text_main, font=f_title)
    draw.text((112, 68), f"{subtitle}  |  17 Cursors  |  32-256px 32-bit RGBA", fill=text_muted, font=f_sub)

    pills = [
        ("Solid White & Black", (30, 35, 48), text_main),
        ("SDF Super-HD", (36, 42, 58), accent),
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

    cols, rows = 6, 3
    start_x, start_y = 55, 118
    gap_x, gap_y = 20, 20
    card_w, card_h = 285, 294
    stage_pad = 14
    stage_w = card_w - 2 * stage_pad  # 257
    stage_h = 196
    half_w = stage_w // 2             # 128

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
            # Neutral 50% mid-gray proving BOTH Solid White & Solid Black pop cleanly!
            draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], fill=mid_bg)
            draw.rectangle([sx0, sy0, sx0 + stage_w - 1, sy0 + stage_h - 1], outline=border_ani, width=1)
        else:
            # Left: Dark UI showing Solid White | Right: Light UI showing Solid Black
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

    # Slot #18: Side-by-side White + Black Solid Busy Macro on 50% Mid-Gray!
    m_sx0, m_sy0 = draw_chrome(17, "White & Black on 50% Gray", "No-Invert Dual Solid Rim", is_macro=True)
    m_sz = 116
    w_macro = [render_cursor_for_family(family_key, "busy", 128, SOLID_WHITE, f, total_steps)[0].resize((m_sz, m_sz), Image.Resampling.LANCZOS) for f in range(total_steps)]
    b_macro = [render_cursor_for_family(family_key, "busy", 128, SOLID_BLACK, f, total_steps)[0].resize((m_sz, m_sz), Image.Resampling.LANCZOS) for f in range(total_steps)]
    m_lx = m_sx0 + 10
    m_rx = m_sx0 + stage_w - m_sz - 10
    m_cy = m_sy0 + (stage_h - m_sz) // 2

    ftxt = "github.com/dotarma/cross-special   |   Left: Solid White edition (on Dark UI)   |   Right: Solid Black edition (on Light UI)"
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


def build_pack(root_dir: Path, family_key: str, folder_prefix: str, pal: SolidPalette) -> list[tuple[str, str, str, list[Image.Image], int]]:
    folder_name = f"{folder_prefix}-{pal.key}"
    scheme_name = f"{folder_prefix} {pal.key}"
    out_dir = root_dir / folder_name
    out_dir.mkdir(parents=True, exist_ok=True)
    imgs_96_list: list[tuple[str, str, str, list[Image.Image], int]] = []

    for fn, _role, label, kind, role_key, n_frames, jif_rate in CURSOR_SPECS:
        target = out_dir / fn
        if kind == "cur":
            entries = [render_cursor_for_family(family_key, role_key, s, pal) for s in CUR_SIZES]
            target.write_bytes(encode_cur(entries))
            imgs_96_list.append((fn, label, kind, [entries[2][0]], jif_rate))  # CUR_SIZES[2] = 96px
        else:
            ani_frames: list[bytes] = []
            imgs96: list[Image.Image] = []
            for f in range(n_frames):
                entries = [render_cursor_for_family(family_key, role_key, s, pal, f, n_frames) for s in ANI_SIZES]
                ani_frames.append(encode_cur(entries))
                imgs96.append(entries[1][0])  # ANI_SIZES[1] = 96px
            target.write_bytes(encode_ani(ani_frames, jif_rate=jif_rate, name=f"{scheme_name} - {label}", author=scheme_name))
            imgs_96_list.append((fn, label, kind, imgs96, jif_rate))

    write_install_inf(out_dir, scheme_name, folder_name)
    write_apply_ps1(out_dir, scheme_name, folder_name)
    print(f"Built {folder_name} -> {out_dir}")
    return imgs_96_list


def main() -> None:
    parser = argparse.ArgumentParser(description="Generate Cross-Special 6-pack Super-HD Solid Windows cursors.")
    parser.add_argument("--out", type=Path, default=Path(__file__).resolve().parent)
    args = parser.parse_args()

    prev_dir = args.out / "previews"
    prev_dir.mkdir(parents=True, exist_ok=True)

    for fam_key, prefix, title, subtitle in FAMILIES:
        w96 = build_pack(args.out, fam_key, prefix, SOLID_WHITE)
        b96 = build_pack(args.out, fam_key, prefix, SOLID_BLACK)
        render_family_showcase_1080p(
            fam_key,
            title,
            subtitle,
            w96,
            b96,
            prev_dir / f"{fam_key}_1920x1080.gif",
            prev_dir / f"{fam_key}_1920x1080.png",
        )
        print(f"Rendered 1920x1080 showcase -> {prev_dir / f'{fam_key}_1920x1080.gif'}")


if __name__ == "__main__":
    main()
