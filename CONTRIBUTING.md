# Contributing to Albedo

Contributions are welcome, especially new application ports and external theme additions for the comparison page.

## Source of Truth

- **`palette/albedo.json`** is the single source of truth for all four flavors and 26 tokens, generated deterministically by `scripts/calibrate_oklch.py`.
- **`scripts/build.py`** compiles all ports in `dist/` and brand/banner SVGs in `docs/` using Python 3.11+ standard library only (zero third-party dependencies).
- Never hand-edit files inside `dist/` or hardcode palette hex values inside `docs/` HTML, CSS, or JS files.

## Adding a New Port

1. Add an emitter function in `scripts/build.py` reading from `palette/albedo.json` (and `ansi_palette(fl)` / `selection_bg(fl)` where relevant).
2. Wire the generated file(s) into `build_outputs()` and `dist/manifest.json` (`files`).
3. Add installation instructions to `README.md` and `docs/index.html` (`PORT_CATEGORIES`).
4. Run `python3 scripts/build.py` and verify `python3 scripts/build.py --check` passes cleanly.

## Adding a Comparison Theme

1. Add the theme entry (with official published hex values) and a credit link to `docs/compare-themes.json`.
2. Optionally add a quick-comparison preset chip to the matching flavor row in `docs/compare.html` (`PRESET_GROUPS`).
3. Run `python3 scripts/build.py --check` to validate the `compare-themes.json` schema and hex formatting.

## Local Verification

Before opening a pull request, run:

```bash
python3 scripts/build.py --check
```

CI runs both `scripts/calibrate_oklch.py` sync verification and `python3 scripts/build.py --check` on every pull request.
