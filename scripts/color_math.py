#!/usr/bin/env python3
"""
nullsequitur/albedo — Unified Color Science Engine

Single source of truth for Bjorn Ottosson Oklab/OKLCH conversions, exact sRGB
gamut boundary and cusp search, WCAG 2.1 contrast, APCA-W3 0.0.98G-4g contrast,
and 8-bit quantization. Imported by both scripts/calibrate_oklch.py and scripts/build.py.
"""

from __future__ import annotations

import math

# Canonical 14 OKLCH accent hue angles (amethyst locked at 299.5 deg, warm honey
# gold at 83.0 deg). Minimum angular spacing around the wheel is 16.0 deg;
# yellow-green (100-130 deg) is intentionally skipped to keep gold warm and sage natural.
CANONICAL_HUES: dict[str, float] = {
    "amethyst": 299.5,
    "violet":   280.0,
    "indigo":   260.0,
    "sapphire": 239.0,
    "sky":      212.0,
    "teal":     181.0,
    "sage":     145.0,
    "gold":      83.0,
    "amber":     66.0,
    "copper":    49.0,
    "coral":     33.0,
    "crimson":   16.0,
    "maroon":   352.0,
    "rose":     326.0,
}

MAX_HUE_DRIFT_DEG = 1.0


def hex_to_rgb(hex_color: str) -> tuple[int, int, int]:
    h = hex_color.lstrip("#")
    if len(h) != 6:
        raise ValueError(f"Invalid hex color: {hex_color}")
    return int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)


def blend_hex(fg: str, bg: str, alpha: float) -> str:
    fr, fg_c, fb = hex_to_rgb(fg)
    br, bg_c, bb = hex_to_rgb(bg)
    r = round(fr * alpha + br * (1.0 - alpha))
    g = round(fg_c * alpha + bg_c * (1.0 - alpha))
    b = round(fb * alpha + bb * (1.0 - alpha))
    return f"#{r:02X}{g:02X}{b:02X}"


def hex_to_rgba(hex_color: str, alpha: float) -> str:
    r, g, b = hex_to_rgb(hex_color)
    return f"rgba({r}, {g}, {b}, {alpha})"


def hex_with_alpha(hex_color: str, alpha: float) -> str:
    a = max(0, min(255, round(alpha * 255)))
    return f"{hex_color}{a:02X}"


def srgb_to_linear(c: float) -> float:
    return c / 12.92 if c <= 0.04045 else ((c + 0.055) / 1.055) ** 2.4


def linear_to_srgb_unit(c: float) -> float:
    c = max(0.0, min(1.0, c))
    return 12.92 * c if c <= 0.0031308 else 1.055 * (c ** (1.0 / 2.4)) - 0.055


def linear_to_srgb_byte(c: float) -> int:
    return max(0, min(255, round(linear_to_srgb_unit(c) * 255)))


def relative_luminance_linear(r: float, g: float, b: float) -> float:
    return 0.2126 * max(0.0, r) + 0.7152 * max(0.0, g) + 0.0722 * max(0.0, b)


def relative_luminance(hex_color: str) -> float:
    r, g, b = (srgb_to_linear(v / 255.0) for v in hex_to_rgb(hex_color))
    return relative_luminance_linear(r, g, b)


def wcag_contrast_linear(l1: float, l2: float) -> float:
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def wcag_contrast(fg: str, bg: str) -> float:
    return wcag_contrast_linear(relative_luminance(fg), relative_luminance(bg))


def _apca_y_from_srgb_unit(r: float, g: float, b: float) -> float:
    y = 0.2126729 * (r ** 2.4) + 0.7151522 * (g ** 2.4) + 0.0721750 * (b ** 2.4)
    return y + (0.022 - y) ** 1.414 if y < 0.022 else y


def _apca_from_ys(txt_y: float, bg_y: float) -> float:
    if abs(bg_y - txt_y) < 0.0005:
        return 0.0
    if bg_y > txt_y:
        sapc = (bg_y ** 0.56 - txt_y ** 0.57) * 1.14
        return (sapc - 0.027) * 100.0 if sapc >= 0.1 else 0.0
    sapc = (bg_y ** 0.65 - txt_y ** 0.62) * 1.14
    return (sapc + 0.027) * 100.0 if sapc <= -0.1 else 0.0


def apca_lc_linear(r_lin: float, g_lin: float, b_lin: float, bg_hex: str) -> float:
    """Continuous APCA-W3 0.0.98G-4g contrast from linear sRGB fg against hex bg."""
    txt_y = _apca_y_from_srgb_unit(
        linear_to_srgb_unit(r_lin),
        linear_to_srgb_unit(g_lin),
        linear_to_srgb_unit(b_lin),
    )
    br, bg, bb = (v / 255.0 for v in hex_to_rgb(bg_hex))
    bg_y = _apca_y_from_srgb_unit(br, bg, bb)
    return _apca_from_ys(txt_y, bg_y)


def apca_lc(fg: str, bg: str) -> float:
    """APCA-W3 0.0.98G-4g perceptual lightness contrast (raw signed float)."""
    fr, fg_c, fb = (v / 255.0 for v in hex_to_rgb(fg))
    br, bg_c, bb = (v / 255.0 for v in hex_to_rgb(bg))
    return _apca_from_ys(
        _apca_y_from_srgb_unit(fr, fg_c, fb),
        _apca_y_from_srgb_unit(br, bg_c, bb),
    )


def rgb_to_oklab(ri: int, gi: int, bi: int) -> tuple[float, float, float]:
    r = srgb_to_linear(ri / 255.0)
    g = srgb_to_linear(gi / 255.0)
    b = srgb_to_linear(bi / 255.0)
    l_ = 0.4122214708 * r + 0.5363325363 * g + 0.0514459929 * b
    m_ = 0.2119034982 * r + 0.6806995451 * g + 0.1073969566 * b
    s_ = 0.0883024619 * r + 0.2817188376 * g + 0.6299787005 * b

    l_c = math.copysign(abs(l_) ** (1.0 / 3.0), l_)
    m_c = math.copysign(abs(m_) ** (1.0 / 3.0), m_)
    s_c = math.copysign(abs(s_) ** (1.0 / 3.0), s_)

    L = 0.2104542553 * l_c + 0.7936177850 * m_c - 0.0040720468 * s_c
    a = 1.9779984951 * l_c - 2.4285922050 * m_c + 0.4505937099 * s_c
    b_ = 0.0259040371 * l_c + 0.7827717662 * m_c - 0.8086757660 * s_c
    return L, a, b_


def hex_to_oklab(hex_color: str) -> tuple[float, float, float]:
    return rgb_to_oklab(*hex_to_rgb(hex_color))


def rgb_to_oklch(ri: int, gi: int, bi: int) -> tuple[float, float, float]:
    L, a, b_ = rgb_to_oklab(ri, gi, bi)
    C = math.hypot(a, b_)
    H = math.degrees(math.atan2(b_, a)) % 360.0 if C > 1e-6 else 0.0
    return L, C, H


def hex_to_oklch(hex_color: str) -> tuple[float, float, float]:
    """Exact sRGB -> Oklab -> OKLCH conversion (raw unrounded floats)."""
    return rgb_to_oklch(*hex_to_rgb(hex_color))


def oklab_delta_e(hx1: str, hx2: str) -> float:
    L1, a1, b1 = hex_to_oklab(hx1)
    L2, a2, b2 = hex_to_oklab(hx2)
    return math.sqrt((L1 - L2) ** 2 + (a1 - a2) ** 2 + (b1 - b2) ** 2)


def oklch_to_linear_srgb(L: float, C: float, H_deg: float) -> tuple[float, float, float]:
    h_rad = math.radians(H_deg)
    a = C * math.cos(h_rad)
    b = C * math.sin(h_rad)

    l_ = L + 0.3963377774 * a + 0.2158037573 * b
    m_ = L - 0.1055613458 * a - 0.0638541728 * b
    s_ = L - 0.0894841775 * a - 1.2914855480 * b

    l = l_ ** 3
    m = m_ ** 3
    s = s_ ** 3

    r = +4.0767416621 * l - 3.3077115913 * m + 0.2309699292 * s
    g = -1.2684380046 * l + 2.6097574011 * m - 0.3413193965 * s
    b_out = -0.0041960863 * l - 0.7034186147 * m + 1.7076147010 * s
    return r, g, b_out


def in_srgb_gamut(r: float, g: float, b: float) -> bool:
    eps = -1e-6
    hi = 1.0 + 1e-6
    return (eps <= r <= hi) and (eps <= g <= hi) and (eps <= b <= hi)


def max_srgb_chroma(L: float, H_deg: float) -> float:
    """Exact 40-step bisection for maximum in-gamut sRGB chroma at (L, H)."""
    lo, hi = 0.0, 0.40
    for _ in range(40):
        mid = (lo + hi) * 0.5
        if in_srgb_gamut(*oklch_to_linear_srgb(L, mid, H_deg)):
            lo = mid
        else:
            hi = mid
    return lo


def srgb_gamut_cusp(H_deg: float) -> tuple[float, float]:
    """Golden-section search for the sRGB gamut cusp (L_cusp, C_cusp) at hue H_deg."""
    a, b = 0.30, 0.98
    phi = (math.sqrt(5.0) - 1.0) * 0.5
    c = b - phi * (b - a)
    d = a + phi * (b - a)
    fc = max_srgb_chroma(c, H_deg)
    fd = max_srgb_chroma(d, H_deg)
    for _ in range(36):
        if fc < fd:
            a, c, fc = c, d, fd
            d = a + phi * (b - a)
            fd = max_srgb_chroma(d, H_deg)
        else:
            b, d, fd = d, c, fc
            c = b - phi * (b - a)
            fc = max_srgb_chroma(c, H_deg)
    L_c = (a + b) * 0.5
    return L_c, max_srgb_chroma(L_c, H_deg)


def soft_knee_chroma(
    C_tgt: float,
    L: float,
    H_deg: float,
    *,
    safety: float,
    p: float = 7.0,
) -> float:
    """Smooth gamut-aware chroma with explicit safety factor and crisp knee (p=7)."""
    c_lim = safety * max_srgb_chroma(L, H_deg)
    if c_lim <= 1e-6 or C_tgt <= 1e-6:
        return 0.0
    return (C_tgt * c_lim) / ((C_tgt ** p + c_lim ** p) ** (1.0 / p))


def hue_diff(a: float, b: float) -> float:
    d = abs(a - b) % 360.0
    return min(d, 360.0 - d)


def oklch_to_hex(
    L: float,
    C: float,
    H_deg: float,
    *,
    min_contrast_bg: str | None = None,
    min_contrast: float = 0.0,
) -> str:
    """Quantize OKLCH to 8-bit hex with ±1 RGB neighbor search and optional contrast guard."""
    c_use = C
    r, g, b = oklch_to_linear_srgb(L, c_use, H_deg)
    if not in_srgb_gamut(r, g, b):
        c_use = min(C, max_srgb_chroma(L, H_deg) * 0.999)
        r, g, b = oklch_to_linear_srgb(L, c_use, H_deg)
    r0, g0, b0 = linear_to_srgb_byte(r), linear_to_srgb_byte(g), linear_to_srgb_byte(b)
    if c_use < 0.02 and min_contrast_bg is None:
        return f"#{r0:02X}{g0:02X}{b0:02X}"

    best_rgb = (r0, g0, b0)
    best_key: tuple[float, float, float] | None = None
    for dr in (-1, 0, 1):
        rr = r0 + dr
        if not (0 <= rr <= 255):
            continue
        for dg in (-1, 0, 1):
            gg = g0 + dg
            if not (0 <= gg <= 255):
                continue
            for db in (-1, 0, 1):
                bb = b0 + db
                if not (0 <= bb <= 255):
                    continue
                if min_contrast_bg is not None:
                    hx = f"#{rr:02X}{gg:02X}{bb:02X}"
                    if wcag_contrast(hx, min_contrast_bg) < min_contrast:
                        continue
                Lc, Cc, Hc = rgb_to_oklch(rr, gg, bb)
                h_err = hue_diff(Hc, H_deg) if c_use >= 0.02 else 0.0
                lc_err = abs(Lc - L) + abs(Cc - c_use)
                key = (max(0.0, h_err - 0.4), lc_err, h_err)
                if best_key is None or key < best_key:
                    best_key = key
                    best_rgb = (rr, gg, bb)
    return f"#{best_rgb[0]:02X}{best_rgb[1]:02X}{best_rgb[2]:02X}"
