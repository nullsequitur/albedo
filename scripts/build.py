#!/usr/bin/env python3
"""
nullsequitur/albedo — Single-Source-of-Truth Compiler & Optical Verifier

Zero external dependencies (Python 3.11+ stdlib only).
Reads palette/albedo.json, imports all color science from scripts/color_math.py,
enforces WCAG 2.1 AA (on both base and surface0), APCA Lc floors, OKLCH hue locks,
pairwise ΔE_OK separability, selection contrast, button foreground contrast, ANSI 16
uniqueness/contrast/chroma retention, and valid JSON/TOML/SVG syntax across all ports.

Usage:
  python3 scripts/build.py          # Compile all ports into dist/ and brand/banner SVGs in docs/
  python3 scripts/build.py --check  # Verify all optical/syntax invariants & clean dist/
"""

from __future__ import annotations

import argparse
import colorsys
import json
import re
import sys
import tomllib
import xml.etree.ElementTree as ET
import zipfile
from pathlib import Path
from xml.sax.saxutils import escape as xml_escape

try:
    from scripts import brand
    from scripts import color_math as cm
except ImportError:
    import brand
    import color_math as cm

ROOT = Path(__file__).resolve().parent.parent
PALETTE_PATH = ROOT / "palette" / "albedo.json"
DIST_DIR = ROOT / "dist"
DOCS_DIR = ROOT / "docs"
BANNER_PATH = DOCS_DIR / "albedo-banner.svg"
COMPARE_THEMES_PATH = DOCS_DIR / "compare-themes.json"
README_PATH = ROOT / "README.md"

CANONICAL_HUES = cm.CANONICAL_HUES
MAX_HUE_DRIFT_DEG = cm.MAX_HUE_DRIFT_DEG

ANSI_BASE_TOKENS = ("crimson", "sage", "gold", "sapphire", "amethyst", "teal")
HEX_RE = re.compile(r"^#[0-9A-Fa-f]{6}$")


# ---------------------------------------------------------------------------
# Derived Surfaces & ANSI 16-Color Derivation
# ---------------------------------------------------------------------------

def selection_bg(fl: dict) -> str:
    """Amethyst-tinted selection surface blended over base so selected syntax stays legible."""
    n = fl["neutrals"]
    a = fl["accents"]
    alpha = 0.22 if fl["mode"] == "dark" else 0.16
    return cm.blend_hex(a["amethyst"], n["base"], alpha)


def diff_alphas(is_dark: bool) -> tuple[float, float, float]:
    """Unified (text_alpha, line_alpha, emphasis_alpha) for VS Code & Neovim diffs."""
    return (0.16, 0.10, 0.24) if is_dark else (0.15, 0.11, 0.22)


def derive_ansi_bright(hex_color: str, token: str, is_dark: bool, base_hex: str) -> str:
    """Derive a true ANSI bright variant along the exact canonical OKLCH hue.

    Dark themes follow @catppuccin/palette v1.7+'s perceptual -L, +C emphasis model:
    stepping slightly deeper into the wide center of the sRGB gamut lets bright
    ANSI slots gain strong chroma without clipping red or washing toward pastel.
    Light themes step deeper (-L) near the sRGB gamut boundary for bolder dark-ink
    contrast emphasis.
    """
    L, C, _ = cm.hex_to_oklch(hex_color)
    H = CANONICAL_HUES[token]
    if is_dark:
        for dL in (-0.048, -0.040, -0.032, -0.024):
            L_b = max(0.60, L + dL)
            c_max = cm.max_srgb_chroma(L_b, H) * 0.96
            C_b = min(c_max, max(C + 0.036, C * 1.32))
            cand = cm.oklch_to_hex(L_b, C_b, H, min_contrast_bg=base_hex, min_contrast=4.55)
            _, c_act, _ = cm.hex_to_oklch(cand)
            if c_act >= C + 0.020 and cm.oklab_delta_e(hex_color, cand) >= 0.048:
                return cand
        L_b = max(0.60, L - 0.035)
        C_b = min(cm.max_srgb_chroma(L_b, H) * 0.96, max(C + 0.036, C * 1.32))
        return cm.oklch_to_hex(L_b, C_b, H, min_contrast_bg=base_hex, min_contrast=4.55)

    # Polarity-symmetric light bold: deeper, richer ink (-0.068 L)
    L_b = max(0.30, L - 0.068)
    C_b = cm.soft_knee_chroma(min(0.165, C * 1.15), L_b, H, safety=0.96, p=6.0)
    return cm.oklch_to_hex(L_b, C_b, H, min_contrast_bg=base_hex, min_contrast=4.60)


def ansi_palette(fl: dict) -> list[str]:
    """Return 16 distinct ANSI colors (0..15) with true Normal vs. Bright emphasis."""
    n = fl["neutrals"]
    a = fl["accents"]
    is_dark = fl["mode"] == "dark"
    base_hex = n["base"]
    base6 = [a[tok] for tok in ANSI_BASE_TOKENS]
    bright6 = [
        derive_ansi_bright(a[tok], tok, is_dark, base_hex)
        for tok in ANSI_BASE_TOKENS
    ]

    if is_dark:
        return [
            n["surface1"],  # 0  black
            base6[0],       # 1  red (crimson)
            base6[1],       # 2  green (sage)
            base6[2],       # 3  yellow (gold)
            base6[3],       # 4  blue (sapphire)
            base6[4],       # 5  magenta (amethyst)
            base6[5],       # 6  cyan (teal)
            n["subtext1"],  # 7  white
            n["overlay2"],  # 8  bright black (AA-legible muted autosuggestions)
            bright6[0],     # 9  bright red
            bright6[1],     # 10 bright green
            bright6[2],     # 11 bright yellow
            bright6[3],     # 12 bright blue
            bright6[4],     # 13 bright magenta
            bright6[5],     # 14 bright cyan
            n["text"],      # 15 bright white
        ]
    return [
        n["text"],      # 0  black (primary ink)
        base6[0],       # 1  red (crimson)
        base6[1],       # 2  green (sage)
        base6[2],       # 3  yellow (gold)
        base6[3],       # 4  blue (sapphire)
        base6[4],       # 5  magenta (amethyst)
        base6[5],       # 6  cyan (teal)
        n["subtext0"],  # 7  white (legible secondary ink on light terminals)
        n["overlay2"],  # 8  bright black (AA-legible muted autosuggestions)
        bright6[0],     # 9  bright red (deeper-ink emphasis)
        bright6[1],     # 10 bright green
        bright6[2],     # 11 bright yellow
        bright6[3],     # 12 bright blue
        bright6[4],     # 13 bright magenta
        bright6[5],     # 14 bright cyan
        n["subtext1"],  # 15 bright white (high-contrast emphasis on light terminals)
    ]


# ---------------------------------------------------------------------------
# Optical Verification Engine
# ---------------------------------------------------------------------------

def verify_palette(data: dict) -> dict:
    """Enforce all WCAG, APCA, OKLCH hue, ΔE_OK, selection, button, and ANSI 16 invariants."""
    errors: list[str] = []
    report: dict = {}

    neutral_wcag_floors = {
        "text": 10.0,
        "subtext1": 7.0,
        "subtext0": 4.5,
        "overlay2": 4.5,
    }
    neutral_apca_floors = {
        "text": 90.0,
        "subtext1": 65.0,
        "subtext0": 45.0,
        "overlay2": 35.0,
    }

    for slug, fl in data["flavors"].items():
        n = fl["neutrals"]
        a = fl["accents"]
        base = n["base"]
        surface0 = n["surface0"]
        is_dark = fl["mode"] == "dark"
        flavor_report: dict = {}

        # Verify structured copy exists
        copy_obj = fl.get("copy", {})
        for field in ("eclipse", "palette", "lighting"):
            if not isinstance(copy_obj.get(field), str) or not copy_obj[field].strip():
                errors.append(f"[{slug}] missing flavor copy.{field} in palette/albedo.json")

        # Verify pairwise neutral plane separation across all 12 neutrals
        neutral_items = list(n.items())
        for i in range(len(neutral_items)):
            k1, h1 = neutral_items[i]
            for j in range(i + 1, len(neutral_items)):
                k2, h2 = neutral_items[j]
                de = cm.oklab_delta_e(h1, h2)
                if de < 0.025:
                    errors.append(
                        f"[{slug}] neutrals '{k1}' ({h1}) & '{k2}' ({h2}) too close: ΔE_OK = {de:.4f} < 0.025"
                    )

        for tok, hx in n.items():
            ratio = cm.wcag_contrast(hx, base)
            lc = cm.apca_lc(hx, base)
            L, C, H = cm.hex_to_oklch(hx)
            flavor_report[tok] = {
                "hex": hx,
                "oklch": [round(L, 4), round(C, 4), round(H, 1)],
                "wcag": round(ratio, 2),
                "apca": round(lc, 1),
            }
            if tok in neutral_wcag_floors and ratio < neutral_wcag_floors[tok]:
                errors.append(
                    f"[{slug}] neutral '{tok}' ({hx}) WCAG vs base ({base}) = {ratio:.2f}:1 < {neutral_wcag_floors[tok]}:1"
                )
            if tok in neutral_apca_floors and abs(lc) < neutral_apca_floors[tok]:
                errors.append(
                    f"[{slug}] neutral '{tok}' ({hx}) APCA |Lc| vs base = {abs(lc):.1f} < {neutral_apca_floors[tok]:.1f}"
                )

        # Verify comments (overlay2) pass WCAG AA against surface0
        ov2_base = cm.wcag_contrast(n["overlay2"], base)
        ov2_surf0 = cm.wcag_contrast(n["overlay2"], surface0)
        if ov2_surf0 < 4.5:
            errors.append(
                f"[{slug}] overlay2 ({n['overlay2']}) WCAG vs surface0 ({surface0}) = {ov2_surf0:.2f}:1 < 4.5:1"
            )

        accent_items = list(a.items())
        accent_Ls: list[float] = []
        for tok, hx in accent_items:
            ratio = cm.wcag_contrast(hx, base)
            lc = cm.apca_lc(hx, base)
            L, C, H = cm.hex_to_oklch(hx)
            accent_Ls.append(L)
            flavor_report[tok] = {
                "hex": hx,
                "oklch": [round(L, 4), round(C, 4), round(H, 1)],
                "wcag": round(ratio, 2),
                "apca": round(lc, 1),
            }
            if ratio < 5.0:
                errors.append(
                    f"[{slug}] accent '{tok}' ({hx}) WCAG vs base ({base}) = {ratio:.2f}:1 < 5.0:1"
                )
            ratio_s0 = cm.wcag_contrast(hx, surface0)
            if ratio_s0 < 4.5:
                errors.append(
                    f"[{slug}] accent '{tok}' ({hx}) WCAG vs surface0 ({surface0}) = {ratio_s0:.2f}:1 < 4.5:1"
                )
            if abs(lc) < 45.0:
                errors.append(
                    f"[{slug}] accent '{tok}' ({hx}) APCA |Lc| vs base = {abs(lc):.1f} < 45.0"
                )
            if is_dark and C > 0.13:
                errors.append(
                    f"[{slug}] dark accent '{tok}' ({hx}) OKLCH chroma C = {C:.4f} > 0.130 (neon guard)"
                )
            if not is_dark and ratio <= ov2_base:
                errors.append(
                    f"[{slug}] light accent '{tok}' ({hx}, {ratio:.2f}:1) is not higher contrast than overlay2 comments ({ov2_base:.2f}:1)"
                )
            if tok in CANONICAL_HUES:
                drift = cm.hue_diff(H, CANONICAL_HUES[tok])
                if drift > MAX_HUE_DRIFT_DEG:
                    errors.append(
                        f"[{slug}] accent '{tok}' ({hx}) OKLCH hue {H:.1f}° drifted {drift:.1f}° from {CANONICAL_HUES[tok]}° (> {MAX_HUE_DRIFT_DEG}°)"
                    )

        if is_dark and (max(accent_Ls) - min(accent_Ls)) < 0.12:
            errors.append(
                f"[{slug}] dark accent L span = {max(accent_Ls) - min(accent_Ls):.3f} < 0.120"
            )

        # Verify pairwise accent separability (ΔE_OK >= 0.055 across all 4 flavors)
        for i in range(len(accent_items)):
            k1, h1 = accent_items[i]
            for j in range(i + 1, len(accent_items)):
                k2, h2 = accent_items[j]
                de = cm.oklab_delta_e(h1, h2)
                if de < 0.055:
                    errors.append(
                        f"[{slug}] accents '{k1}' ({h1}) & '{k2}' ({h2}) too close: ΔE_OK = {de:.4f} < 0.055"
                    )

        # Verify accentFg contrast >= 4.5:1 against all accent pill/button backgrounds
        for bg_tok in ("amethyst", "violet", "sage", "gold", "amber", "coral"):
            btn_ratio = cm.wcag_contrast(fl["accentFg"], a[bg_tok])
            if btn_ratio < 4.5:
                errors.append(
                    f"[{slug}] accentFg ({fl['accentFg']}) vs {bg_tok} ({a[bg_tok]}) = {btn_ratio:.2f}:1 < 4.5:1"
                )

        # Verify selection_bg contrast: text >= 4.5:1 and all 14 accents >= 3.5:1
        sel = selection_bg(fl)
        sel_text = cm.wcag_contrast(n["text"], sel)
        if sel_text < 4.5:
            errors.append(
                f"[{slug}] text ({n['text']}) on selection_bg ({sel}) = {sel_text:.2f}:1 < 4.5:1"
            )
        for tok, hx in accent_items:
            sel_acc = cm.wcag_contrast(hx, sel)
            if sel_acc < 3.5:
                errors.append(
                    f"[{slug}] accent '{tok}' ({hx}) on selection_bg ({sel}) = {sel_acc:.2f}:1 < 3.5:1"
                )

        # Verify ANSI 16 uniqueness, contrast, bright chroma retention, and normal↔bright ΔE_OK
        ansi = ansi_palette(fl)
        if len(set(ansi)) != 16:
            errors.append(f"[{slug}] ANSI 16 palette contains duplicate hex colors")
        for slot in (1, 2, 3, 4, 5, 6, 8, 9, 10, 11, 12, 13, 14):
            r = cm.wcag_contrast(ansi[slot], base)
            if r < 4.5:
                errors.append(
                    f"[{slug}] ANSI slot {slot} ({ansi[slot]}) WCAG vs base ({base}) = {r:.2f}:1 < 4.5:1"
                )
        if not is_dark:
            for slot in (7, 15):
                r = cm.wcag_contrast(ansi[slot], base)
                if r < 4.5:
                    errors.append(
                        f"[{slug}] light ANSI slot {slot} ({ansi[slot]}) WCAG vs base ({base}) = {r:.2f}:1 < 4.5:1"
                    )
        for idx, tok in enumerate(ANSI_BASE_TOKENS):
            slot = idx + 1
            de_ab = cm.oklab_delta_e(ansi[slot], ansi[slot + 8])
            if de_ab < 0.045:
                errors.append(
                    f"[{slug}] ANSI {slot} ({ansi[slot]}) & bright {slot + 8} ({ansi[slot + 8]}) too close: ΔE_OK = {de_ab:.4f} < 0.045"
                )
            _, c_bright, h_bright = cm.hex_to_oklch(ansi[slot + 8])
            b_drift = cm.hue_diff(h_bright, CANONICAL_HUES[tok])
            if b_drift > MAX_HUE_DRIFT_DEG:
                errors.append(
                    f"[{slug}] ANSI bright {slot + 8} ({tok}, {ansi[slot + 8]}) hue {h_bright:.1f}° drifted {b_drift:.1f}° from {CANONICAL_HUES[tok]}°"
                )
            if is_dark:
                _, c_norm, _ = cm.hex_to_oklch(ansi[slot])
                if c_bright < c_norm + 0.020:
                    errors.append(
                        f"[{slug}] dark ANSI bright {slot + 8} ({tok}, C={c_bright:.4f}) did not gain vivid chroma over normal C ({c_norm:.4f})"
                    )

        report[slug] = flavor_report

    if errors:
        print("OPTICAL VERIFICATION FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)

    return report


def verify_compare_themes() -> None:
    """Validate docs/compare-themes.json schema, required token keys, and hex formats."""
    if not COMPARE_THEMES_PATH.exists():
        print(f"ERROR: missing {COMPARE_THEMES_PATH.relative_to(ROOT)}", file=sys.stderr)
        sys.exit(1)
    raw = json.loads(COMPARE_THEMES_PATH.read_text(encoding="utf-8"))
    errors: list[str] = []
    themes = raw.get("themes")
    credits_list = raw.get("credits")
    if not isinstance(themes, dict) or not themes:
        errors.append("compare-themes.json: 'themes' must be a non-empty object")
    if not isinstance(credits_list, list) or not credits_list:
        errors.append("compare-themes.json: 'credits' must be a non-empty list")

    req_meta = ("group", "name", "mode", "repo", "repoLabel")
    req_hex = (
        "bg0", "bg1", "base", "surface0", "border", "ln", "comment", "subtext", "text",
        "keyword", "decorator", "fn", "prop", "op", "type", "string", "number",
        "escape", "builtin", "error", "param", "cursor", "accent",
    )
    if isinstance(themes, dict):
        for tid, t in themes.items():
            for k in req_meta:
                if not isinstance(t.get(k), str) or not t[k].strip():
                    errors.append(f"compare-themes.json [{tid}]: missing '{k}'")
            if t.get("mode") not in ("dark", "light"):
                errors.append(f"compare-themes.json [{tid}]: invalid mode '{t.get('mode')}'")
            for k in req_hex:
                val = t.get(k)
                if not isinstance(val, str) or not HEX_RE.match(val):
                    errors.append(f"compare-themes.json [{tid}]: invalid hex for '{k}': {val!r}")
    if isinstance(credits_list, list):
        for idx, c in enumerate(credits_list):
            for k in ("name", "label", "url"):
                if not isinstance(c.get(k), str) or not c[k].strip():
                    errors.append(f"compare-themes.json credits[{idx}]: missing '{k}'")

    if errors:
        print("COMPARE-THEMES VALIDATION FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)


def verify_docs_no_hardcoding(data: dict) -> None:
    """Assert strictly zero hardcoded hex literals across all docs/ HTML/CSS/JS files."""
    hex_token_re = re.compile(r"#[0-9A-Fa-f]{6}\b")
    errors: list[str] = []

    for fname in ("index.html", "compare.html", "shared.css", "shared.js", "snippets.js", "theme-init.js"):
        p = DOCS_DIR / fname
        if not p.exists():
            errors.append(f"Missing docs/{fname}")
            continue
        found = hex_token_re.findall(p.read_text(encoding="utf-8"))
        if found:
            errors.append(f"docs/{fname} contains hardcoded hex literal(s): {sorted(set(found))}")

    if errors:
        print("DOCS ZERO-HARDCODING CHECK FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)


def verify_readme_sync(data: dict, audit: dict) -> None:
    """Verify README.md flavor table hexes, contrasts, lighting notes, and version stay in sync."""
    if not README_PATH.exists():
        print("ERROR: missing README.md", file=sys.stderr)
        sys.exit(1)
    readme = README_PATH.read_text(encoding="utf-8")
    errors: list[str] = []

    if "albedo-theme.vsix" not in readme:
        errors.append("README.md missing VS Code VSIX asset reference (albedo-theme.vsix)")
    if "albedo-windows-terminal.json" not in readme:
        errors.append("README.md missing Windows Terminal fragment asset reference (albedo-windows-terminal.json)")
    index_html = (DOCS_DIR / "index.html").read_text(encoding="utf-8")
    if "albedo-theme.vsix" not in index_html:
        errors.append("docs/index.html missing VS Code VSIX asset reference (albedo-theme.vsix)")
    if "albedo-windows-terminal.json" not in index_html:
        errors.append("docs/index.html missing Windows Terminal fragment asset reference (albedo-windows-terminal.json)")
    if not (DOCS_DIR / "og-image.png").exists():
        errors.append("Missing docs/og-image.png social preview card")

    for slug, fl in data["flavors"].items():
        n = fl["neutrals"]
        a = fl["accents"]
        aud = audit[slug]
        lighting = fl["copy"]["lighting"]
        expected_fragments = [
            f"| **`{slug}`** | {lighting} |",
            f"`{n['base']}` (`{fl['reflectance']:.2f}`)",
            f"`{a['amethyst']}` (`{aud['amethyst']['wcag']:.2f}:1`)",
            f"`{n['overlay2']}` (`{aud['overlay2']['wcag']:.2f}:1`)",
            f"`{n['text']}` (`{aud['text']['wcag']:.2f}:1`)",
        ]
        for frag in expected_fragments:
            if frag not in readme:
                errors.append(f"README.md out of sync for [{slug}]: missing {frag}")

    if errors:
        print("README SYNC CHECK FAILED:", file=sys.stderr)
        for err in errors:
            print(f"  - {err}", file=sys.stderr)
        sys.exit(1)


# ---------------------------------------------------------------------------
# Port Emitters
# ---------------------------------------------------------------------------

def emit_css(data: dict) -> str:
    lines = [
        "/* ==========================================================================",
        f" * nullsequitur/albedo v{data['version']} — Compiled CSS Custom Properties",
        " * Generated deterministically from palette/albedo.json (do not edit manually)",
        " * Strictly namespaced under --albedo-* to avoid colliding with host styles.",
        " * ========================================================================== */",
        "",
    ]

    for idx, (slug, fl) in enumerate(data["flavors"].items()):
        n = fl["neutrals"]
        a = fl["accents"]
        ansi = ansi_palette(fl)
        sel = selection_bg(fl)
        selector = f':root, [data-theme="{fl["id"]}"]' if idx == 0 else f'[data-theme="{fl["id"]}"]'
        shadow_base = n["bg0"] if fl["mode"] == "dark" else n["text"]
        shadow_alpha = 0.42 if fl["mode"] == "dark" else 0.12
        glow_alpha = 0.42 if fl["mode"] == "dark" else 0.22

        lines.append(f"{selector} {{")
        lines.append(f"  color-scheme: {fl['mode']};")
        lines.append("")
        lines.append("  /* 12 Albedo Neutrals */")
        for k, v in n.items():
            lines.append(f"  --albedo-{k}: {v};")
        lines.append("")
        lines.append("  /* 14 Albedo Accents */")
        for k, v in a.items():
            lines.append(f"  --albedo-{k}: {v};")
        lines.append(f"  --albedo-accent-fg: {fl['accentFg']};")
        lines.append(f"  --albedo-selection: {sel};")
        lines.append("")
        lines.append("  /* Elevation & Focus */")
        lines.append(f"  --albedo-glow: 0 0 10px {cm.hex_to_rgba(a['amethyst'], glow_alpha)};")
        lines.append(f"  --albedo-shadow: 0 10px 28px {cm.hex_to_rgba(shadow_base, shadow_alpha)};")
        lines.append("")
        lines.append("  /* Terminal ANSI 0-15 */")
        for i, col in enumerate(ansi):
            lines.append(f"  --albedo-ansi-{i}: {col};")
        lines.append("}")
        lines.append("")

    return "\n".join(lines)


def emit_textmate_theme(fl: dict) -> dict:
    """Emit a VS Code + Shiki v3 compatible TextMate JSON theme."""
    n = fl["neutrals"]
    a = fl["accents"]
    ansi = ansi_palette(fl)
    is_dark = fl["mode"] == "dark"
    sel = selection_bg(fl)
    t_alpha, l_alpha, _ = diff_alphas(is_dark)

    diff_add_bg = cm.hex_with_alpha(a["sage"], t_alpha)
    diff_del_bg = cm.hex_with_alpha(a["crimson"], t_alpha)
    diff_add_line = cm.hex_with_alpha(a["sage"], l_alpha)
    diff_del_line = cm.hex_with_alpha(a["crimson"], l_alpha)
    find_bg = cm.hex_with_alpha(a["gold"], 0.20)
    find_hl_bg = cm.hex_with_alpha(a["gold"], 0.12)
    word_hl = cm.hex_with_alpha(a["indigo"], 0.20 if is_dark else 0.16)
    sel_hl = cm.hex_with_alpha(a["amethyst"], 0.18 if is_dark else 0.14)

    return {
        "name": fl["id"],
        "displayName": f"Albedo {fl['label']}",
        "type": fl["mode"],
        "semanticHighlighting": True,
        "colors": {
            "focusBorder": a["amethyst"],
            "foreground": n["text"],
            "descriptionForeground": n["subtext0"],
            "errorForeground": a["crimson"],
            "selection.background": sel,
            "icon.foreground": n["subtext1"],
            "editor.background": n["base"],
            "editor.foreground": n["text"],
            "editorLineNumber.foreground": n["overlay1"],
            "editorLineNumber.activeForeground": a["indigo"],
            "editorCursor.foreground": a["rose"],
            "editor.selectionBackground": sel,
            "editor.inactiveSelectionBackground": n["surface1"],
            "editor.selectionHighlightBackground": sel_hl,
            "editor.wordHighlightBackground": word_hl,
            "editor.wordHighlightStrongBackground": sel_hl,
            "editor.lineHighlightBackground": n["surface0"],
            "editor.findMatchBackground": find_bg,
            "editor.findMatchBorder": a["gold"],
            "editor.findMatchHighlightBackground": find_hl_bg,
            "editorBracketMatch.background": sel_hl,
            "editorBracketMatch.border": a["gold"],
            "editorIndentGuide.background1": n["surface1"],
            "editorIndentGuide.activeBackground1": n["overlay0"],
            "editorBracketHighlight.foreground1": a["amethyst"],
            "editorBracketHighlight.foreground2": a["sapphire"],
            "editorBracketHighlight.foreground3": a["gold"],
            "editorBracketHighlight.foreground4": a["teal"],
            "editorBracketHighlight.foreground5": a["coral"],
            "editorBracketHighlight.foreground6": a["indigo"],
            "editorError.foreground": a["crimson"],
            "editorWarning.foreground": a["amber"],
            "editorInfo.foreground": a["teal"],
            "editorHint.foreground": a["indigo"],
            "editorGutter.addedBackground": a["sage"],
            "editorGutter.modifiedBackground": a["amber"],
            "editorGutter.deletedBackground": a["crimson"],
            "editorWidget.background": n["bg1"],
            "editorWidget.border": n["surface2"],
            "editorHoverWidget.background": n["bg1"],
            "editorHoverWidget.border": n["surface2"],
            "editorSuggestWidget.background": n["bg1"],
            "editorSuggestWidget.border": n["surface2"],
            "editorSuggestWidget.foreground": n["text"],
            "editorSuggestWidget.highlightForeground": a["amethyst"],
            "editorSuggestWidget.selectedBackground": n["surface1"],
            "breadcrumb.background": n["base"],
            "breadcrumb.foreground": n["subtext0"],
            "breadcrumb.focusForeground": n["text"],
            "breadcrumb.activeSelectionForeground": a["amethyst"],
            "peekView.border": a["amethyst"],
            "peekViewEditor.background": n["bg1"],
            "peekViewResult.background": n["bg0"],
            "peekViewTitle.background": n["bg0"],
            "menu.background": n["bg1"],
            "menu.foreground": n["text"],
            "menu.selectionBackground": n["surface1"],
            "menu.selectionForeground": n["text"],
            "menu.border": n["surface2"],
            "dropdown.background": n["surface0"],
            "dropdown.border": n["surface2"],
            "dropdown.foreground": n["text"],
            "notifications.background": n["bg1"],
            "notifications.foreground": n["text"],
            "notifications.border": n["surface2"],
            "commandCenter.background": n["surface0"],
            "commandCenter.foreground": n["text"],
            "commandCenter.border": n["surface2"],
            "editorGroupHeader.tabsBackground": n["bg0"],
            "tab.activeBackground": n["base"],
            "tab.activeForeground": n["text"],
            "tab.activeBorderTop": a["amethyst"],
            "tab.inactiveBackground": n["bg1"],
            "tab.inactiveForeground": n["subtext0"],
            "tab.border": n["bg0"],
            "sideBar.background": n["bg1"],
            "sideBar.foreground": n["subtext1"],
            "sideBar.border": n["surface2"],
            "sideBarSectionHeader.background": n["bg0"],
            "sideBarSectionHeader.foreground": n["subtext1"],
            "list.activeSelectionBackground": n["surface1"],
            "list.activeSelectionForeground": n["text"],
            "list.inactiveSelectionBackground": n["surface0"],
            "list.inactiveSelectionForeground": n["text"],
            "list.hoverBackground": n["surface0"],
            "list.highlightForeground": a["amethyst"],
            "activityBar.background": n["bg0"],
            "activityBar.foreground": a["amethyst"],
            "activityBar.inactiveForeground": n["overlay1"] if is_dark else n["subtext0"],
            "activityBarBadge.background": a["amethyst"],
            "activityBarBadge.foreground": fl["accentFg"],
            "badge.background": a["amethyst"],
            "badge.foreground": fl["accentFg"],
            "panel.background": n["bg1"],
            "panel.border": n["surface2"],
            "panelTitle.activeBorder": a["amethyst"],
            "panelTitle.activeForeground": n["text"],
            "panelTitle.inactiveForeground": n["subtext0"],
            "statusBar.background": n["bg0"],
            "statusBar.foreground": n["subtext1"],
            "statusBar.noFolderBackground": n["bg0"],
            "titleBar.activeBackground": n["bg0"],
            "titleBar.activeForeground": n["text"],
            "titleBar.inactiveBackground": n["bg0"],
            "titleBar.inactiveForeground": n["overlay2"] if is_dark else n["subtext0"],
            "button.background": a["amethyst"],
            "button.foreground": fl["accentFg"],
            "button.secondaryBackground": n["surface1"],
            "button.secondaryForeground": n["text"],
            "input.background": n["surface0"],
            "input.border": n["surface2"],
            "input.foreground": n["text"],
            "input.placeholderForeground": n["overlay2"],
            "scrollbarSlider.background": cm.hex_with_alpha(n["overlay0"], 0.35),
            "scrollbarSlider.hoverBackground": cm.hex_with_alpha(n["overlay1"], 0.55),
            "scrollbarSlider.activeBackground": cm.hex_with_alpha(a["amethyst"], 0.65),
            "diffEditor.insertedTextBackground": diff_add_bg,
            "diffEditor.removedTextBackground": diff_del_bg,
            "diffEditor.insertedLineBackground": diff_add_line,
            "diffEditor.removedLineBackground": diff_del_line,
            "gitDecoration.addedResourceForeground": a["sage"],
            "gitDecoration.modifiedResourceForeground": a["amber"],
            "gitDecoration.deletedResourceForeground": a["crimson"],
            "gitDecoration.untrackedResourceForeground": a["teal"],
            "gitDecoration.ignoredResourceForeground": n["overlay1"],
            "terminal.background": n["base"],
            "terminal.foreground": n["text"],
            "terminalCursor.foreground": a["rose"],
            "terminal.ansiBlack": ansi[0],
            "terminal.ansiRed": ansi[1],
            "terminal.ansiGreen": ansi[2],
            "terminal.ansiYellow": ansi[3],
            "terminal.ansiBlue": ansi[4],
            "terminal.ansiMagenta": ansi[5],
            "terminal.ansiCyan": ansi[6],
            "terminal.ansiWhite": ansi[7],
            "terminal.ansiBrightBlack": ansi[8],
            "terminal.ansiBrightRed": ansi[9],
            "terminal.ansiBrightGreen": ansi[10],
            "terminal.ansiBrightYellow": ansi[11],
            "terminal.ansiBrightBlue": ansi[12],
            "terminal.ansiBrightMagenta": ansi[13],
            "terminal.ansiBrightCyan": ansi[14],
            "terminal.ansiBrightWhite": ansi[15],
        },
        "semanticTokenColors": {
            "comment": {"foreground": n["overlay2"], "italic": True},
            "keyword": a["amethyst"],
            "operator": n["subtext0"],
            "function": a["gold"],
            "method": a["gold"],
            "type": a["teal"],
            "class": a["teal"],
            "interface": a["teal"],
            "enum": a["teal"],
            "struct": a["teal"],
            "typeParameter": a["teal"],
            "enumMember": a["amber"],
            "namespace": a["teal"],
            "macro": a["violet"],
            "decorator": a["violet"],
            "property": a["sapphire"],
            "parameter": {"foreground": a["maroon"], "italic": True},
            "selfKeyword": {"foreground": a["rose"], "italic": True},
            "selfParameter": {"foreground": a["rose"], "italic": True},
            "variable": n["text"],
            "variable.defaultLibrary": {"foreground": a["rose"], "italic": True},
            "variable.readonly": a["amber"],
            "number": a["amber"],
            "string": a["sage"],
            "regexp": a["copper"],
        },
        "tokenColors": [
            {
                "name": "Comments",
                "scope": ["comment", "punctuation.definition.comment"],
                "settings": {"foreground": n["overlay2"], "fontStyle": "italic"},
            },
            {
                "name": "Keywords & Storage",
                "scope": [
                    "keyword",
                    "storage.type",
                    "storage.modifier",
                    "keyword.control",
                    "keyword.operator.new",
                    "keyword.operator.logical.python",
                    "keyword.operator.expression",
                    "keyword.operator.wordlike",
                ],
                "settings": {"foreground": a["amethyst"]},
            },
            {
                "name": "Operators & Punctuation",
                "scope": [
                    "keyword.operator",
                    "punctuation.separator",
                    "punctuation.accessor",
                    "punctuation.terminator",
                    "punctuation.section.brackets",
                    "punctuation.section.parens",
                    "punctuation.section.braces",
                ],
                "settings": {"foreground": n["subtext0"]},
            },
            {
                "name": "Functions & Methods",
                "scope": [
                    "entity.name.function",
                    "support.function",
                    "variable.function",
                ],
                "settings": {"foreground": a["gold"]},
            },
            {
                "name": "Types, Classes & Interfaces",
                "scope": [
                    "entity.name.type",
                    "entity.name.class",
                    "support.type",
                    "support.class",
                    "entity.other.inherited-class",
                    "storage.type.primitive",
                    "storage.type.built-in.primitive",
                ],
                "settings": {"foreground": a["teal"]},
            },
            {
                "name": "Decorators, Macros, Preprocessor & Lifetimes",
                "scope": [
                    "meta.decorator",
                    "entity.name.function.decorator",
                    "entity.name.function.macro",
                    "support.function.macro",
                    "keyword.control.directive",
                    "meta.preprocessor",
                    "meta.attribute.rust",
                    "storage.modifier.lifetime.rust",
                    "entity.name.type.lifetime.rust",
                ],
                "settings": {"foreground": a["violet"]},
            },
            {
                "name": "HTML / JSX Tags",
                "scope": ["entity.name.tag"],
                "settings": {"foreground": a["amethyst"]},
            },
            {
                "name": "CSS Selectors & Classes",
                "scope": ["entity.other.attribute-name.class.css", "entity.other.attribute-name.id.css"],
                "settings": {"foreground": a["teal"]},
            },
            {
                "name": "Strings",
                "scope": ["string", "string.quoted", "string.template"],
                "settings": {"foreground": a["sage"]},
            },
            {
                "name": "String Escapes, Interpolation & Regex",
                "scope": [
                    "constant.character.escape",
                    "string.regexp",
                    "punctuation.section.embedded",
                    "punctuation.definition.template-expression",
                ],
                "settings": {"foreground": a["copper"]},
            },
            {
                "name": "Numbers, Constants & Booleans",
                "scope": [
                    "constant.numeric",
                    "constant.language",
                    "support.constant",
                    "variable.other.constant",
                ],
                "settings": {"foreground": a["amber"]},
            },
            {
                "name": "Parameters",
                "scope": ["variable.parameter"],
                "settings": {"foreground": a["maroon"], "fontStyle": "italic"},
            },
            {
                "name": "Self / Language Receivers",
                "scope": ["variable.language"],
                "settings": {"foreground": a["rose"], "fontStyle": "italic"},
            },
            {
                "name": "Properties, Attributes & JSON Keys",
                "scope": [
                    "support.type.property-name.json",
                    "variable.other.property",
                    "meta.attribute.python",
                    "meta.object-literal.key",
                    "entity.other.attribute-name",
                ],
                "settings": {"foreground": a["sapphire"]},
            },
            {
                "name": "Markdown Headings",
                "scope": ["markup.heading", "entity.name.section"],
                "settings": {"foreground": a["amethyst"], "fontStyle": "bold"},
            },
            {
                "name": "Markdown Bold",
                "scope": ["markup.bold"],
                "settings": {"foreground": n["text"], "fontStyle": "bold"},
            },
            {
                "name": "Markdown Italic",
                "scope": ["markup.italic"],
                "settings": {"foreground": a["maroon"], "fontStyle": "italic"},
            },
            {
                "name": "Markdown Inline Code",
                "scope": ["markup.inline.raw", "markup.fenced_code.block"],
                "settings": {"foreground": a["teal"]},
            },
            {
                "name": "Markdown Quotes & Units",
                "scope": ["markup.quote", "keyword.other.unit"],
                "settings": {"foreground": a["copper"]},
            },
            {
                "name": "Markdown Links",
                "scope": ["markup.underline.link", "string.other.link"],
                "settings": {"foreground": a["indigo"]},
            },
            {
                "name": "Invalid, Exceptions & Errors",
                "scope": [
                    "invalid",
                    "invalid.illegal",
                    "markup.deleted",
                    "support.type.exception",
                    "support.class.error",
                ],
                "settings": {"foreground": a["crimson"]},
            },
            {
                "name": "Diff Inserted",
                "scope": ["markup.inserted"],
                "settings": {"foreground": a["sage"]},
            },
            {
                "name": "Diff Changed & Hunk Range",
                "scope": ["markup.changed", "meta.diff.range"],
                "settings": {"foreground": a["amber"]},
            },
            {
                "name": "Diff Header",
                "scope": ["meta.diff.header"],
                "settings": {"foreground": n["text"], "fontStyle": "bold"},
            },
            {
                "name": "Diff Index",
                "scope": ["meta.diff.index"],
                "settings": {"foreground": n["overlay2"]},
            },
        ],
    }


def emit_ghostty(fl: dict) -> str:
    n = fl["neutrals"]
    a = fl["accents"]
    ansi = ansi_palette(fl)
    sel = selection_bg(fl)
    is_dark = fl["mode"] == "dark"
    match_fg = "gold" if is_dark else "amethyst"
    inactive_fg = "overlay1" if is_dark else "subtext0"
    lines = [
        f"# nullsequitur/albedo — {fl['label']} ({fl['mode']})",
        f"background = {n['base']}",
        f"foreground = {n['text']}",
        f"cursor-color = {a['rose']}",
        f"cursor-text = {n['base']}",
        f"selection-background = {sel}",
        f"selection-foreground = {n['text']}",
        "",
    ]
    for i, col in enumerate(ansi):
        lines.append(f"palette = {i}={col}")
    lines.append("")
    return "\n".join(lines)


def emit_wezterm(fl: dict, data: dict) -> str:
    n = fl["neutrals"]
    a = fl["accents"]
    ansi = ansi_palette(fl)
    sel = selection_bg(fl)
    return f"""# nullsequitur/albedo — {fl['label']} ({fl['mode']})
[metadata]
name = "Albedo {fl['label']}"
author = "{data['author']}"
origin_url = "{data['repository']}"

[colors]
foreground = "{n['text']}"
background = "{n['base']}"
cursor_bg = "{a['rose']}"
cursor_fg = "{n['base']}"
cursor_border = "{a['rose']}"
selection_fg = "{n['text']}"
selection_bg = "{sel}"
scrollbar_thumb = "{n['surface2']}"
split = "{n['surface2']}"

ansi = {json.dumps(ansi[:8])}
brights = {json.dumps(ansi[8:])}

[colors.tab_bar]
background = "{n['bg0']}"

[colors.tab_bar.active_tab]
bg_color = "{n['base']}"
fg_color = "{n['text']}"
intensity = "Bold"

[colors.tab_bar.inactive_tab]
bg_color = "{n['bg1']}"
fg_color = "{n['subtext0']}"

[colors.tab_bar.inactive_tab_hover]
bg_color = "{n['surface0']}"
fg_color = "{n['text']}"

[colors.tab_bar.new_tab]
bg_color = "{n['bg0']}"
fg_color = "{n['subtext0']}"

[colors.tab_bar.new_tab_hover]
bg_color = "{n['surface0']}"
fg_color = "{a['amethyst']}"
"""


def emit_alacritty(fl: dict) -> str:
    n = fl["neutrals"]
    a = fl["accents"]
    ansi = ansi_palette(fl)
    sel = selection_bg(fl)
    return f"""# nullsequitur/albedo — {fl['label']} ({fl['mode']})
[colors.primary]
background = "{n['base']}"
foreground = "{n['text']}"

[colors.cursor]
text = "{n['base']}"
cursor = "{a['rose']}"

[colors.selection]
text = "{n['text']}"
background = "{sel}"

[colors.normal]
black = "{ansi[0]}"
red = "{ansi[1]}"
green = "{ansi[2]}"
yellow = "{ansi[3]}"
blue = "{ansi[4]}"
magenta = "{ansi[5]}"
cyan = "{ansi[6]}"
white = "{ansi[7]}"

[colors.bright]
black = "{ansi[8]}"
red = "{ansi[9]}"
green = "{ansi[10]}"
yellow = "{ansi[11]}"
blue = "{ansi[12]}"
magenta = "{ansi[13]}"
cyan = "{ansi[14]}"
white = "{ansi[15]}"
"""


def emit_kitty(fl: dict) -> str:
    n = fl["neutrals"]
    a = fl["accents"]
    ansi = ansi_palette(fl)
    sel = selection_bg(fl)
    is_dark = fl["mode"] == "dark"
    match_fg = "gold" if is_dark else "amethyst"
    inactive_fg = "overlay1" if is_dark else "subtext0"
    lines = [
        f"# nullsequitur/albedo — {fl['label']} ({fl['mode']})",
        f"foreground {n['text']}",
        f"background {n['base']}",
        f"selection_foreground {n['text']}",
        f"selection_background {sel}",
        "",
        f"cursor {a['rose']}",
        f"cursor_text_color {n['base']}",
        f"url_color {a['indigo']}",
        "",
        f"active_border_color {a['amethyst']}",
        f"inactive_border_color {n['surface2']}",
        f"bell_border_color {a['amber']}",
        "",
        f"tab_bar_background {n['bg0']}",
        f"active_tab_foreground {fl['accentFg']}",
        f"active_tab_background {a['amethyst']}",
        f"inactive_tab_foreground {n['subtext0']}",
        f"inactive_tab_background {n['bg1']}",
        "",
    ]
    for i, col in enumerate(ansi):
        lines.append(f"color{i} {col}")
    lines.append("")
    return "\n".join(lines)


def emit_tmux(fl: dict) -> str:
    n = fl["neutrals"]
    a = fl["accents"]
    sel = selection_bg(fl)
    return "\n".join([
        f"# nullsequitur/albedo — {fl['label']} ({fl['mode']})",
        f'set -g status-style "bg={n["bg0"]},fg={n["subtext1"]}"',
        f'set -g pane-border-style "fg={n["surface2"]}"',
        f'set -g pane-active-border-style "fg={a["amethyst"]}"',
        f'set -g message-style "bg={n["surface0"]},fg={n["text"]}"',
        f'set -g message-command-style "bg={n["surface0"]},fg={a["amethyst"]}"',
        f'set -g mode-style "bg={sel},fg={n["text"]}"',
        f'set -g window-status-style "bg={n["bg0"]},fg={n["subtext0"]}"',
        f'set -g window-status-current-style "bg={n["base"]},fg={a["amethyst"]},bold"',
        f'set -g window-status-activity-style "bg={n["bg0"]},fg={a["amber"]}"',
        f'set -g clock-mode-colour "{a["amethyst"]}"',
        "",
    ])


def emit_windows_terminal(data: dict) -> dict:
    schemes = []
    for fl in data["flavors"].values():
        n = fl["neutrals"]
        a = fl["accents"]
        ansi = ansi_palette(fl)
        schemes.append({
            "name": f"Albedo {fl['label']}",
            "background": n["base"],
            "foreground": n["text"],
            "cursorColor": a["rose"],
            "selectionBackground": selection_bg(fl),
            "black": ansi[0],
            "red": ansi[1],
            "green": ansi[2],
            "yellow": ansi[3],
            "blue": ansi[4],
            "purple": ansi[5],
            "cyan": ansi[6],
            "white": ansi[7],
            "brightBlack": ansi[8],
            "brightRed": ansi[9],
            "brightGreen": ansi[10],
            "brightYellow": ansi[11],
            "brightBlue": ansi[12],
            "brightPurple": ansi[13],
            "brightCyan": ansi[14],
            "brightWhite": ansi[15],
        })
    return {"schemes": schemes}


def emit_zed_theme(data: dict) -> dict:
    """Emit an official Zed v0.2.0 theme family JSON covering all 4 Albedo flavors."""
    themes = []
    for fl in data["flavors"].values():
        n = fl["neutrals"]
        a = fl["accents"]
        ansi = ansi_palette(fl)
        is_dark = fl["mode"] == "dark"
        t_alpha, _, _ = diff_alphas(is_dark)

        themes.append({
            "name": f"Albedo {fl['label']}",
            "appearance": fl["mode"],
            "style": {
                "border": n["surface2"],
                "border.variant": n["surface1"],
                "border.focused": a["amethyst"],
                "border.selected": a["amethyst"],
                "border.transparent": "#00000000",
                "border.disabled": n["surface1"],
                "elevated_surface.background": n["bg1"],
                "surface.background": n["bg1"],
                "background": n["bg0"],
                "element.background": n["surface0"],
                "element.hover": n["surface1"],
                "element.active": n["surface2"],
                "element.selected": n["surface1"],
                "element.disabled": n["bg1"],
                "ghost_element.background": "#00000000",
                "ghost_element.hover": n["surface0"],
                "ghost_element.active": n["surface1"],
                "ghost_element.selected": n["surface1"],
                "text": n["text"],
                "text.muted": n["subtext0"],
                "text.placeholder": n["overlay2"],
                "text.disabled": n["overlay1"],
                "text.accent": a["amethyst"],
                "icon": n["subtext1"],
                "icon.muted": n["subtext0"],
                "icon.disabled": n["overlay1"],
                "icon.placeholder": n["overlay2"],
                "icon.accent": a["amethyst"],
                "status_bar.background": n["bg0"],
                "title_bar.background": n["bg0"],
                "toolbar.background": n["base"],
                "tab_bar.background": n["bg0"],
                "tab.inactive_background": n["bg1"],
                "tab.active_background": n["base"],
                "search.match_background": cm.hex_with_alpha(a["gold"], 0.20),
                "panel.background": n["bg1"],
                "panel.focused_border": a["amethyst"],
                "pane.focused_border": a["amethyst"],
                "scrollbar.thumb.background": cm.hex_with_alpha(n["overlay0"], 0.45),
                "scrollbar.thumb.hover_background": cm.hex_with_alpha(n["overlay1"], 0.65),
                "scrollbar.track.background": "#00000000",
                "editor.foreground": n["text"],
                "editor.background": n["base"],
                "editor.gutter.background": n["base"],
                "editor.subheader.background": n["bg1"],
                "editor.active_line.background": n["surface0"],
                "editor.highlighted_line.background": n["surface0"],
                "editor.line_number": n["overlay1"],
                "editor.active_line_number": a["indigo"],
                "editor.invisible": n["surface2"],
                "editor.wrap_guide": n["surface1"],
                "editor.active_wrap_guide": n["overlay0"],
                "editor.document_highlight.read_background": cm.hex_with_alpha(a["indigo"], 0.18),
                "editor.document_highlight.write_background": cm.hex_with_alpha(a["amethyst"], 0.22),
                "terminal.background": n["base"],
                "terminal.foreground": n["text"],
                "terminal.bright_foreground": n["text"],
                "terminal.dim_foreground": n["subtext0"],
                "terminal.ansi.black": ansi[0],
                "terminal.ansi.red": ansi[1],
                "terminal.ansi.green": ansi[2],
                "terminal.ansi.yellow": ansi[3],
                "terminal.ansi.blue": ansi[4],
                "terminal.ansi.magenta": ansi[5],
                "terminal.ansi.cyan": ansi[6],
                "terminal.ansi.white": ansi[7],
                "terminal.ansi.bright_black": ansi[8],
                "terminal.ansi.bright_red": ansi[9],
                "terminal.ansi.bright_green": ansi[10],
                "terminal.ansi.bright_yellow": ansi[11],
                "terminal.ansi.bright_blue": ansi[12],
                "terminal.ansi.bright_magenta": ansi[13],
                "terminal.ansi.bright_cyan": ansi[14],
                "terminal.ansi.bright_white": ansi[15],
                "link_text.hover": a["indigo"],
                "conflict": a["amber"],
                "conflict.background": cm.hex_with_alpha(a["amber"], t_alpha),
                "created": a["sage"],
                "created.background": cm.hex_with_alpha(a["sage"], t_alpha),
                "deleted": a["crimson"],
                "deleted.background": cm.hex_with_alpha(a["crimson"], t_alpha),
                "error": a["crimson"],
                "error.background": cm.hex_with_alpha(a["crimson"], t_alpha),
                "error.border": a["crimson"],
                "warning": a["amber"],
                "warning.background": cm.hex_with_alpha(a["amber"], t_alpha),
                "warning.border": a["amber"],
                "info": a["teal"],
                "info.background": cm.hex_with_alpha(a["teal"], t_alpha),
                "info.border": a["teal"],
                "hint": a["indigo"],
                "hint.background": cm.hex_with_alpha(a["indigo"], t_alpha),
                "hint.border": a["indigo"],
                "modified": a["amber"],
                "modified.background": cm.hex_with_alpha(a["amber"], t_alpha),
                "accents": [
                    a["amethyst"],
                    a["sapphire"],
                    a["gold"],
                    a["teal"],
                    a["coral"],
                    a["indigo"],
                ],
                "players": [
                    {
                        "cursor": a["rose"],
                        "background": a["rose"],
                        "selection": cm.hex_with_alpha(a["amethyst"], 0.22 if is_dark else 0.16),
                    }
                ],
                "syntax": {
                    "attribute": {"color": a["violet"]},
                    "boolean": {"color": a["amber"]},
                    "comment": {"color": n["overlay2"], "font_style": "italic"},
                    "comment.doc": {"color": n["overlay2"], "font_style": "italic"},
                    "constant": {"color": a["amber"]},
                    "constructor": {"color": a["teal"]},
                    "embedded": {"color": a["copper"]},
                    "emphasis": {"color": a["maroon"], "font_style": "italic"},
                    "emphasis.strong": {"color": n["text"], "font_weight": 700},
                    "enum": {"color": a["teal"]},
                    "function": {"color": a["gold"]},
                    "function.macro": {"color": a["violet"]},
                    "hint": {"color": a["indigo"]},
                    "keyword": {"color": a["amethyst"]},
                    "label": {"color": a["violet"]},
                    "link_text": {"color": a["indigo"]},
                    "link_uri": {"color": a["indigo"]},
                    "number": {"color": a["amber"]},
                    "operator": {"color": n["subtext0"]},
                    "preproc": {"color": a["violet"]},
                    "property": {"color": a["sapphire"]},
                    "punctuation": {"color": n["subtext0"]},
                    "punctuation.bracket": {"color": n["subtext0"]},
                    "punctuation.delimiter": {"color": n["subtext0"]},
                    "punctuation.list_marker": {"color": a["amethyst"]},
                    "punctuation.special": {"color": a["copper"]},
                    "string": {"color": a["sage"]},
                    "string.escape": {"color": a["copper"]},
                    "string.regex": {"color": a["copper"]},
                    "string.special": {"color": a["copper"]},
                    "tag": {"color": a["amethyst"]},
                    "text.literal": {"color": a["teal"]},
                    "title": {"color": a["amethyst"], "font_weight": 700},
                    "type": {"color": a["teal"]},
                    "variable": {"color": n["text"]},
                    "variable.parameter": {"color": a["maroon"], "font_style": "italic"},
                    "variable.special": {"color": a["rose"], "font_style": "italic"},
                },
            },
        })

    return {
        "$schema": "https://zed.dev/schema/themes/v0.2.0.json",
        "name": "Albedo",
        "author": data["author"],
        "themes": themes,
    }


def emit_helix(fl: dict) -> str:
    n = fl["neutrals"]
    a = fl["accents"]
    sel = selection_bg(fl)
    is_dark = fl["mode"] == "dark"
    match_fg = "gold" if is_dark else "amethyst"
    inactive_fg = "overlay1" if is_dark else "subtext0"
    lines = [
        f"# nullsequitur/albedo — {fl['label']} ({fl['mode']})",
        "",
        '"attribute" = "violet"',
        '"comment" = { fg = "overlay2", modifiers = ["italic"] }',
        '"constant" = "amber"',
        '"constant.builtin" = "amber"',
        '"constant.character.escape" = "copper"',
        '"constant.numeric" = "amber"',
        '"constructor" = "teal"',
        '"function" = "gold"',
        '"function.builtin" = "gold"',
        '"function.macro" = "violet"',
        '"function.method" = "gold"',
        '"keyword" = "amethyst"',
        '"keyword.directive" = "violet"',
        '"label" = "violet"',
        '"namespace" = "teal"',
        '"operator" = "subtext0"',
        '"punctuation" = "subtext0"',
        '"punctuation.special" = "copper"',
        '"special" = "copper"',
        '"string" = "sage"',
        '"string.regexp" = "copper"',
        '"tag" = "amethyst"',
        '"type" = "teal"',
        '"type.builtin" = "teal"',
        '"variable" = "text"',
        '"variable.builtin" = { fg = "rose", modifiers = ["italic"] }',
        '"variable.other.member" = "sapphire"',
        '"variable.parameter" = { fg = "maroon", modifiers = ["italic"] }',
        "",
        '"markup.heading" = { fg = "amethyst", modifiers = ["bold"] }',
        '"markup.bold" = { fg = "text", modifiers = ["bold"] }',
        '"markup.italic" = { fg = "maroon", modifiers = ["italic"] }',
        '"markup.link.text" = "indigo"',
        '"markup.link.url" = { fg = "indigo", underline = { style = "line" } }',
        '"markup.list" = "amethyst"',
        '"markup.quote" = { fg = "copper", modifiers = ["italic"] }',
        '"markup.raw" = "teal"',
        "",
        '"diff.plus" = "sage"',
        '"diff.delta" = "amber"',
        '"diff.minus" = "crimson"',
        "",
        '"diagnostic.error" = { underline = { color = "crimson", style = "curl" } }',
        '"diagnostic.warning" = { underline = { color = "amber", style = "curl" } }',
        '"diagnostic.info" = { underline = { color = "teal", style = "curl" } }',
        '"diagnostic.hint" = { underline = { color = "indigo", style = "curl" } }',
        '"error" = "crimson"',
        '"warning" = "amber"',
        '"info" = "teal"',
        '"hint" = "indigo"',
        "",
        '"ui.background" = { bg = "base" }',
        '"ui.text" = "text"',
        '"ui.text.focus" = { fg = "text", bg = "surface1", modifiers = ["bold"] }',
        '"ui.cursor" = { fg = "base", bg = "rose" }',
        f'"ui.cursor.match" = {{ fg = "{match_fg}", bg = "surface1", modifiers = ["bold"] }}',
        '"ui.cursorline.primary" = { bg = "surface0" }',
        '"ui.linenr" = "overlay1"',
        '"ui.linenr.selected" = { fg = "indigo", modifiers = ["bold"] }',
        '"ui.selection" = { bg = "selection" }',
        '"ui.selection.primary" = { bg = "selection" }',
        '"ui.statusline" = { fg = "subtext1", bg = "bg0" }',
        f'"ui.statusline.inactive" = {{ fg = "{inactive_fg}", bg = "bg0" }}',
        '"ui.statusline.normal" = { fg = "accent_fg", bg = "amethyst", modifiers = ["bold"] }',
        '"ui.statusline.insert" = { fg = "accent_fg", bg = "sage", modifiers = ["bold"] }',
        '"ui.statusline.select" = { fg = "accent_fg", bg = "gold", modifiers = ["bold"] }',
        '"ui.popup" = { fg = "text", bg = "bg1" }',
        '"ui.window" = "surface2"',
        '"ui.menu" = { fg = "subtext1", bg = "bg1" }',
        '"ui.menu.selected" = { fg = "text", bg = "surface1", modifiers = ["bold"] }',
        '"ui.virtual.inlay-hint" = { fg = "overlay2", modifiers = ["italic"] }',
        '"ui.virtual.whitespace" = "surface2"',
        "",
        "[palette]",
    ]
    for k, v in n.items():
        lines.append(f'{k} = "{v}"')
    for k, v in a.items():
        lines.append(f'{k} = "{v}"')
    lines.append(f'accent_fg = "{fl["accentFg"]}"')
    lines.append(f'selection = "{sel}"')
    lines.append("")
    return "\n".join(lines)


def emit_chrome_theme(fl: dict, version: str) -> dict:
    n = fl["neutrals"]
    a = fl["accents"]
    rgb = lambda hx: list(cm.hex_to_rgb(hx))
    return {
        "manifest_version": 3,
        "version": version,
        "name": f"Albedo {fl['label']}",
        "description": fl["summary"],
        "theme": {
            "colors": {
                "frame": rgb(n["bg0"]),
                "frame_inactive": rgb(n["bg1"]),
                "toolbar": rgb(n["base"]),
                "tab_text": rgb(n["text"]),
                "tab_background_text": rgb(n["subtext0"]),
                "bookmark_text": rgb(n["subtext1"]),
                "ntp_background": rgb(n["base"]),
                "ntp_text": rgb(n["text"]),
                "ntp_link": rgb(a["indigo"]),
                "omnibox_background": rgb(n["surface0"]),
                "omnibox_text": rgb(n["text"]),
                "toolbar_button_icon": rgb(n["subtext1"]),
            }
        },
    }


def emit_firefox_theme(fl: dict, slug: str, version: str) -> dict:
    n = fl["neutrals"]
    a = fl["accents"]
    sel = selection_bg(fl)
    return {
        "manifest_version": 2,
        "version": version,
        "name": f"Albedo {fl['label']}",
        "description": fl["summary"],
        "browser_specific_settings": {
            "gecko": {
                "id": f"albedo-{slug}@nullsequitur.com",
                "strict_min_version": "70.0",
            }
        },
        "theme": {
            "colors": {
                "frame": n["bg0"],
                "frame_inactive": n["bg1"],
                "toolbar": n["base"],
                "toolbar_text": n["subtext1"],
                "tab_text": n["text"],
                "tab_background_text": n["subtext0"],
                "tab_line": a["amethyst"],
                "tab_selected": n["base"],
                "toolbar_field": n["surface0"],
                "toolbar_field_text": n["text"],
                "toolbar_field_border": n["surface2"],
                "toolbar_field_border_focus": a["amethyst"],
                "toolbar_field_highlight": sel,
                "toolbar_field_highlight_text": n["text"],
                "toolbar_top_separator": n["surface2"],
                "toolbar_bottom_separator": n["surface2"],
                "bookmark_text": n["subtext1"],
                "icons": n["subtext1"],
                "icons_attention": a["amethyst"],
                "popup": n["bg1"],
                "popup_text": n["text"],
                "popup_border": n["surface2"],
                "popup_highlight": n["surface1"],
                "popup_highlight_text": n["text"],
                "sidebar": n["bg1"],
                "sidebar_text": n["subtext1"],
                "sidebar_border": n["surface2"],
                "sidebar_highlight": n["surface1"],
                "sidebar_highlight_text": n["text"],
                "ntp_background": n["base"],
                "ntp_card_background": n["surface0"],
                "ntp_text": n["text"],
            }
        },
    }


def emit_nvim_init(data: dict) -> str:
    flavor_blocks = []
    for slug, fl in data["flavors"].items():
        n = fl["neutrals"]
        a = fl["accents"]
        ansi = ansi_palette(fl)
        is_dark = fl["mode"] == "dark"
        t_alpha, _, e_alpha = diff_alphas(is_dark)
        merged = {
            **n,
            **a,
            "mode": fl["mode"],
            "accent_fg": fl["accentFg"],
            "selection": selection_bg(fl),
            "diff_add_bg": cm.blend_hex(a["sage"], n["base"], t_alpha),
            "diff_change_bg": cm.blend_hex(a["amber"], n["base"], t_alpha),
            "diff_delete_bg": cm.blend_hex(a["crimson"], n["base"], t_alpha),
            "diff_text_bg": cm.blend_hex(a["sapphire"], n["base"], e_alpha),
        }
        entries = ",\n    ".join(f'{k} = "{v}"' for k, v in merged.items())
        ansi_lua = ", ".join(f'"{c}"' for c in ansi)
        flavor_blocks.append(f"  {slug} = {{\n    {entries},\n    ansi = {{ {ansi_lua} }},\n  }}")
    palettes_lua = ",\n".join(flavor_blocks)

    return f"""-- nullsequitur/albedo — Generated Neovim colorscheme module
local M = {{}}

M.config = {{
  flavor = "umbra",
  transparent = false,
  italics = true,
  on_highlights = nil,
}}

M.palettes = {{
{palettes_lua}
}}

function M.setup(opts)
  M.config = vim.tbl_deep_extend("force", M.config, opts or {{}})
end

function M.load(flavor)
  flavor = flavor or M.config.flavor or "umbra"
  local c = M.palettes[flavor]
  if not c then
    vim.notify("albedo: unknown flavor '" .. tostring(flavor) .. "'", vim.log.levels.ERROR)
    return
  end

  vim.cmd("highlight clear")
  if vim.fn.exists("syntax_on") == 1 then
    vim.cmd("syntax reset")
  end
  vim.o.termguicolors = true
  vim.o.background = c.mode
  vim.g.colors_name = "albedo-" .. flavor

  for i = 1, 16 do
    vim.g["terminal_color_" .. (i - 1)] = c.ansi[i]
  end

  local bg = M.config.transparent and "NONE" or c.base
  local italic = M.config.italics

  local groups = {{
    -- Core UI
    Normal = {{ fg = c.text, bg = bg }},
    NormalNC = {{ fg = c.subtext1, bg = bg }},
    NormalFloat = {{ fg = c.text, bg = c.bg1 }},
    FloatBorder = {{ fg = c.surface2, bg = c.bg1 }},
    FloatTitle = {{ fg = c.amethyst, bg = c.bg1, bold = true }},
    SignColumn = {{ fg = c.overlay1, bg = bg }},
    FoldColumn = {{ fg = c.overlay1, bg = bg }},
    Folded = {{ fg = c.subtext0, bg = c.surface0 }},
    ColorColumn = {{ bg = c.surface0 }},
    Cursor = {{ fg = c.base, bg = c.rose }},
    TermCursor = {{ fg = c.base, bg = c.rose }},
    CursorLine = {{ bg = c.surface0 }},
    CursorColumn = {{ bg = c.surface0 }},
    CursorLineNr = {{ fg = c.indigo, bold = true }},
    LineNr = {{ fg = c.overlay1 }},
    NonText = {{ fg = c.overlay0 }},
    Whitespace = {{ fg = c.surface2 }},
    Conceal = {{ fg = c.overlay1 }},
    EndOfBuffer = {{ fg = c.surface1 }},
    Visual = {{ bg = c.selection }},
    VisualNOS = {{ bg = c.surface1 }},
    MatchParen = {{ fg = (c.mode == "dark" and c.gold or c.amethyst), bg = c.surface1, bold = true }},
    Search = {{ fg = c.accent_fg, bg = c.gold }},
    CurSearch = {{ fg = c.accent_fg, bg = c.amethyst, bold = true }},
    IncSearch = {{ fg = c.accent_fg, bg = c.amethyst }},
    Substitute = {{ fg = c.accent_fg, bg = c.coral }},
    QuickFixLine = {{ bg = c.surface1, bold = true }},
    Title = {{ fg = c.amethyst, bold = true }},
    Directory = {{ fg = c.sapphire }},
    ErrorMsg = {{ fg = c.crimson, bold = true }},
    WarningMsg = {{ fg = c.amber, bold = true }},
    MoreMsg = {{ fg = c.teal }},
    Question = {{ fg = c.indigo }},
    WinSeparator = {{ fg = c.surface2 }},
    WinBar = {{ fg = c.subtext1, bg = bg }},
    WinBarNC = {{ fg = c.overlay1, bg = bg }},
    StatusLine = {{ fg = c.subtext1, bg = c.bg0 }},
    StatusLineNC = {{ fg = (c.mode == "dark" and c.overlay1 or c.subtext0), bg = c.bg0 }},
    TabLine = {{ fg = c.subtext0, bg = c.bg1 }},
    TabLineSel = {{ fg = c.text, bg = c.base, bold = true }},
    TabLineFill = {{ bg = c.bg0 }},
    Pmenu = {{ fg = c.subtext1, bg = c.bg1 }},
    PmenuSel = {{ fg = c.text, bg = c.surface1, bold = true }},
    PmenuSbar = {{ bg = c.surface0 }},
    PmenuThumb = {{ bg = c.overlay0 }},
    LspInlayHint = {{ fg = c.overlay2, bg = c.surface0, italic = italic }},

    -- Spelling
    SpellBad = {{ undercurl = true, sp = c.crimson }},
    SpellCap = {{ undercurl = true, sp = c.amber }},
    SpellLocal = {{ undercurl = true, sp = c.teal }},
    SpellRare = {{ undercurl = true, sp = c.indigo }},

    -- Standard Syntax
    Comment = {{ fg = c.overlay2, italic = italic }},
    Keyword = {{ fg = c.amethyst }},
    Statement = {{ fg = c.amethyst }},
    Conditional = {{ fg = c.amethyst }},
    Repeat = {{ fg = c.amethyst }},
    Exception = {{ fg = c.amethyst }},
    Operator = {{ fg = c.subtext0 }},
    Delimiter = {{ fg = c.subtext0 }},
    Function = {{ fg = c.gold }},
    Type = {{ fg = c.teal }},
    String = {{ fg = c.sage }},
    Character = {{ fg = c.sage }},
    Number = {{ fg = c.amber }},
    Boolean = {{ fg = c.amber }},
    Constant = {{ fg = c.amber }},
    Identifier = {{ fg = c.text }},
    Special = {{ fg = c.copper }},
    PreProc = {{ fg = c.violet }},
    Error = {{ fg = c.crimson }},
    Todo = {{ fg = c.accent_fg, bg = c.amber, bold = true }},

    -- Treesitter
    ["@comment"] = {{ link = "Comment" }},
    ["@keyword"] = {{ fg = c.amethyst }},
    ["@keyword.function"] = {{ fg = c.amethyst }},
    ["@keyword.operator"] = {{ fg = c.amethyst }},
    ["@keyword.import"] = {{ fg = c.amethyst }},
    ["@keyword.return"] = {{ fg = c.amethyst }},
    ["@keyword.exception"] = {{ fg = c.amethyst }},
    ["@keyword.directive"] = {{ fg = c.violet }},
    ["@keyword.directive.define"] = {{ fg = c.violet }},
    ["@operator"] = {{ fg = c.subtext0 }},
    ["@punctuation.bracket"] = {{ fg = c.subtext0 }},
    ["@punctuation.delimiter"] = {{ fg = c.subtext0 }},
    ["@function"] = {{ fg = c.gold }},
    ["@function.call"] = {{ fg = c.gold }},
    ["@function.method"] = {{ fg = c.gold }},
    ["@function.builtin"] = {{ fg = c.gold }},
    ["@function.macro"] = {{ fg = c.violet }},
    ["@constructor"] = {{ fg = c.teal }},
    ["@module"] = {{ fg = c.teal }},
    ["@type"] = {{ fg = c.teal }},
    ["@type.builtin"] = {{ fg = c.teal }},
    ["@type.exception"] = {{ fg = c.crimson }},
    ["@string"] = {{ fg = c.sage }},
    ["@character"] = {{ fg = c.sage }},
    ["@string.escape"] = {{ fg = c.copper }},
    ["@string.regexp"] = {{ fg = c.copper }},
    ["@string.special.url"] = {{ fg = c.indigo, underline = true }},
    ["@number"] = {{ fg = c.amber }},
    ["@boolean"] = {{ fg = c.amber }},
    ["@constant"] = {{ fg = c.amber }},
    ["@constant.builtin"] = {{ fg = c.amber }},
    ["@variable"] = {{ fg = c.text }},
    ["@variable.member"] = {{ fg = c.sapphire }},
    ["@variable.parameter"] = {{ fg = c.maroon, italic = italic }},
    ["@variable.builtin"] = {{ fg = c.rose, italic = italic }},
    ["@attribute"] = {{ fg = c.violet }},
    ["@label"] = {{ fg = c.violet }},
    ["@property"] = {{ fg = c.sapphire }},
    ["@tag"] = {{ fg = c.amethyst }},
    ["@tag.attribute"] = {{ fg = c.sapphire }},
    ["@tag.delimiter"] = {{ fg = c.subtext0 }},
    ["@markup.heading"] = {{ fg = c.amethyst, bold = true }},
    ["@markup.italic"] = {{ fg = c.maroon, italic = italic }},
    ["@markup.link"] = {{ fg = c.indigo, underline = true }},
    ["@markup.quote"] = {{ fg = c.copper, italic = italic }},
    ["@markup.raw"] = {{ fg = c.teal }},
    ["@markup.list"] = {{ fg = c.amethyst }},
    ["@diff.plus"] = {{ fg = c.sage }},
    ["@diff.minus"] = {{ fg = c.crimson }},
    ["@diff.delta"] = {{ fg = c.amber }},

    -- LSP Semantic Tokens
    ["@lsp.type.comment"] = {{ link = "@comment" }},
    ["@lsp.type.keyword"] = {{ link = "@keyword" }},
    ["@lsp.type.function"] = {{ link = "@function" }},
    ["@lsp.type.method"] = {{ link = "@function.method" }},
    ["@lsp.type.parameter"] = {{ link = "@variable.parameter" }},
    ["@lsp.type.property"] = {{ link = "@property" }},
    ["@lsp.type.variable"] = {{ link = "@variable" }},
    ["@lsp.type.type"] = {{ link = "@type" }},
    ["@lsp.type.class"] = {{ link = "@type" }},
    ["@lsp.type.interface"] = {{ link = "@type" }},
    ["@lsp.type.enum"] = {{ link = "@type" }},
    ["@lsp.type.namespace"] = {{ link = "@module" }},
    ["@lsp.type.macro"] = {{ link = "@function.macro" }},
    ["@lsp.type.decorator"] = {{ link = "@attribute" }},
    ["@lsp.typemod.variable.readonly"] = {{ fg = c.amber }},
    ["@lsp.typemod.variable.defaultLibrary"] = {{ fg = c.rose, italic = italic }},

    -- Diagnostics & Git
    DiagnosticError = {{ fg = c.crimson }},
    DiagnosticWarn = {{ fg = c.amber }},
    DiagnosticInfo = {{ fg = c.teal }},
    DiagnosticHint = {{ fg = c.indigo }},
    DiagnosticUnderlineError = {{ undercurl = true, sp = c.crimson }},
    DiagnosticUnderlineWarn = {{ undercurl = true, sp = c.amber }},
    DiagnosticUnderlineInfo = {{ undercurl = true, sp = c.teal }},
    DiagnosticUnderlineHint = {{ undercurl = true, sp = c.indigo }},
    DiagnosticVirtualTextError = {{ fg = c.crimson, bg = c.surface0 }},
    DiagnosticVirtualTextWarn = {{ fg = c.amber, bg = c.surface0 }},
    DiagnosticVirtualTextInfo = {{ fg = c.teal, bg = c.surface0 }},
    DiagnosticVirtualTextHint = {{ fg = c.indigo, bg = c.surface0 }},
    DiffAdd = {{ bg = c.diff_add_bg }},
    DiffChange = {{ bg = c.diff_change_bg }},
    DiffDelete = {{ fg = c.crimson, bg = c.diff_delete_bg }},
    DiffText = {{ bg = c.diff_text_bg, bold = true }},
    Added = {{ fg = c.sage }},
    Changed = {{ fg = c.amber }},
    Removed = {{ fg = c.crimson }},
    GitSignsAdd = {{ fg = c.sage }},
    GitSignsChange = {{ fg = c.amber }},
    GitSignsDelete = {{ fg = c.crimson }},

    -- Common Plugins (Telescope, Completion, WhichKey, NeoTree, Indent)
    TelescopeNormal = {{ fg = c.text, bg = c.bg1 }},
    TelescopePromptNormal = {{ fg = c.text, bg = c.bg1 }},
    TelescopeBorder = {{ fg = c.surface2, bg = c.bg1 }},
    TelescopePromptBorder = {{ fg = c.amethyst, bg = c.bg1 }},
    TelescopeTitle = {{ fg = c.amethyst, bold = true }},
    TelescopeSelection = {{ fg = c.text, bg = c.surface1, bold = true }},
    TelescopeMatching = {{ fg = (c.mode == "dark" and c.gold or c.amethyst), bold = true }},
    CmpItemAbbrMatch = {{ fg = c.amethyst, bold = true }},
    CmpItemAbbrMatchFuzzy = {{ fg = c.amethyst }},
    CmpItemKindFunction = {{ fg = c.gold }},
    CmpItemKindMethod = {{ fg = c.gold }},
    CmpItemKindKeyword = {{ fg = c.amethyst }},
    CmpItemKindVariable = {{ fg = c.text }},
    CmpItemKindClass = {{ fg = c.teal }},
    BlinkCmpMenu = {{ fg = c.subtext1, bg = c.bg1 }},
    BlinkCmpMenuBorder = {{ fg = c.surface2, bg = c.bg1 }},
    BlinkCmpMenuSelection = {{ fg = c.text, bg = c.surface1, bold = true }},
    BlinkCmpLabelMatch = {{ fg = c.amethyst, bold = true }},
    BlinkCmpDoc = {{ fg = c.subtext1, bg = c.bg1 }},
    WhichKey = {{ fg = c.amethyst, bold = true }},
    WhichKeyGroup = {{ fg = c.sapphire }},
    WhichKeyDesc = {{ fg = c.subtext1 }},
    NeoTreeNormal = {{ fg = c.subtext1, bg = c.bg1 }},
    NeoTreeNormalNC = {{ fg = c.subtext1, bg = c.bg1 }},
    NeoTreeDirectoryName = {{ fg = c.sapphire }},
    NeoTreeDirectoryIcon = {{ fg = c.amethyst }},
    NeoTreeGitAdded = {{ fg = c.sage }},
    NeoTreeGitModified = {{ fg = c.amber }},
    NeoTreeGitDeleted = {{ fg = c.crimson }},
    IblIndent = {{ fg = c.surface1 }},
    IblScope = {{ fg = c.overlay0 }},
  }}

  if type(M.config.on_highlights) == "function" then
    M.config.on_highlights(groups, c)
  end

  for group, opts in pairs(groups) do
    vim.api.nvim_set_hl(0, group, opts)
  end
end

return M
"""


def emit_obsidian_snippet(version: str, title: str, dark_fl: dict, light_fl: dict) -> str:
    def block(selector: str, fl: dict) -> str:
        n = fl["neutrals"]
        ac = fl["accents"]
        is_dark = fl["mode"] == "dark"
        sel_rgba = cm.hex_to_rgba(ac["amethyst"], 0.24 if is_dark else 0.18)
        r, g, b = [c / 255.0 for c in cm.hex_to_rgb(ac["amethyst"])]
        h, l, s = colorsys.rgb_to_hls(r, g, b)
        return f"""{selector} {{
  --accent-h: {round(h * 360)};
  --accent-s: {round(s * 100)}%;
  --accent-l: {round(l * 100)}%;
  --color-accent: {ac['amethyst']};
  --color-accent-1: {ac['amethyst']};
  --color-accent-2: {ac['violet']};
  --background-primary: {n['base']};
  --background-primary-alt: {n['bg1']};
  --background-secondary: {n['bg1']};
  --background-secondary-alt: {n['bg0']};
  --background-modifier-border: {n['surface2']};
  --background-modifier-hover: {n['surface1']};
  --background-modifier-form-field: {n['surface0']};
  --ribbon-background: {n['bg0']};
  --titlebar-background: {n['bg0']};
  --tab-background-active: {n['base']};
  --interactive-normal: {n['surface0']};
  --interactive-hover: {n['surface1']};
  --caret-color: {ac['rose']};
  --text-normal: {n['text']};
  --text-muted: {n['subtext0']};
  --text-faint: {n['overlay2']};
  --text-selection: {sel_rgba};
  --text-accent: {ac['amethyst']};
  --text-accent-hover: {ac['indigo']};
  --link-color: {ac['indigo']};
  --link-color-hover: {ac['amethyst']};
  --link-external-color: {ac['sapphire']};
  --checkbox-color: {ac['amethyst']};
  --text-error: {ac['crimson']};
  --text-warning: {ac['amber']};
  --text-success: {ac['sage']};
  --interactive-accent: {ac['amethyst']};
  --interactive-accent-hover: {ac['violet']};
  --text-on-accent: {fl['accentFg']};
  --code-background: {n['surface0']};
  --code-normal: {n['text']};
  --code-comment: {n['overlay2']};
  --code-keyword: {ac['amethyst']};
  --code-function: {ac['gold']};
  --code-string: {ac['sage']};
  --code-value: {ac['amber']};
  --code-operator: {n['subtext0']};
  --code-property: {ac['sapphire']};
  --code-tag: {ac['amethyst']};
  --code-punctuation: {n['subtext0']};
  --code-important: {ac['crimson']};
  --h1-color: {ac['amethyst']};
  --h2-color: {n['text']};
  --h3-color: {n['subtext1']};
  --h4-color: {n['subtext1']};
  --h5-color: {n['subtext0']};
  --h6-color: {n['subtext0']};
  --blockquote-border-color: {ac['copper']};
  --tag-color: {ac['indigo']};
  --tag-background: {n['surface0']};
  --graph-line: {n['surface2']};
  --graph-node: {ac['amethyst']};
  --graph-node-focused: {ac['gold']};
}}"""

    return "\n\n".join([
        f"/* nullsequitur/albedo v{version} — Obsidian CSS Snippet ({title}) */",
        f"/* Dark: {dark_fl['label']} · Light: {light_fl['label']} */",
        block(".theme-dark", dark_fl),
        block(".theme-light", light_fl),
    ]) + "\n"


def emit_vscode_pkg(data: dict) -> dict:
    return {
        "name": "albedo-theme",
        "displayName": "Albedo",
        "description": data["description"],
        "version": data["version"],
        "publisher": "nullsequitur",
        "license": data["license"],
        "repository": {"type": "git", "url": data["repository"] + ".git"},
        "engines": {"vscode": "^1.85.0"},
        "categories": ["Themes"],
        "contributes": {
            "themes": [
                {
                    "label": f"Albedo {fl['label']}",
                    "uiTheme": "vs-dark" if fl["mode"] == "dark" else "vs",
                    "path": f"./themes/{fl['id']}.json",
                }
                for fl in data["flavors"].values()
            ]
        },
    }


def emit_manifest(data: dict, audit: dict) -> dict:
    obsidian_by_slug = {
        "umbra": "obsidian/albedo.css",
        "penumbra": "obsidian/albedo-penumbra.css",
        "antumbra": "obsidian/albedo.css",
        "corona": "obsidian/albedo-corona.css",
    }
    flavors = []
    for slug, fl in data["flavors"].items():
        n = fl["neutrals"]
        a = fl["accents"]
        flavors.append(
            {
                "id": fl["id"],
                "family": "albedo",
                "slug": slug,
                "label": fl["label"],
                "mode": fl["mode"],
                "reflectance": fl["reflectance"],
                "summary": fl["summary"],
                "copy": fl["copy"],
                "accentFg": fl["accentFg"],
                "neutrals": n,
                "accents": a,
                "ansi": ansi_palette(fl),
                "swatch": {
                    "base": n["base"],
                    "surface": n["surface0"],
                    "border": n["surface2"],
                    "text": n["text"],
                    "accent": a["amethyst"],
                    "violet": a["violet"],
                    "gold": a["gold"],
                },
                "files": {
                    "css": "albedo.css",
                    "shiki": f"shiki/{fl['id']}.json",
                    "obsidian": obsidian_by_slug[slug],
                    "ghostty": f"ghostty/{fl['id']}",
                    "wezterm": f"wezterm/{fl['id']}.toml",
                    "alacritty": f"alacritty/{fl['id']}.toml",
                    "kitty": f"kitty/{fl['id']}.conf",
                    "tmux": f"tmux/{fl['id']}.conf",
                    "windowsTerminal": "windows-terminal/albedo.json",
                    "nvim": f"nvim/colors/{fl['id']}.lua",
                    "vscode": f"vscode/themes/{fl['id']}.json",
                    "zed": "zed/albedo.json",
                    "helix": f"helix/albedo_{slug}.toml",
                    "chrome": f"chrome/{fl['id']}/manifest.json",
                    "firefox": f"firefox/{fl['id']}/manifest.json",
                },
                "audit": audit[slug],
            }
        )
    return {
        "name": data["name"],
        "version": data["version"],
        "author": data["author"],
        "license": data["license"],
        "repository": data["repository"],
        "description": data["description"],
        "roles": data["roles"],
        "flavors": flavors,
    }


def emit_banner_svg(data: dict, audit: dict) -> str:
    """Emit a deterministic 4-flavor optical specimen SVG banner using scripts/brand.py."""
    w, h = 960, 246
    card_w = 222
    gap = 12
    x0 = (w - (4 * card_w + 3 * gap)) // 2
    neutral_keys = list(data["roles"]["neutrals"].keys())
    accent_keys = list(CANONICAL_HUES.keys())
    u = data["flavors"]["umbra"]["neutrals"]

    parts = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}" role="img" aria-label="Albedo four-flavor color system: Umbra, Penumbra, Antumbra, Corona">',
        '  <defs>',
        *brand.wordmark_defs("bn", variant="dark", indent="    "),
        '  </defs>',
        '  <style>',
        '    .t { font-family: ui-monospace, SFMono-Regular, Menlo, Consolas, monospace; }',
        '  </style>',
        f'  <rect x="0.75" y="0.75" width="{w - 1.5}" height="{h - 1.5}" rx="16" fill="{u["bg1"]}" stroke="{u["surface2"]}" stroke-width="1.5"/>',
        f'  <g transform="translate({x0 + 2}, 20) scale(0.036)">',
        *brand.wordmark_group("bn", indent="    "),
        '  </g>',
        f'  <text x="{w - x0 - 2}" y="36" class="t" font-size="11.5" font-weight="600" text-anchor="end" fill="{u["text"]}">Four eclipse-inspired color schemes</text>',
        f'  <text x="{w - x0 - 2}" y="52" class="t" font-size="10.2" text-anchor="end" fill="{u["subtext0"]}">26 shared tokens · OKLCH calibrated</text>',
        f'  <line x1="{x0}" y1="67" x2="{w - x0}" y2="67" stroke="{u["surface2"]}" stroke-width="1"/>',
    ]

    for idx, (slug, fl) in enumerate(data["flavors"].items()):
        n = fl["neutrals"]
        a = fl["accents"]
        x = x0 + idx * (card_w + gap)
        y = 80
        ch = 150
        clip_card = f"cc-{slug}"
        parts.append(f'  <g transform="translate({x},{y})">')
        parts.append(f'    <defs><clipPath id="{clip_card}"><rect x="0" y="0" width="{card_w}" height="{ch}" rx="11"/></clipPath></defs>')
        parts.append(f'    <rect x="0" y="0" width="{card_w}" height="{ch}" rx="11" fill="{n["base"]}"/>')
        parts.append(f'    <g clip-path="url(#{clip_card})"><rect x="0" y="0" width="{card_w}" height="3.5" fill="{a["amethyst"]}"/></g>')
        parts.append(f'    <rect x="0" y="0" width="{card_w}" height="{ch}" rx="11" fill="none" stroke="{n["surface2"]}" stroke-width="1.3"/>')
        parts.append(f'    <text x="14" y="29" class="t" font-size="13.5" font-weight="600" fill="{n["text"]}">{xml_escape(fl["label"])}</text>')
        parts.append(f'    <text x="14" y="47" class="t" font-size="9.5" fill="{n["subtext0"]}">{xml_escape(fl["copy"]["lighting"])}</text>')

        nw = (card_w - 28) / len(neutral_keys)
        clip_n = f"cn-{slug}"
        parts.append(f'    <defs><clipPath id="{clip_n}"><rect x="14" y="62" width="{card_w - 28}" height="22" rx="5"/></clipPath></defs>')
        parts.append(f'    <g clip-path="url(#{clip_n})">')
        for ni, nk in enumerate(neutral_keys):
            nx = 14 + ni * nw
            parts.append(f'      <rect x="{nx:.2f}" y="62" width="{nw + 0.5:.2f}" height="22" fill="{n[nk]}"/>')
        parts.append('    </g>')
        parts.append(f'    <rect x="14" y="62" width="{card_w - 28}" height="22" rx="5" fill="none" stroke="{n["surface2"]}" stroke-width="0.9"/>')

        cols = 7
        pad_g = 4
        aw = (card_w - 28 - (cols - 1) * pad_g) / cols
        for ai, ak in enumerate(accent_keys):
            row = ai // cols
            col = ai % cols
            ax = 14 + col * (aw + pad_g)
            ay = 96 + row * 22
            parts.append(f'    <rect x="{ax:.2f}" y="{ay}" width="{aw:.2f}" height="18" rx="4" fill="{a[ak]}"/>')

        parts.append('  </g>')

    parts.append('</svg>')
    return "\n".join(parts) + "\n"


# ---------------------------------------------------------------------------
# Write / Check / Validate Engine
# ---------------------------------------------------------------------------

def build_outputs(data: dict, audit: dict) -> dict[Path, str]:
    outputs: dict[Path, str] = {}
    u = data["flavors"]["umbra"]
    p = data["flavors"]["penumbra"]
    a = data["flavors"]["antumbra"]
    c = data["flavors"]["corona"]

    outputs[DIST_DIR / "albedo.css"] = emit_css(data)
    outputs[DIST_DIR / "manifest.json"] = json.dumps(emit_manifest(data, audit), indent=2) + "\n"
    outputs[DIST_DIR / "obsidian" / "albedo.css"] = emit_obsidian_snippet(data["version"], "Umbra + Antumbra", u, a)
    outputs[DIST_DIR / "obsidian" / "albedo-penumbra.css"] = emit_obsidian_snippet(data["version"], "Penumbra + Antumbra", p, a)
    outputs[DIST_DIR / "obsidian" / "albedo-corona.css"] = emit_obsidian_snippet(data["version"], "Umbra + Corona", u, c)
    outputs[DIST_DIR / "obsidian" / "albedo-penumbra-corona.css"] = emit_obsidian_snippet(data["version"], "Penumbra + Corona", p, c)
    outputs[DIST_DIR / "nvim" / "lua" / "albedo" / "init.lua"] = emit_nvim_init(data)
    outputs[DIST_DIR / "vscode" / "package.json"] = json.dumps(emit_vscode_pkg(data), indent=2) + "\n"
    outputs[DIST_DIR / "windows-terminal" / "albedo.json"] = json.dumps(emit_windows_terminal(data), indent=2) + "\n"
    outputs[DIST_DIR / "zed" / "albedo.json"] = json.dumps(emit_zed_theme(data), indent=2) + "\n"
    outputs[DOCS_DIR / "favicon.svg"] = brand.emit_favicon_svg()
    outputs[DOCS_DIR / "wordmark-dark.svg"] = brand.emit_wordmark_svg("dark")
    outputs[DOCS_DIR / "wordmark-light.svg"] = brand.emit_wordmark_svg("light")
    outputs[BANNER_PATH] = emit_banner_svg(data, audit)

    for slug, fl in data["flavors"].items():
        fid = fl["id"]
        tm_json = json.dumps(emit_textmate_theme(fl), indent=2) + "\n"
        outputs[DIST_DIR / "shiki" / f"{fid}.json"] = tm_json
        outputs[DIST_DIR / "vscode" / "themes" / f"{fid}.json"] = tm_json
        outputs[DIST_DIR / "ghostty" / fid] = emit_ghostty(fl)
        outputs[DIST_DIR / "wezterm" / f"{fid}.toml"] = emit_wezterm(fl, data)
        outputs[DIST_DIR / "alacritty" / f"{fid}.toml"] = emit_alacritty(fl)
        outputs[DIST_DIR / "kitty" / f"{fid}.conf"] = emit_kitty(fl)
        outputs[DIST_DIR / "tmux" / f"{fid}.conf"] = emit_tmux(fl)
        outputs[DIST_DIR / "helix" / f"albedo_{slug}.toml"] = emit_helix(fl)
        outputs[DIST_DIR / "chrome" / fid / "manifest.json"] = json.dumps(emit_chrome_theme(fl, data["version"]), indent=2) + "\n"
        outputs[DIST_DIR / "firefox" / fid / "manifest.json"] = json.dumps(emit_firefox_theme(fl, slug, data["version"]), indent=2) + "\n"
        outputs[DIST_DIR / "nvim" / "colors" / f"{fid}.lua"] = f'require("albedo").load("{slug}")\n'

    return outputs


def validate_syntax(outputs: dict[Path, str]) -> None:
    """Parse every emitted JSON, TOML, SVG/XML, and conf artifact to guarantee valid syntax."""
    for path, content in outputs.items():
        if path.suffix == ".json":
            json.loads(content)
        elif path.suffix == ".toml":
            tomllib.loads(content)
        elif path.suffix == ".svg":
            ET.fromstring(content)
        elif path.suffix == ".conf":
            non_empty = [ln.strip() for ln in content.splitlines() if ln.strip() and not ln.strip().startswith("#")]
            if not non_empty:
                raise ValueError(f"Empty conf output: {path}")
            if path.parent.name == "kitty":
                for ln in non_empty:
                    parts = ln.split()
                    if len(parts) != 2 or not HEX_RE.match(parts[1]):
                        raise ValueError(f"Invalid kitty conf line in {path}: {ln}")
            elif path.parent.name == "tmux":
                for ln in non_empty:
                    if not ln.startswith("set -g "):
                        raise ValueError(f"Invalid tmux conf line in {path}: {ln}")


def build_vsix(data: dict, outputs: dict[Path, str], dest: Path) -> None:
    """Package dist/vscode/ into a deterministic OPC-compliant .vsix archive (stdlib only)."""
    pkg = emit_vscode_pkg(data)
    content_types = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<Types xmlns="http://schemas.openxmlformats.org/package/2006/content-types">\n'
        '  <Default Extension=".json" ContentType="application/json"/>\n'
        '  <Default Extension=".md" ContentType="text/markdown"/>\n'
        '  <Default Extension=".txt" ContentType="text/plain"/>\n'
        '  <Default Extension=".vsixmanifest" ContentType="text/xml"/>\n'
        '</Types>\n'
    )
    vsix_manifest = (
        '<?xml version="1.0" encoding="utf-8"?>\n'
        '<PackageManifest Version="2.0.0" xmlns="http://schemas.microsoft.com/developer/vsx-schema/2011" xmlns:d="http://schemas.microsoft.com/developer/vsx-schema-design/2011">\n'
        '  <Metadata>\n'
        f'    <Identity Language="en-US" Id="{xml_escape(pkg["name"])}" Version="{xml_escape(pkg["version"])}" Publisher="{xml_escape(pkg["publisher"])}"/>\n'
        f'    <DisplayName>{xml_escape(pkg["displayName"])}</DisplayName>\n'
        f'    <Description xml:space="preserve">{xml_escape(pkg["description"])}</Description>\n'
        '    <Tags>color-theme,theme,dark,light,albedo,oklch</Tags>\n'
        '    <Categories>Themes</Categories>\n'
        '    <GalleryFlags>Public</GalleryFlags>\n'
        '    <Properties>\n'
        f'      <Property Id="Microsoft.VisualStudio.Code.Engine" Value="{xml_escape(pkg["engines"]["vscode"])}"/>\n'
        '      <Property Id="Microsoft.VisualStudio.Code.ExtensionDependencies" Value=""/>\n'
        '      <Property Id="Microsoft.VisualStudio.Code.ExtensionPack" Value=""/>\n'
        '      <Property Id="Microsoft.VisualStudio.Code.ExtensionKind" Value="ui"/>\n'
        f'      <Property Id="Microsoft.VisualStudio.Services.Links.Source" Value="{xml_escape(data["repository"])}"/>\n'
        f'      <Property Id="Microsoft.VisualStudio.Services.Links.Repository" Value="{xml_escape(data["repository"])}"/>\n'
        '    </Properties>\n'
        '    <License>extension/LICENSE.txt</License>\n'
        '  </Metadata>\n'
        '  <Installation>\n'
        '    <InstallationTarget Id="Microsoft.VisualStudio.Code"/>\n'
        '  </Installation>\n'
        '  <Dependencies/>\n'
        '  <Assets>\n'
        '    <Asset Type="Microsoft.VisualStudio.Code.Manifest" Path="extension/package.json" Addressable="true"/>\n'
        '    <Asset Type="Microsoft.VisualStudio.Services.Content.Details" Path="extension/README.md" Addressable="true"/>\n'
        '    <Asset Type="Microsoft.VisualStudio.Services.Content.License" Path="extension/LICENSE.txt" Addressable="true"/>\n'
        '  </Assets>\n'
        '</PackageManifest>\n'
    )
    ET.fromstring(content_types)
    ET.fromstring(vsix_manifest)

    ext_readme = (
        f"# Albedo Color Theme (v{pkg['version']})\n\n"
        f"{pkg['description']}\n\n"
        "Includes four OKLCH-calibrated flavors:\n"
        "- **Albedo Umbra** (Deep Dark)\n"
        "- **Albedo Penumbra** (Lifted Dark)\n"
        "- **Albedo Antumbra** (Warm Light)\n"
        "- **Albedo Corona** (Bright Light)\n\n"
        f"Source: {data['repository']}\n"
    )
    license_text = (ROOT / "LICENSE").read_text(encoding="utf-8")

    entries: list[tuple[str, bytes]] = [
        ("[Content_Types].xml", content_types.encode("utf-8")),
        ("extension.vsixmanifest", vsix_manifest.encode("utf-8")),
        ("extension/LICENSE.txt", license_text.encode("utf-8")),
        ("extension/README.md", ext_readme.encode("utf-8")),
        ("extension/package.json", outputs[DIST_DIR / "vscode" / "package.json"].encode("utf-8")),
    ]
    for path in sorted(p for p in outputs if p.is_relative_to(DIST_DIR / "vscode" / "themes")):
        rel = path.relative_to(DIST_DIR / "vscode").as_posix()
        entries.append((f"extension/{rel}", outputs[path].encode("utf-8")))

    dest.parent.mkdir(parents=True, exist_ok=True)
    with zipfile.ZipFile(dest, "w", compression=zipfile.ZIP_DEFLATED, compresslevel=9) as zf:
        for arcname, payload in entries:
            zi = zipfile.ZipInfo(arcname, date_time=(2026, 1, 1, 0, 0, 0))
            zi.compress_type = zipfile.ZIP_DEFLATED
            zi.external_attr = 0o644 << 16
            zf.writestr(zi, payload)


def main() -> None:
    parser = argparse.ArgumentParser(description="Compile and verify nullsequitur/albedo ports.")
    parser.add_argument("--check", action="store_true", help="Verify optical bounds, syntax, and fail if outputs are stale.")
    parser.add_argument("--vsix", type=Path, help="Package dist/vscode/ into a .vsix archive at this path.")
    args = parser.parse_args()

    data = json.loads(PALETTE_PATH.read_text(encoding="utf-8"))
    audit = verify_palette(data)
    verify_compare_themes()
    verify_docs_no_hardcoding(data)
    verify_readme_sync(data, audit)
    outputs = build_outputs(data, audit)
    validate_syntax(outputs)

    if args.vsix:
        build_vsix(data, outputs, args.vsix)
        print(f"Packaged VSIX: {args.vsix}")
        if not args.check:
            return

    if args.check:
        stale: list[str] = []
        for path, expected in outputs.items():
            if not path.exists() or path.read_text(encoding="utf-8") != expected:
                stale.append(str(path.relative_to(ROOT)))
        expected_dist = {p.resolve() for p in outputs if p.is_relative_to(DIST_DIR)}
        orphans = sorted(
            str(p.relative_to(ROOT))
            for p in DIST_DIR.rglob("*")
            if p.is_file() and p.resolve() not in expected_dist
        )
        if stale or orphans:
            if stale:
                print("ERROR: Generated artifacts are out of date. Run `python3 scripts/build.py`:", file=sys.stderr)
                for s in stale:
                    print(f"  - {s}", file=sys.stderr)
            if orphans:
                print("ERROR: Unexpected orphaned files in dist/:", file=sys.stderr)
                for o in orphans:
                    print(f"  - {o}", file=sys.stderr)
            sys.exit(1)
        print(f"OK: {len(outputs)} files up to date · WCAG AA (base & surface0), APCA Lc, OKLCH hue locks (±{MAX_HUE_DRIFT_DEG}°), ΔE_OK >= 0.055, selection & button contrast, ANSI 16 chroma retention & JSON/TOML/SVG verified.")
        return

    for path, content in outputs.items():
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(content, encoding="utf-8")

    print(f"Compiled {len(outputs)} artifacts (4 flavors × 26 tokens).")
    for slug, fl in data["flavors"].items():
        txt = audit[slug]["text"]
        amy = audit[slug]["amethyst"]
        gld = audit[slug]["gold"]
        ov2 = audit[slug]["overlay2"]
        ov2_s0 = cm.wcag_contrast(fl["neutrals"]["overlay2"], fl["neutrals"]["surface0"])
        print(
            f"  - {slug:8s} ({fl['neutrals']['base']}, Y={fl['reflectance']:.2f}): "
            f"text {txt['wcag']}:1 (Lc {txt['apca']}) · "
            f"amethyst {amy['wcag']}:1 · "
            f"overlay2 {ov2['wcag']}:1 (surf0 {ov2_s0:.2f}:1) · "
            f"gold {gld['wcag']}:1"
        )


if __name__ == "__main__":
    main()
