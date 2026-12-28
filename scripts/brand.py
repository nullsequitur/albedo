#!/usr/bin/env python3
"""
nullsequitur/albedo — Single-Source Brand Mark & Vector Wordmark Generator

Defines the canonical DM Mono 500 `albed` glyph outlines (SIL OFL 1.1, Colophon Foundry)
and the eclipse `[o]` icon once, and compiles:
  - docs/favicon.svg
  - docs/wordmark-dark.svg
  - docs/wordmark-light.svg
  - the embedded wordmark block inside docs/albedo-banner.svg

Every surface uses the exact same canonical optical `[o]` placement:
125 UPM horizontal gap after `d`, [-8, +510] UPM vertical alignment, 518 UPM ring.
"""

from __future__ import annotations

# Exact DM Mono Medium (500) outlines for "albed" (UPM=1000, letter-spacing=-0.045em)
DM_MONO_GLYPHS: list[tuple[int, str]] = [
    (0,    "M255 -12Q196 -12 156.0 8.5Q116 29 96.0 63.5Q76 98 76 139Q76 212 129.5 253.0Q183 294 281 294H409V305Q409 417 305 417Q262 417 232.5 398.5Q203 380 193 339H87Q95 417 154.5 462.5Q214 508 305 508Q415 508 465.0 454.0Q515 400 515 305V0H425L416 73H409Q387 38 354.0 13.0Q321 -12 255 -12ZM275 77Q340 77 372.5 116.5Q405 156 408 217H292Q235 217 211.5 198.5Q188 180 188 147Q188 114 211.5 95.5Q235 77 275 77Z"),
    (555,  "M68 0V92H234V595Q234 628 202 628H82V720H221Q279 720 309.5 689.5Q340 659 340 601V92H507V0Z"),
    (1110, "M327 -12Q272 -12 234.5 10.5Q197 33 177 73H171L162 0H71V720H177V432Q195 462 234.0 485.0Q273 508 327 508Q389 508 438.0 478.5Q487 449 515.5 391.0Q544 333 544 248Q544 163 515.5 105.0Q487 47 438.0 17.5Q389 -12 327 -12ZM305 89Q362 89 399.5 128.5Q437 168 437 247Q437 327 399.5 367.0Q362 407 305 407Q248 407 210.5 367.5Q173 328 173 248Q173 169 210.5 129.0Q248 89 305 89Z"),
    (1665, "M306 -12Q234 -12 179.0 20.5Q124 53 93.0 111.0Q62 169 62 246Q62 324 92.5 383.0Q123 442 178.5 475.0Q234 508 307 508Q379 508 431.0 475.5Q483 443 511.5 389.0Q540 335 540 270Q540 260 540.0 248.5Q540 237 539 223H166Q171 154 211.0 118.5Q251 83 305 83Q352 83 379.5 102.5Q407 122 420 156H527Q509 85 452.0 36.5Q395 -12 306 -12ZM306 416Q257 416 219.0 386.5Q181 357 170 304H434Q430 354 395.0 385.0Q360 416 306 416Z"),
    (2220, "M273 -12Q211 -12 162.0 17.5Q113 47 84.5 105.0Q56 163 56 248Q56 333 85.0 391.0Q114 449 163.5 478.5Q213 508 274 508Q331 508 368.0 486.5Q405 465 423 432V720H529V0H438L429 73H423Q403 34 366.5 11.0Q330 -12 273 -12ZM295 89Q352 89 389.5 129.0Q427 169 427 248Q427 328 389.5 367.5Q352 407 295 407Q238 407 200.5 367.0Q163 327 163 247Q163 168 200.5 128.5Q238 89 295 89Z"),
]

# Wordmark coordinate system (UPM, y-down, baseline at y=750):
#   albed x: [68, 2749], y: [30, 762]
#   [o] canonical optical placement: 125 UPM gap after `d` (outer ring left = 2874),
#   vertical range [-8, +510] UPM (center y = 499, diameter = 518 UPM -> scale = 10.4016)
WORDMARK_BASELINE_Y = 750.0
O_SCALE = 518.0 / 49.8  # 10.401606...
O_TX = 2874.0 - 7.1 * O_SCALE   # 2800.15
O_TY = 499.0 - 32.0 * O_SCALE   # 166.15
WORDMARK_VIEWBOX = "60 20 3380 760"

WORDMARK_GRAD_STOPS = {
    "dark": [
        ("0%", "#7B5FB2"),
        ("26%", "#9B80CE"),
        ("52%", "#B59DE2"),
        ("70%", "#DCCEFF"),
        ("86%", "#C1ACE8"),
        ("100%", "#B59DE0"),
    ],
    "light": [
        ("0%", "#58398C"),
        ("26%", "#69499C"),
        ("52%", "#7F60B6"),
        ("70%", "#A081D8"),
        ("86%", "#8465BA"),
        ("100%", "#7A5BB0"),
    ],
}

ECLIPSE_STOPS = {
    "dark": {
        "core": [
            ("0%", "#090514", None),
            ("37%", "#1C1237", None),
            ("69%", "#402A70", None),
            ("90%", "#6C51A4", None),
            ("100%", "#9E83D8", None),
        ],
        "limb": [
            ("0%", "#F5DF8C", "0.38"),
            ("48%", "#B79DE6", "0.15"),
            ("100%", "#1C1237", "0"),
        ],
        "ring": [
            ("0%", "#5C408F", None),
            ("40%", "#886BC0", None),
            ("74%", "#B79DE6", None),
            ("90%", "#E3C35F", None),
            ("100%", "#F5DF8C", None),
        ],
        "flare": [
            ("0%", "#FFFFFF", "1"),
            ("22%", "#FFF4C4", "0.96"),
            ("50%", "#E3C35F", "0.73"),
            ("100%", "#E3C35F", "0"),
        ],
    },
    "light": {
        "core": [
            ("0%", "#0E081D", None),
            ("37%", "#231643", None),
            ("69%", "#47307A", None),
            ("90%", "#6F53AA", None),
            ("100%", "#9A7FD4", None),
        ],
        "limb": [
            ("0%", "#F3D56B", "0.38"),
            ("48%", "#9474C9", "0.15"),
            ("100%", "#231643", "0"),
        ],
        "ring": [
            ("0%", "#4C307D", None),
            ("40%", "#69499C", None),
            ("74%", "#9474C9", None),
            ("90%", "#DFB63A", None),
            ("100%", "#F3D56B", None),
        ],
        "flare": [
            ("0%", "#FFFFFF", "1"),
            ("22%", "#FFF1B5", "0.96"),
            ("50%", "#DFB63A", "0.73"),
            ("100%", "#DFB63A", "0"),
        ],
    },
}


def _stop_tag(offset: str, color: str, opacity: str | None = None) -> str:
    op = f' stop-opacity="{opacity}"' if opacity is not None else ""
    return f'<stop offset="{offset}" stop-color="{color}"{op}/>'


def eclipse_defs(prefix: str, variant: str = "dark", indent: str = "    ") -> list[str]:
    """Return SVG gradient definitions for the locked eclipse [o] icon."""
    s = ECLIPSE_STOPS[variant]
    lines = [
        f'{indent}<radialGradient id="{prefix}-core" cx="34.5%" cy="65.5%" r="73%" fx="30%" fy="70%">',
        *(f"{indent}  {_stop_tag(o, c, op)}" for o, c, op in s["core"]),
        f"{indent}</radialGradient>",
        f'{indent}<radialGradient id="{prefix}-limb" cx="77%" cy="23%" r="50%">',
        *(f"{indent}  {_stop_tag(o, c, op)}" for o, c, op in s["limb"]),
        f"{indent}</radialGradient>",
        f'{indent}<linearGradient id="{prefix}-ring" x1="12" y1="52" x2="52" y2="12" gradientUnits="userSpaceOnUse">',
        *(f"{indent}  {_stop_tag(o, c, op)}" for o, c, op in s["ring"]),
        f"{indent}</linearGradient>",
        f'{indent}<radialGradient id="{prefix}-flare" cx="50%" cy="50%" r="50%">',
        *(f"{indent}  {_stop_tag(o, c, op)}" for o, c, op in s["flare"]),
        f"{indent}</radialGradient>",
    ]
    return lines


def eclipse_shapes(prefix: str, indent: str = "  ") -> list[str]:
    """Return SVG circle primitives for the locked eclipse [o] icon (64x64 space)."""
    return [
        f'{indent}<circle cx="32" cy="32" r="21.5" fill="url(#{prefix}-core)" stroke="url(#{prefix}-ring)" stroke-width="6.8"/>',
        f'{indent}<circle cx="32" cy="32" r="18.1" fill="url(#{prefix}-limb)"/>',
        f'{indent}<circle cx="47.2" cy="16.8" r="8.9" fill="url(#{prefix}-flare)"/>',
    ]


def wordmark_defs(prefix: str, variant: str = "dark", indent: str = "    ") -> list[str]:
    """Return SVG gradient definitions and glyph clip path for the full `albed[o]` wordmark."""
    lines = [
        f'{indent}<linearGradient id="{prefix}-wm" x1="0" y1="0" x2="2749" y2="0" gradientUnits="userSpaceOnUse">',
        *(f"{indent}  {_stop_tag(o, c)}" for o, c in WORDMARK_GRAD_STOPS[variant]),
        f"{indent}</linearGradient>",
        f'{indent}<clipPath id="{prefix}-glyphs">',
    ]
    for gx, d in DM_MONO_GLYPHS:
        lines.append(f'{indent}  <path transform="translate({gx}, 0)" d="{d}"/>')
    lines.append(f"{indent}</clipPath>")
    lines.extend(eclipse_defs(prefix, variant=variant, indent=indent))
    return lines


def wordmark_group(prefix: str, indent: str = "  ") -> list[str]:
    """Return the `albed[o]` vector group in canonical UPM coordinates."""
    lines = [
        f'{indent}<g transform="translate(0, {WORDMARK_BASELINE_Y:.0f}) scale(1, -1)">',
        f'{indent}  <rect x="0" y="-20" width="2760" height="760" fill="url(#{prefix}-wm)" clip-path="url(#{prefix}-glyphs)"/>',
        f"{indent}</g>",
        f'{indent}<g transform="translate({O_TX:.2f}, {O_TY:.2f}) scale({O_SCALE:.4f})">',
        *eclipse_shapes(prefix, indent=indent + "  "),
        f"{indent}</g>",
    ]
    return lines


def emit_favicon_svg() -> str:
    """Emit standalone docs/favicon.svg from the single eclipse icon definition."""
    lines = [
        '<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64" fill="none">',
        "  <defs>",
        *eclipse_defs("o", variant="dark", indent="    "),
        "  </defs>",
        *eclipse_shapes("o", indent="  "),
        "</svg>",
    ]
    return "\n".join(lines) + "\n"


def emit_wordmark_svg(variant: str) -> str:
    """Emit standalone docs/wordmark-{dark,light}.svg from the single vector wordmark."""
    prefix = f"wm-{variant[0]}"
    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="{WORDMARK_VIEWBOX}" fill="none" role="img" aria-label="albedo">',
        "  <defs>",
        *wordmark_defs(prefix, variant=variant, indent="    "),
        "  </defs>",
        *wordmark_group(prefix, indent="  "),
        "</svg>",
    ]
    return "\n".join(lines) + "\n"
