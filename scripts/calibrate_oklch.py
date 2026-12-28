#!/usr/bin/env python3
"""
nullsequitur/albedo — Unified Gamut-Aware Parametric OKLCH Palette Solver

Generates palette/albedo.json deterministically from exact Bjorn Ottosson OKLCH math
(shared via scripts/color_math.py):
  - Locks all 4 base canvases and primary text anchors (and dark comment anchors).
  - Solves all 12 neutrals parametrically in OKLCH with distinct monotonic chrome planes,
    recessed light surface0, and quiet light overlay2 comments (~4.9-5.1:1 on base,
    >= 4.6:1 on surface0) so syntax accents sit unmistakably richer and darker.
  - Solves ALL 14 syntax accents (amethyst locked at H = 299.5 deg) per flavor via a
    gamut-aware parametric lightness curve L(H) following the sRGB gamut cusp ridge
    L_cusp(H) plus alternating lightness tiering for 3D OKLab separation, bounded by
    continuous linear-sRGB bisection (zero discretization inversions) and quantized
    once at the end with hard contrast-floor guards.
"""

from __future__ import annotations

import json
from pathlib import Path

try:
    from scripts import color_math as cm
except ImportError:
    import color_math as cm

ROOT = Path(__file__).resolve().parent.parent
PALETTE_PATH = ROOT / "palette" / "albedo.json"

HUES = cm.CANONICAL_HUES
_CUSPS = {k: cm.srgb_gamut_cusp(h)[0] for k, h in HUES.items()}
_L_BAR = sum(_CUSPS.values()) / len(_CUSPS)

# Explicit alternating lightness tiers for 3D OKLab separation without neon chroma
TIER_DARK: dict[str, float] = {
    "amethyst": -0.35,
    "violet":    0.90,
    "indigo":   -1.00,
    "sapphire": -0.15,
    "sky":       1.00,
    "teal":     -0.45,
    "sage":     -0.55,
    "gold":      0.90,
    "amber":    -0.05,
    "copper":   -1.00,
    "coral":     0.95,
    "crimson":  -1.00,
    "maroon":    0.90,
    "rose":     -0.90,
}

TIER_LIGHT: dict[str, float] = {
    "amethyst": -0.85,
    "violet":    0.70,
    "indigo":   -0.85,
    "sapphire":  0.85,
    "sky":      -0.85,
    "teal":      0.85,
    "sage":     -0.65,
    "gold":      0.95,
    "amber":    -0.50,
    "copper":    0.85,
    "coral":    -0.85,
    "crimson":   0.60,
    "maroon":   -0.85,
    "rose":      0.70,
}


def _solve_dark_floor_L(
    base_hex: str,
    surface0_hex: str,
    wcag_base_floor: float,
    wcag_s0_floor: float,
    apca_base_floor: float,
    C_tgt: float,
    H_deg: float,
    *,
    safety: float,
    p: float,
) -> float:
    """Continuous linear-sRGB bisection for minimum dark lightness meeting all contrast floors."""
    base_y = cm.relative_luminance(base_hex)
    surf0_y = cm.relative_luminance(surface0_hex)
    lo, hi = 0.55, 0.95
    for _ in range(44):
        mid = (lo + hi) * 0.5
        c_eff = cm.soft_knee_chroma(C_tgt, mid, H_deg, safety=safety, p=p)
        r, g, b = cm.oklch_to_linear_srgb(mid, c_eff, H_deg)
        y = cm.relative_luminance_linear(r, g, b)
        ok = (
            cm.wcag_contrast_linear(y, base_y) >= wcag_base_floor
            and cm.wcag_contrast_linear(y, surf0_y) >= wcag_s0_floor
            and abs(cm.apca_lc_linear(r, g, b, base_hex)) >= apca_base_floor
        )
        if ok:
            hi = mid
        else:
            lo = mid
    return hi


def _solve_light_ceil_L(
    base_hex: str,
    surface0_hex: str,
    wcag_base_floor: float,
    wcag_s0_floor: float,
    C_tgt: float,
    H_deg: float,
    *,
    safety: float,
    p: float,
) -> float:
    """Continuous linear-sRGB bisection for maximum light lightness meeting WCAG floors."""
    base_y = cm.relative_luminance(base_hex)
    surf0_y = cm.relative_luminance(surface0_hex)
    lo, hi = 0.22, 0.72
    for _ in range(44):
        mid = (lo + hi) * 0.5
        c_eff = cm.soft_knee_chroma(C_tgt, mid, H_deg, safety=safety, p=p)
        r, g, b = cm.oklch_to_linear_srgb(mid, c_eff, H_deg)
        y = cm.relative_luminance_linear(r, g, b)
        ok = (
            cm.wcag_contrast_linear(y, base_y) >= wcag_base_floor
            and cm.wcag_contrast_linear(y, surf0_y) >= wcag_s0_floor
        )
        if ok:
            lo = mid
        else:
            hi = mid
    return lo


def solve_dark_accents(
    base_hex: str,
    surface0_hex: str,
    *,
    L0: float,
    alpha: float,
    alt_amp: float,
    C_base: float,
    apca_floor: float,
    safety: float = 0.95,
    p: float = 6.0,
) -> dict[str, str]:
    """Solve all 14 dark accents along the sRGB gamut cusp ridge with calm editorial chroma."""
    out: dict[str, str] = {}
    for name, hue in HUES.items():
        c_tgt = C_base + 0.015 * ((0.74 - _CUSPS[name]) / 0.22)
        L_des = L0 + alpha * (_CUSPS[name] - _L_BAR) + alt_amp * TIER_DARK[name]
        L_min = _solve_dark_floor_L(
            base_hex,
            surface0_hex,
            wcag_base_floor=5.20,
            wcag_s0_floor=4.70,
            apca_base_floor=apca_floor,
            C_tgt=c_tgt,
            H_deg=hue,
            safety=safety,
            p=p,
        )
        L = min(0.875, max(L_des, L_min))
        c_eff = cm.soft_knee_chroma(c_tgt, L, hue, safety=safety, p=p)
        out[name] = cm.oklch_to_hex(L, c_eff, hue, min_contrast_bg=surface0_hex, min_contrast=4.60)
    return out


def solve_light_accents(
    base_hex: str,
    surface0_hex: str,
    *,
    L0: float,
    alpha: float,
    alt_amp: float,
    C_tgt: float,
    wcag_base_floor: float,
    wcag_s0_floor: float,
    safety: float = 0.95,
    p: float = 6.0,
) -> dict[str, str]:
    """Solve all 14 light accents cleanly richer/darker than comments with warm honey gold."""
    out: dict[str, str] = {}
    for name, hue in HUES.items():
        L_des = 0.56 if name == "gold" else (L0 + alpha * (_CUSPS[name] - _L_BAR) + alt_amp * TIER_LIGHT[name])
        wb = 5.02 if name == "gold" else wcag_base_floor
        ws = 4.62 if name == "gold" else wcag_s0_floor
        L_max = _solve_light_ceil_L(
            base_hex,
            surface0_hex,
            wcag_base_floor=wb,
            wcag_s0_floor=ws,
            C_tgt=C_tgt,
            H_deg=hue,
            safety=safety,
            p=p,
        )
        L = max(0.34, min(L_des, L_max))
        c_eff = cm.soft_knee_chroma(C_tgt, L, hue, safety=safety, p=p)
        out[name] = cm.oklch_to_hex(L, c_eff, hue, min_contrast_bg=surface0_hex, min_contrast=4.60)
    return out


def solve_neutral_ramp(
    specs: dict[str, tuple[float, float, float]],
    locks: dict[str, str],
) -> dict[str, str]:
    out: dict[str, str] = {}
    for tok, (L, C, H) in specs.items():
        if tok in locks:
            out[tok] = locks[tok]
        else:
            out[tok] = cm.oklch_to_hex(L, C, H)
    return out


def build_palette() -> dict:
    data = json.loads(PALETTE_PATH.read_text(encoding="utf-8"))

    # Parametric neutral ladders (preserving locked dark base and primary text anchors)
    umbra_neutrals = solve_neutral_ramp(
        {
            "bg0":      (0.154, 0.020, 284.0),
            "bg1":      (0.182, 0.022, 284.0),
            "base":     (0.211, 0.024, 284.2),
            "surface0": (0.240, 0.027, 284.0),
            "surface1": (0.282, 0.032, 284.0),
            "surface2": (0.336, 0.038, 283.5),
            "overlay0": (0.432, 0.047, 283.0),
            "overlay1": (0.528, 0.052, 282.5),
            "overlay2": (0.624, 0.051, 282.2),
            "subtext0": (0.684, 0.046, 282.3),
            "subtext1": (0.804, 0.034, 282.0),
            "text":     (0.943, 0.013, 286.1),
        },
        locks={"base": "#171723", "overlay2": "#8284A6", "text": "#EBEBF5"},
    )

    penumbra_neutrals = solve_neutral_ramp(
        {
            "bg0":      (0.200, 0.023, 284.0),
            "bg1":      (0.230, 0.026, 284.0),
            "base":     (0.259, 0.028, 284.3),
            "surface0": (0.289, 0.031, 284.0),
            "surface1": (0.332, 0.036, 284.0),
            "surface2": (0.386, 0.042, 283.5),
            "overlay0": (0.478, 0.049, 283.0),
            "overlay1": (0.570, 0.051, 282.5),
            "overlay2": (0.663, 0.047, 282.2),
            "subtext0": (0.715, 0.044, 282.3),
            "subtext1": (0.824, 0.033, 282.0),
            "text":     (0.949, 0.012, 286.2),
        },
        locks={"base": "#222231", "overlay2": "#8E90B0", "text": "#EDEDF6"},
    )

    # Light flavors (airy warm archival paper): base is brightest paper; surface0
    # steps recessed (-0.026 L) with monotonic chrome steps:
    # base > surface0 > bg1 > bg0 > surface1 > surface2.
    # overlay2 clears >= 4.53:1 on surface0 while sitting quieter than all 14 accents on base.
    antumbra_neutrals = solve_neutral_ramp(
        {
            "bg0":      (0.898, 0.016,  90.0),
            "bg1":      (0.925, 0.015,  90.5),
            "base":     (0.978, 0.012,  91.5),
            "surface0": (0.952, 0.013,  91.0),
            "surface1": (0.860, 0.017,  89.5),
            "surface2": (0.808, 0.018,  88.5),
            "overlay0": (0.718, 0.013,  86.0),
            "overlay1": (0.618, 0.004,  86.0),
            "overlay2": (0.534, 0.030, 280.5),
            "subtext0": (0.474, 0.038, 278.5),
            "subtext1": (0.336, 0.040, 278.5),
            "text":     (0.233, 0.029, 280.9),
        },
        locks={"text": "#1B1C2B"},
    )

    corona_neutrals = solve_neutral_ramp(
        {
            "bg0":      (0.916, 0.008,  90.0),
            "bg1":      (0.942, 0.007,  90.5),
            "base":     (0.994, 0.004,  91.4),
            "surface0": (0.968, 0.005,  91.0),
            "surface1": (0.878, 0.010,  89.5),
            "surface2": (0.824, 0.012,  88.5),
            "overlay0": (0.728, 0.008,  86.0),
            "overlay1": (0.624, 0.004,  86.0),
            "overlay2": (0.548, 0.030, 279.0),
            "subtext0": (0.462, 0.038, 278.5),
            "subtext1": (0.312, 0.040, 278.0),
            "text":     (0.196, 0.024, 280.2),
        },
        locks={"text": "#131420"},
    )

    umbra_accents = solve_dark_accents(
        umbra_neutrals["base"],
        umbra_neutrals["surface0"],
        L0=0.746,
        alpha=0.22,
        alt_amp=0.044,
        C_base=0.118,
        apca_floor=45.5,
    )
    penumbra_accents = solve_dark_accents(
        penumbra_neutrals["base"],
        penumbra_neutrals["surface0"],
        L0=0.766,
        alpha=0.20,
        alt_amp=0.044,
        C_base=0.112,
        apca_floor=46.5,
    )
    antumbra_accents = solve_light_accents(
        antumbra_neutrals["base"],
        antumbra_neutrals["surface0"],
        L0=0.472,
        alpha=0.12,
        alt_amp=0.044,
        C_tgt=0.152,
        wcag_base_floor=5.20,
        wcag_s0_floor=4.80,
    )
    corona_accents = solve_light_accents(
        corona_neutrals["base"],
        corona_neutrals["surface0"],
        L0=0.460,
        alpha=0.12,
        alt_amp=0.044,
        C_tgt=0.152,
        wcag_base_floor=5.45,
        wcag_s0_floor=5.00,
    )

    data["flavors"]["umbra"]["reflectance"] = round(cm.relative_luminance(umbra_neutrals["base"]), 2)
    data["flavors"]["penumbra"]["reflectance"] = round(cm.relative_luminance(penumbra_neutrals["base"]), 2)
    data["flavors"]["antumbra"]["reflectance"] = round(cm.relative_luminance(antumbra_neutrals["base"]), 2)
    data["flavors"]["corona"]["reflectance"] = round(cm.relative_luminance(corona_neutrals["base"]), 2)

    data["flavors"]["umbra"]["neutrals"] = umbra_neutrals
    data["flavors"]["penumbra"]["neutrals"] = penumbra_neutrals
    data["flavors"]["antumbra"]["neutrals"] = antumbra_neutrals
    data["flavors"]["corona"]["neutrals"] = corona_neutrals

    data["flavors"]["umbra"]["accents"] = umbra_accents
    data["flavors"]["penumbra"]["accents"] = penumbra_accents
    data["flavors"]["antumbra"]["accents"] = antumbra_accents
    data["flavors"]["corona"]["accents"] = corona_accents

    return data


def main() -> None:
    data = build_palette()
    PALETTE_PATH.write_text(json.dumps(data, indent=2) + "\n", encoding="utf-8")
    print("Wrote gamut-aware OKLCH-calibrated palette/albedo.json")


if __name__ == "__main__":
    main()
