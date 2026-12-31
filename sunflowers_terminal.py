#!/usr/bin/env python3
"""3D glyph-grid sunflower bouquet animation for the terminal.

Mirrors the @ascthitics Reel: 10 sunflower heads with 1,440 golden-angle seeds,
kraft paper wrap, terracotta bow, eucalyptus sprigs, white button flowers,
2 animated bees, 0-3s growth choreography, and 6.0-11.9s sun-tracking arc.
Pure Python standard library; supports semantic word-glyph (`ascii`) and
`half-block` ANSI true-colour modes.
"""

from __future__ import annotations

import argparse
import math
import random
import shutil
import sys
import time


TAU = math.tau
GOLDEN_ANGLE = math.pi * (3.0 - math.sqrt(5.0))
DURATION = 15.0
DONE = 3.0
RISE, WEST, HOME, REST = 6.0, 8.8, 9.7, 11.9
FRONT, BEHIND, SEEDS_PER_FLOWER = 17, 13, 144

WORDS = ("sunflower", "leaf", "stem", "paper", "bow", "seed", "eucalyptus", "button")
PETAL, LEAF, STEM, PAPER, BOW, SEED, GUM, BUTTON = range(8)

# 10 flower heads: (x, y, z, size) from sunflowers.py in the reference clip
SPOTS: tuple[tuple[float, float, float, float], ...] = (
    (0.10, 1.98, 1.30, 0.80), (-0.74, 2.06, 1.10, 0.74),
    (0.92, 2.08, 1.04, 0.74), (-0.36, 2.46, 0.85, 0.76),
    (0.50, 2.46, 0.80, 0.76), (-1.24, 2.44, 0.50, 0.70),
    (1.34, 2.50, 0.42, 0.70), (-0.80, 2.92, 0.10, 0.70),
    (0.06, 3.04, 0.12, 0.74), (0.90, 2.98, 0.00, 0.70),
)

EUCALYPTUS = (
    (-1.30, 2.35, 0.20, -1.82, 3.55, -0.25),
    (-0.75, 2.75, 0.05, -0.92, 4.02, -0.35),
    (-0.15, 2.95, 0.00, 0.14, 4.22, -0.30),
    (0.55, 2.85, -0.05, 0.96, 4.08, -0.32),
    (1.15, 2.55, 0.10, 1.62, 3.52, -0.20),
)

BUTTONS = (
    (-0.44, 2.72, 0.92), (0.46, 2.78, 0.85), (-1.05, 2.30, 0.95),
    (1.08, 2.34, 0.88), (-0.08, 2.40, 1.24), (0.58, 2.10, 1.26),
    (-0.64, 1.88, 1.28), (0.24, 1.72, 1.32), (-0.30, 3.06, 0.48),
    (0.52, 3.05, 0.44),
)

RGB = tuple[int, int, int]
BLACK: RGB = (0, 0, 0)


def clamp(v: float, lo: float = 0.0, hi: float = 1.0) -> float:
    return lo if v < lo else (hi if v > hi else v)


def mix(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def ease_out(x: float) -> float:
    u = 1.0 - clamp(x)
    return 1.0 - u * u * u


def smoothstep(x: float) -> float:
    u = clamp(x)
    return u * u * (3.0 - 2.0 * u)


def ramp(t: float, a: float, b: float) -> float:
    return smoothstep((t - a) / max(1e-6, b - a))


def spin(t: float) -> float:
    return 0.16 * math.sin(TAU * (t - 1.2) / 11.5)


def sun_progress(t: float) -> float:
    return ramp(t, RISE, WEST) - ramp(t, HOME, REST)


def sun_height_deg(t: float) -> float:
    return 35.0 * ramp(t, 0.0, 1.6) + 110.0 * sun_progress(t)


def sunlight_dir(t: float) -> tuple[float, float, float]:
    lx, ly, lz = mix(-0.66, 0.66, sun_progress(t)), 0.62, 0.60
    inv = 1.0 / math.sqrt(lx * lx + ly * ly + lz * lz)
    return lx * inv, ly * inv, lz * inv


class GlyphBuffer:
    """Z-buffered colour + material grid for both glyph and half-block modes."""

    def __init__(self, width: int, height: int) -> None:
        self.width = width
        self.height = height
        total = width * height
        self.z = [-1e9] * total
        self.colors: list[RGB] = [BLACK] * total
        self.mats = [0] * total  # 0=empty, 1..8=WORDS[m-1], 9=sun/air, 10=bee/pollen

    def plot(self, x: float, y: float, z: float, color: RGB, mat: int, rx: int = 0, ry: int = 0) -> None:
        ix, iy = round(x), round(y)
        w, h = self.width, self.height
        zbuf, cbuf, mbuf = self.z, self.colors, self.mats
        for oy in range(-ry, ry + 1):
            yy = iy + oy
            if 0 <= yy < h:
                row_off = yy * w
                for ox in range(-rx, rx + 1):
                    xx = ix + ox
                    if 0 <= xx < w:
                        idx = row_off + xx
                        if z > zbuf[idx]:
                            zbuf[idx] = z
                            cbuf[idx] = color
                            mbuf[idx] = mat


def _build_scene_random(seed: int) -> tuple[list[float], list[tuple[float, float]], list[list[tuple[float, float]]]]:
    rng = random.Random(seed)
    roll = [rng.uniform(0.0, TAU) for _ in SPOTS]
    own = [(rng.uniform(-1.0, 1.0), rng.uniform(-1.0, 1.0)) for _ in SPOTS]
    wild = [
        [(rng.gauss(0.0, 1.0), rng.gauss(0.0, 1.0)) for _ in range(FRONT + BEHIND)]
        for _ in SPOTS
    ]
    return roll, own, wild


SCENE_CACHE: dict[int, tuple[list[float], list[tuple[float, float]], list[list[tuple[float, float]]]]] = {}


def render_frame(
    width: int,
    rows: int,
    t: float,
    seed: int = 21,
    vertical_scale: int = 1,
) -> tuple[GlyphBuffer, dict[str, int | float | str]]:
    art_rows = max(14, rows - 3)
    buf_h = art_rows * vertical_scale
    buf = GlyphBuffer(width, buf_h)

    cached = SCENE_CACHE.get(seed)
    if cached is None:
        cached = _build_scene_random(seed)
        SCENE_CACHE[seed] = cached
    roll, own, wild = cached

    yaw = spin(t)
    cos_y, sin_y = math.cos(yaw), math.sin(yaw)
    cos_p, sin_p = math.cos(-0.14), math.sin(-0.14)
    lx, ly, lz = sunlight_dir(t)

    # Scale projection cleanly to any terminal size (2:1 char aspect when vertical_scale==1)
    sx = width * 1.34
    sy = buf_h * (1.16 if vertical_scale == 1 else 1.24)
    cx_mid = width * 0.5
    cy_mid = buf_h * 0.57

    def project(wx: float, wy: float, wz: float) -> tuple[float, float, float]:
        dx, dy, dz = wx, wy - 1.4, wz - 0.5
        rx = dx * cos_y + dz * sin_y
        rz1 = -dx * sin_y + dz * cos_y
        ry = dy * cos_p - rz1 * sin_p
        rz = dy * sin_p + rz1 * cos_p
        persp = 1.0 / (6.6 - rz)
        return cx_mid + rx * persp * sx, cy_mid - ry * persp * sy, rz

    def shade(br: float, bg: float, bb: float, nx: float, ny: float, nz: float, amb: float = 0.34, spec: float = 0.0) -> RGB:
        rnx = nx * cos_y + nz * sin_y
        rnz = -nx * sin_y + nz * cos_y
        ndl = clamp(rnx * lx + ny * ly + rnz * lz)
        light = amb + (1.0 - amb) * (ndl ** 0.85)
        sp = (ndl ** 4) * spec if spec > 0.0 else 0.0
        return (
            min(255, round(br * light + sp * 255.0)),
            min(255, round(bg * light + sp * 238.0)),
            min(255, round(bb * light + sp * 170.0)),
        )

    # 1) Stems (0.05s -> 1.15s)
    stem_grow = ramp(t, 0.05, 1.15)
    if stem_grow > 0.0:
        for i, (hx, hy, hz, _) in enumerate(SPOTS):
            sg = clamp(stem_grow * 1.25 - i * 0.025)
            if sg <= 0.0:
                continue
            bx, by, bz = hx * 0.08, -0.58, 0.42
            mx, my, mz = hx * 0.38, 0.85, 0.45 + hz * 0.35
            col_s = shade(56, 108, 52, hx * 0.3, 0.2, 0.8, 0.38)
            for s in range(18):
                u = (s / 17.0) * sg
                iu = 1.0 - u
                x = iu * iu * bx + 2 * iu * u * mx + u * u * hx
                y = iu * iu * by + 2 * iu * u * my + u * u * (hy - 0.12)
                z = iu * iu * bz + 2 * iu * u * mz + u * u * (hz - 0.12)
                px, py, pz = project(x, y, z)
                buf.plot(px, py, pz, col_s, STEM + 1)

    # 2) Kraft paper wrap (0.95s -> 2.25s)
    paper_grow = ramp(t, 0.95, 2.25)
    if paper_grow > 0.0:
        for r in range(26):
            v = (r / 25.0) * paper_grow
            y = mix(-0.18, 1.88, v)
            base_rad = 0.32 + (v ** 1.22) * 1.56
            rim_boost = 1.16 if v > 0.86 else 1.0
            for s in range(42):
                theta = (s / 42.0) * TAU
                fold = 1.0 + 0.065 * math.sin(theta * 5.0 + v * 1.2)
                rim_mod = 1.0 - 0.16 * max(0.0, math.sin(theta)) if v > 0.72 else 1.0
                rad = base_rad * fold
                x = math.cos(theta) * rad
                z = 0.48 + math.sin(theta) * rad * 0.72
                yy = y * rim_mod + (1.0 - rim_mod) * 1.45
                col_p = shade(208 * rim_boost, 152 * rim_boost, 114 * rim_boost, math.cos(theta), -0.22, math.sin(theta), 0.30, 0.05)
                px, py, pz = project(x, yy, z)
                buf.plot(px, py, pz, col_p, PAPER + 1, 1, 0)

        lower_g = ramp(t, 1.15, 2.15)
        for r in range(9):
            v = (r / 8.0) * lower_g
            y = mix(-0.18, -0.72, v)
            rad = mix(0.30, 0.46, v)
            for s in range(16):
                theta = (s / 16.0) * TAU
                col_p = shade(176, 124, 92, math.cos(theta), -0.1, math.sin(theta), 0.28)
                px, py, pz = project(math.cos(theta) * rad, y, 0.48 + math.sin(theta) * rad * 0.7)
                buf.plot(px, py, pz, col_p, PAPER + 1)

    # 3) Rim leaves & eucalyptus sprigs
    leaf_g = ramp(t, 1.35, 2.35)
    if leaf_g > 0.0:
        for i in range(14):
            ang = -math.pi * 0.92 + (i / 13.0) * math.pi * 1.84
            rad = 1.35 + (i % 3) * 0.16
            ly0 = 1.52 + math.sin(i * 1.7) * 0.24
            bx, bz = math.cos(ang) * rad, 0.48 + math.sin(ang) * rad * 0.72
            col_l = shade(66, 134, 58, math.cos(ang) * 0.4, 0.55, 0.7, 0.34)
            for s in range(7):
                u = (s / 6.0) * leaf_g
                px, py, pz = project(bx + math.cos(ang) * 0.52 * u, ly0 + 0.18 * u, bz + math.sin(ang) * 0.26 * u)
                buf.plot(px, py, pz, col_l, LEAF + 1, 1 if width >= 95 else 0, 0)

    euc_g = ramp(t, 1.55, 2.55)
    if euc_g > 0.0:
        col_es = shade(94, 122, 112, 0.1, 0.5, 0.8, 0.38)
        col_el = shade(122, 152, 140, 0.3, 0.45, 0.8, 0.42)
        for ei, (bx, by, bz, tx, ty, tz) in enumerate(EUCALYPTUS):
            for s in range(12):
                u = (s / 11.0) * euc_g
                x = mix(bx, tx, u) + math.sin(u * 4.0 + ei) * 0.04
                y = mix(by, ty, u)
                z = mix(bz, tz, u)
                px, py, pz = project(x, y, z)
                buf.plot(px, py, pz, col_es, GUM + 1)
                if s >= 3 and s % 3 == 0:
                    for side in (-1, 1):
                        lpx, lpy, lpz = project(x + side * 0.12, y + 0.04, z + side * 0.03)
                        buf.plot(lpx, lpy, lpz, col_el, GUM + 1, 1 if width >= 95 else 0, 0)

    # 4) 10 Sunflowers (petals + 144 seeds each)
    sp = sun_progress(t)
    sun_track_x = mix(-0.75, 0.75, sp)
    bloomed_count = 0
    total_seeds = 0

    for i, (hx, hy, hz, sz) in enumerate(SPOTS):
        seed_prog = ramp(t, 0.98 + i * 0.045, 1.92 + i * 0.045)
        vis_seeds = round(seed_prog * SEEDS_PER_FLOWER)
        total_seeds += vis_seeds

        petal_prog = ramp(t, 1.48 + i * 0.075, 2.10 + i * 0.065)
        if petal_prog > 0.72:
            bloomed_count += 1
        if vis_seeds <= 0 and petal_prog <= 0.0:
            continue

        ox, oy = own[i]
        aim_x = clamp(sun_track_x * 0.62 + hx * 0.16 + ox * 0.18, -0.78, 0.78)
        aim_y = clamp(0.28 + (hy - 2.3) * 0.12 + oy * 0.14 + math.sin(t * 0.7 + i) * 0.04, -0.35, 0.65)
        aim_z = math.sqrt(max(0.2, 1.0 - aim_x * aim_x - aim_y * aim_y))
        nrm_x, nrm_y, nrm_z = aim_x, aim_y, aim_z
        u_len = math.hypot(aim_z, -aim_x) or 1.0
        rx_v, ry_v, rz_v = aim_z / u_len, 0.0, -aim_x / u_len
        vx_v = nrm_y * rz_v - nrm_z * ry_v
        vy_v = nrm_z * rx_v - nrm_x * rz_v
        vz_v = nrm_x * ry_v - nrm_y * rx_v
        disk_r = sz * 0.36

        if petal_prog > 0.01:
            eased_p = ease_out(petal_prog)
            layers = ((BEHIND, 0, 0.86, -0.10, (224.0, 132.0, 16.0)), (FRONT, BEHIND, 0.78, 0.06, (252.0, 198.0, 38.0)))
            for count, off, lscale, cup, brgb in layers:
                for p in range(count):
                    w0, w1 = wild[i][off + p]
                    ang = roll[i] + (p / count) * TAU + (0.14 if off else 0.0) + w0 * 0.045
                    ca, sa = math.cos(ang), math.sin(ang)
                    plen = sz * lscale * (0.90 + w1 * 0.08) * eased_p
                    for s in range(7):
                        u = s / 6.0
                        dist = disk_r * 0.72 + u * plen
                        arch = cup * u * u * sz - (1.0 - petal_prog) * 0.18 * u
                        br = mix(brgb[0] * 0.82, 255.0, u * 0.78)
                        bg = mix(brgb[1] * 0.62, 224.0, u * 0.84)
                        bb = mix(brgb[2] * 0.50, 96.0, u * 0.75)
                        col_pt = shade(br, bg, bb, nrm_x + ca * 0.25 * u, nrm_y + sa * 0.25 * u, nrm_z, 0.30, 0.12 * u)
                        lx_l, ly_l = ca * dist, sa * dist
                        wx = hx + rx_v * lx_l + vx_v * ly_l + nrm_x * arch
                        wy = hy + ry_v * lx_l + vy_v * ly_l + nrm_y * arch
                        wz = hz + rz_v * lx_l + vz_v * ly_l + nrm_z * arch
                        px, py, pz = project(wx, wy, wz)
                        buf.plot(px, py, pz, col_pt, PETAL + 1, 1 if width >= 90 else 0, 0)

        if vis_seeds > 0:
            # Render proportional sample for terminal speed while keeping exact HUD seed count
            step = 1 if width >= 110 else 2
            for k in range(0, vis_seeds, step):
                frac = (k + 0.5) / SEEDS_PER_FLOWER
                rr = math.sqrt(frac) * disk_r
                ang = k * GOLDEN_ANGLE + roll[i]
                lx_l, ly_l = math.cos(ang) * rr, math.sin(ang) * rr
                dome = (1.0 - frac) * 0.11 * sz
                wx = hx + rx_v * lx_l + vx_v * ly_l + nrm_x * dome
                wy = hy + ry_v * lx_l + vy_v * ly_l + nrm_y * dome
                wz = hz + rz_v * lx_l + vz_v * ly_l + nrm_z * dome
                is_rim = frac > 0.72 and (k % 3 == 0)
                sr = 168.0 if is_rim else mix(82.0, 126.0, frac)
                sg = 104.0 if is_rim else mix(42.0, 68.0, frac)
                sb = 36.0 if is_rim else mix(18.0, 28.0, frac)
                col_sd = shade(sr, sg, sb, nrm_x + math.cos(ang) * 0.25, nrm_y + math.sin(ang) * 0.25, nrm_z, 0.36)
                px, py, pz = project(wx, wy, wz)
                buf.plot(px, py, pz + 0.02, col_sd, SEED + 1)

    # 5) White button flowers (1.85s -> 2.65s)
    btn_g = ramp(t, 1.85, 2.65)
    if btn_g > 0.0:
        col_btn = shade(235, 236, 228, 0.0, 0.3, 0.9, 0.48, 0.08)
        for i, (bx, by, bz) in enumerate(BUTTONS):
            if clamp(btn_g * 1.4 - i * 0.03) <= 0.1:
                continue
            px, py, pz = project(bx, by, bz)
            buf.plot(px, py, pz + 0.04, col_btn, BUTTON + 1, 1 if width >= 90 else 0, 0)

    # 6) Terracotta ribbon bow (2.20s -> 2.95s)
    bow_g = ramp(t, 2.20, 2.95)
    if bow_g > 0.0:
        col_bw = shade(200, 116, 78, 0.2, 0.15, 0.85, 0.32, 0.06)
        for side in (-1, 1):
            for u in range(14):
                a = (u / 13.0) * TAU
                loop_r = (0.28 + 0.12 * math.sin(a)) * bow_g
                px, py, pz = project(side * (0.20 + math.cos(a) * loop_r * 0.95), -0.14 + math.sin(a) * loop_r * 0.62, 0.72)
                buf.plot(px, py, pz + 0.05, col_bw, BOW + 1)
            for s in range(14):
                v = s / 13.0
                px, py, pz = project(side * (0.12 + v * 0.24), -0.22 - v * 0.95 * bow_g, 0.72 - v * 0.06)
                buf.plot(px, py, pz + 0.04, col_bw, BOW + 1)

    # 7) Sun disk & atmospheric warm glow (background)
    a_sun = math.pi * (0.2 + 0.6 * sp)
    low_sun = 0.10 * (1.0 - ease_out(ramp(t, 0.0, 1.6)))
    sun_x = width * (0.5 - 0.44 * math.cos(a_sun))
    sun_y = buf_h * (0.23 - 0.15 * math.sin(a_sun) + low_sun)
    sun_fade = ramp(t, 0.0, 0.45)
    aspect_y = 2.0 if vertical_scale == 1 else 1.0
    disk_rad = max(2.2, width * 0.026)
    glow_rad_sq = (width * 0.36) ** 2

    if sun_fade > 0.01:
        for y in range(buf_h):
            dy = (y - sun_y) * aspect_y
            dy2 = dy * dy
            row_off = y * width
            for x in range(width):
                idx = row_off + x
                if buf.mats[idx] != 0:
                    continue
                dx = x - sun_x
                d2 = dx * dx + dy2
                if d2 < disk_rad * disk_rad * sun_fade:
                    dist = math.sqrt(d2) / max(0.1, disk_rad)
                    buf.colors[idx] = (
                        round(mix(255, 245, dist)),
                        round(mix(244, 178, dist)),
                        round(mix(188, 52, dist)),
                    )
                    buf.mats[idx] = 9
                elif d2 < glow_rad_sq:
                    glow = math.exp(-d2 / (glow_rad_sq * 0.28)) * 0.40 * sun_fade
                    if glow > 0.025:
                        buf.colors[idx] = (round(glow * 145), round(glow * 82), round(glow * 24))
                        buf.mats[idx] = 9

    # 8) Two pixel bees (arrive after t=3.8s)
    bee_in = ramp(t, 3.8, 5.2)
    if bee_in > 0.0:
        bees = (
            (width * (0.5 + 0.34 * math.sin(t * 0.72 + 0.6) * bee_in), buf_h * (0.42 + 0.18 * math.sin(t * 1.44 + 0.3))),
            (width * (0.5 + 0.36 * math.cos(t * 0.58 + 2.1) * bee_in), buf_h * (0.50 + 0.20 * math.sin(t * 1.16 + 1.9))),
        )
        for bx, by in bees:
            buf.plot(bx - 1, by, 9.0, (252, 206, 56), 10)
            buf.plot(bx, by, 9.0, (28, 22, 16), 10)
            buf.plot(bx + 1, by, 9.0, (252, 206, 56), 10)
            buf.plot(bx, by - 1, 9.1, (230, 236, 245), 10)

    phase = "in bloom"
    if t < 1.0:
        phase = "sunrise"
    elif t < DONE:
        phase = "growing"
    elif RISE <= t <= REST:
        phase = "following the sun"

    letters = sum(1 for m in buf.mats if m != 0)
    return buf, {
        "phase": phase,
        "bloomed": bloomed_count,
        "seeds": total_seeds,
        "sun_deg": round(sun_height_deg(t)),
        "letters": letters,
    }


def rgb_escape(fg: RGB | None = None, bg: RGB | None = None) -> str:
    parts: list[str] = []
    if fg is not None:
        parts.append(f"38;2;{fg[0]};{fg[1]};{fg[2]}")
    if bg is not None:
        parts.append(f"48;2;{bg[0]};{bg[1]};{bg[2]}")
    return f"\x1b[{';'.join(parts)}m" if parts else ""


def render_half_block(buf: GlyphBuffer, colour: bool) -> list[str]:
    lines: list[str] = []
    ramp_chars = " .:-=+*#%@"
    w = buf.width
    for row in range(0, buf.height, 2):
        out: list[str] = []
        prev: tuple[RGB, RGB] | None = None
        r0 = row * w
        r1 = min(row + 1, buf.height - 1) * w
        for x in range(w):
            top = buf.colors[r0 + x]
            bot = buf.colors[r1 + x]
            if colour:
                pair = (top, bot)
                if pair != prev:
                    out.append(rgb_escape(top, bot))
                    prev = pair
                out.append("▀")
            else:
                b = (sum(top) + sum(bot)) / (6 * 255)
                out.append(ramp_chars[round(clamp(b) * (len(ramp_chars) - 1))])
        if colour:
            out.append("\x1b[0m")
        lines.append("".join(out))
    return lines


def render_ascii(buf: GlyphBuffer, colour: bool) -> list[str]:
    """Render each occupied cell with its semantic material word + shaded ANSI colour."""
    lines: list[str] = []
    w = buf.width
    for row in range(buf.height):
        out: list[str] = []
        prev: tuple[RGB, RGB] | None = None
        r_off = row * w
        for x in range(w):
            idx = r_off + x
            mat = buf.mats[idx]
            if mat == 0:
                if colour:
                    pair = (BLACK, BLACK)
                    if pair != prev:
                        out.append("\x1b[0m")
                        prev = pair
                out.append(" ")
                continue
            bg = buf.colors[idx]
            if 1 <= mat <= len(WORDS):
                word = WORDS[mat - 1]
                ch = word[(x + row * 3) % len(word)]
            elif mat == 9:
                ch = "slr"[(x + row) % 3]
            else:
                ch = "█"
            if colour:
                lum = (0.299 * bg[0] + 0.587 * bg[1] + 0.114 * bg[2]) / 255.0
                if mat == 9:
                    fg = (min(255, round(bg[0] * 1.6 + 12)), min(255, round(bg[1] * 1.5 + 8)), min(255, round(bg[2] * 1.3 + 4)))
                elif lum > 0.54:
                    fg = (round(bg[0] * 0.56), round(bg[1] * 0.52), round(bg[2] * 0.46))
                else:
                    fg = (min(255, round(bg[0] + (245 - bg[0]) * 0.35)), min(255, round(bg[1] + (232 - bg[1]) * 0.35)), min(255, round(bg[2] + (205 - bg[2]) * 0.30)))
                pair = (fg, bg)
                if pair != prev:
                    out.append(rgb_escape(fg, bg))
                    prev = pair
            out.append(ch)
        if colour:
            out.append("\x1b[0m")
        lines.append("".join(out))
    return lines


def status_lines(width: int, info: dict[str, int | float | str], t: float, colour: bool) -> list[str]:
    line1 = f"@ascthitics".ljust(max(1, width - 12)) + f"● t {t:05.2f}s"
    line2 = (
        f"{info['phase']}   sunflowers {info['bloomed']}/10   "
        f"seeds {info['seeds']:,}   sun {info['sun_deg']}°   letters {info['letters']:,}"
    )
    line1 = line1[:width].ljust(width)
    line2 = line2[:width].ljust(width)
    if colour:
        return [
            rgb_escape((232, 224, 204), BLACK) + line1 + "\x1b[0m",
            rgb_escape((205, 212, 224), BLACK) + line2 + "\x1b[0m",
        ]
    return [line1, line2]


def parse_args() -> argparse.Namespace:
    parser = argparse.ArgumentParser(description="3D glyph-grid sunflower bouquet animation for the terminal")
    parser.add_argument("--fps", type=float, default=30.0, help="target frames per second")
    parser.add_argument("--duration", type=float, default=0.0, help="seconds to run (0 loops every 15s until Ctrl+C)")
    parser.add_argument("--time", type=float, default=None, help="exact timestamp in seconds when using --once")
    parser.add_argument("--width", type=int, default=0, help="terminal columns, 0 uses current width")
    parser.add_argument("--height", type=int, default=0, help="terminal rows, 0 uses current height")
    parser.add_argument("--seed", type=int, default=21, help="deterministic seed")
    parser.add_argument("--mode", choices=("ascii", "half-block"), default="ascii", help="terminal renderer")
    parser.add_argument("--once", action="store_true", help="render one frame and exit")
    parser.add_argument("--no-color", action="store_true", help="use a monochrome fallback")
    return parser.parse_args()


def main() -> int:
    args = parse_args()
    if hasattr(sys.stdout, "reconfigure"):
        try:
            sys.stdout.reconfigure(encoding="utf-8")
        except (OSError, ValueError):
            pass
    terminal = shutil.get_terminal_size((120, 40))
    width = max(60, args.width or terminal.columns)
    rows = max(18, args.height or terminal.lines)
    colour = sys.stdout.isatty() and not args.no_color
    single_frame = args.once or not sys.stdout.isatty()
    fps = max(1.0, args.fps)
    vscale = 2 if args.mode == "half-block" else 1

    def print_frame(elapsed: float) -> None:
        buf, info = render_frame(width, rows, elapsed, args.seed, vscale)
        body = render_half_block(buf, colour) if args.mode == "half-block" else render_ascii(buf, colour)
        body.extend(status_lines(width, info, elapsed, colour))
        if colour:
            sys.stdout.write("\x1b[H" + "\n".join(body) + "\x1b[J")
        else:
            sys.stdout.write("\n".join(body) + "\n")
        sys.stdout.flush()

    if single_frame:
        t_snap = 7.0 if args.time is None else clamp(args.time, 0.0, DURATION)
        if colour:
            sys.stdout.write("\x1b[48;2;0;0;0m\x1b[2J\x1b[H\x1b[?25l")
        print_frame(t_snap)
        if colour:
            sys.stdout.write("\x1b[0m\x1b[?25h")
            sys.stdout.flush()
        return 0

    start = time.perf_counter()
    next_frame = start
    sys.stdout.write("\x1b[?1049h\x1b[48;2;0;0;0m\x1b[2J\x1b[H\x1b[?25l")
    try:
        while True:
            now = time.perf_counter()
            elapsed = now - start
            if args.duration and elapsed >= args.duration:
                break
            sim_t = elapsed if args.duration else (elapsed % DURATION)
            print_frame(sim_t)
            next_frame += 1.0 / fps
            time.sleep(max(0.0, next_frame - time.perf_counter()))
    except KeyboardInterrupt:
        pass
    finally:
        sys.stdout.write("\x1b[0m\x1b[?25h\x1b[?1049l")
        sys.stdout.flush()
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
