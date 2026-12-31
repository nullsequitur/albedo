# Albedo

![Albedo four-flavor palette: Umbra, Penumbra, Antumbra, Corona](./docs/albedo-banner.svg)

[**Live Showcase**](https://albedo.nullsequitur.com/) · [**Compare Themes**](https://albedo.nullsequitur.com/compare.html) · [**Latest Release**](https://github.com/nullsequitur/albedo/releases/latest)

**Albedo** is an open-source, four-flavor, 26-token color system created by [nullsequitur](https://nullsequitur.com) (Lampros Trifyllis). Named after optical reflectance, its four flavors follow the light and shadow regions of a solar eclipse: two dark slate themes (**Umbra**, **Penumbra**) and two warm paper light themes (**Antumbra**, **Corona**) with dark slate text.

| Flavor | Lighting | Mode | Base (`Y`) | `amethyst` (`299.5°`) | Comments (`overlay2`) | Body `text` |
| :--- | :--- | :--- | :--- | :--- | :--- | :--- |
| **`umbra`** | Dark rooms and night | Deep Dark | `#171723` (`0.01`) | `#A98AE1` (`6.26:1`) | `#8284A6` (`4.90:1`) | `#EBEBF5` (`14.99:1`) |
| **`penumbra`** | Everyday indoor dark | Lifted Dark | `#222231` (`0.02`) | `#AF92E5` (`6.01:1`) | `#8E90B0` (`5.05:1`) | `#EDEDF6` (`13.45:1`) |
| **`antumbra`** | Warm daytime | Warm Light | `#FBF8EF` (`0.94`) | `#59318F` (`8.75:1`) | `#696B7E` (`4.94:1`) | `#1B1C2B` (`15.85:1`) |
| **`corona`** | Bright sunlit spaces | Bright Light | `#FEFDFA` (`0.98`) | `#562E8B` (`9.56:1`) | `#6C6F84` (`4.86:1`) | `#131420` (`17.97:1`) |

*`Y` is sRGB/WCAG relative luminance (`0` to `1`), the display-referred analog of luminous reflectance.*

---

## Design Principles

1. **Clear Semantic Syntax Roles:** True-purple `amethyst` owns keywords and control flow, `gold` marks functions and methods, `amber` carries numbers, constants, warnings, and diff hunks, `teal` handles types, `sage` strings, `sapphire` properties, `violet` decorators, macros, and preprocessor directives, `maroon` parameters, `rose` `self`/`this` receivers, and `copper` escapes, regex, and quotes. Operators step back to `subtext0`, and `crimson` is reserved for errors, exceptions, and git deletions.
2. **Gamut-Aware OKLCH Calibration:** All 14 accents (with `amethyst` anchored at `299.5°` across keywords, primary UI accents, and terminal ANSI 5) are solved by [`scripts/calibrate_oklch.py`](./scripts/calibrate_oklch.py) along the sRGB gamut cusp ridge with alternating lightness tiers, calm editorial dark chroma (`C ≤ 0.13`), and continuous linear-sRGB bisection. Adjacent accents stay cleanly separated (`ΔE_OK ≥ 0.055`, median nearest-neighbor `0.064+`), comments clear `≥ 4.5:1` on both `base` and `surface0`, light-mode comments stay quieter than all 14 syntax accents, dark ANSI bright colors step slightly deeper and higher-chroma in OKLCH (`-L, +C`) without washing toward pastel, and light ANSI bright colors step deeper (`-L`) for bolder ink emphasis.
3. **Automated Optical Verification:** [`scripts/color_math.py`](./scripts/color_math.py) provides a single color-science module shared by the solver and compiler. [`scripts/build.py --check`](./scripts/build.py) enforces WCAG 2.1 AA on `base` and `surface0`, APCA `Lc` floors, dark chroma caps, `±1.0°` OKLCH hue locks, pairwise `ΔE_OK` separation across neutrals and accents, selection and button contrast, ANSI 16 uniqueness and dark bright chroma gain, valid JSON/TOML/SVG/conf syntax, zero hardcoded palette hexes in `docs/`, and README table sync on every commit.

---

## Pre-Compiled Ports (`dist/`)

All 15 ports are compiled deterministically from [`palette/albedo.json`](./palette/albedo.json) using Python **3.11+** stdlib only (`python3 scripts/build.py`). Pull requests adding new tools are welcome.

### Terminals
- **Ghostty:** `dist/ghostty/albedo-{umbra,penumbra,antumbra,corona}`
- **WezTerm:** `dist/wezterm/albedo-{umbra,penumbra,antumbra,corona}.toml`
- **Alacritty:** `dist/alacritty/albedo-{umbra,penumbra,antumbra,corona}.toml`
- **Kitty:** `dist/kitty/albedo-{umbra,penumbra,antumbra,corona}.conf`
- **tmux:** `dist/tmux/albedo-{umbra,penumbra,antumbra,corona}.conf`
- **Windows Terminal:** `dist/windows-terminal/albedo.json`

### Editors
- **Neovim:** `dist/nvim/` (`colors/albedo-*.lua` and `lua/albedo/init.lua` with Treesitter, LSP semantic tokens, GitSigns, Telescope, Cmp/Blink, WhichKey, NeoTree, and terminal ANSI colors)
- **VS Code:** `dist/vscode/` (extension manifest and all four TextMate + semantic-token themes)
- **Zed:** `dist/zed/albedo.json` (v0.2.0 theme family covering all four flavors)
- **Helix:** `dist/helix/albedo_{umbra,penumbra,antumbra,corona}.toml`

### Browsers
- **Chrome / Chromium:** `dist/chrome/albedo-{umbra,penumbra,antumbra,corona}/manifest.json` (Manifest V3 themes for Chrome, Brave, Edge, Vivaldi, and Chromium)
- **Firefox:** `dist/firefox/albedo-{umbra,penumbra,antumbra,corona}/manifest.json` (WebExtensions static themes)

### Web and Notes
- **Web / CSS:** `dist/albedo.css` (strictly `--albedo-*` namespaced) and `dist/manifest.json`
- **Shiki v3:** `dist/shiki/albedo-{umbra,penumbra,antumbra,corona}.json`
- **Obsidian:** all four dark and light pairs: `dist/obsidian/albedo.css` (Umbra + Antumbra), `albedo-penumbra.css` (Penumbra + Antumbra), `albedo-corona.css` (Umbra + Corona), and `albedo-penumbra-corona.css` (Penumbra + Corona)

---

## Installation

### Terminals

#### Ghostty
```bash
(
  set -e
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-ports.tar.gz | tar -xz -C "$tmp" ghostty
  mkdir -p ~/.config/ghostty/themes
  cp "$tmp"/ghostty/albedo-* ~/.config/ghostty/themes/
)
```
In `~/.config/ghostty/config` (or on macOS, `~/Library/Application Support/com.mitchellh.ghostty/config.ghostty` if it exists, opened via `Cmd + ,`), then reload with `Cmd/Ctrl + Shift + ,`:
```ini
theme = dark:albedo-umbra,light:albedo-antumbra
# Or a single flavor: theme = albedo-umbra
```

#### WezTerm
```bash
(
  set -e
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-ports.tar.gz | tar -xz -C "$tmp" wezterm
  mkdir -p ~/.config/wezterm/colors
  cp "$tmp"/wezterm/albedo-*.toml ~/.config/wezterm/colors/
)
```
In `~/.config/wezterm/wezterm.lua` (or `~/.wezterm.lua`; on Windows copy `albedo-*.toml` to `%USERPROFILE%\.config\wezterm\colors\`):
```lua
config.color_scheme = "Albedo Umbra" -- Albedo Penumbra | Albedo Antumbra | Albedo Corona
```

#### Alacritty (`>= 0.14`)
```bash
(
  set -e
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-ports.tar.gz | tar -xz -C "$tmp" alacritty
  mkdir -p ~/.config/alacritty/themes
  cp "$tmp"/alacritty/albedo-*.toml ~/.config/alacritty/themes/
)
```
In `~/.config/alacritty/alacritty.toml` (merge into any existing `[general]` table; on Windows copy `albedo-*.toml` to `%APPDATA%\alacritty\themes\`):
```toml
[general]
import = ["themes/albedo-umbra.toml"]
```

#### Kitty
```bash
(
  set -e
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-ports.tar.gz | tar -xz -C "$tmp" kitty
  mkdir -p ~/.config/kitty/themes
  cp "$tmp"/kitty/albedo-*.conf ~/.config/kitty/themes/
)
```
Add to the **bottom** of `~/.config/kitty/kitty.conf` and reload (`Ctrl + Shift + F5` / `Cmd + Ctrl + ,`):
```conf
include themes/albedo-umbra.conf
```

#### tmux
```bash
(
  set -e
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-ports.tar.gz | tar -xz -C "$tmp" tmux
  mkdir -p ~/.config/tmux/themes
  cp "$tmp"/tmux/albedo-*.conf ~/.config/tmux/themes/
)
```
Near the bottom of your existing tmux config (`~/.config/tmux/tmux.conf` or `~/.tmux.conf` — avoid creating `~/.tmux.conf` if you already use the XDG path):
```tmux
set -g default-terminal "tmux-256color"
set -ag terminal-overrides ",*:RGB"
source-file ~/.config/tmux/themes/albedo-umbra.conf
```

#### Windows Terminal
Install all four schemes automatically as a native Windows Terminal JSON Fragment Extension (no `settings.json` edits needed; works in Windows PowerShell 5.1 and PowerShell 7+):
```powershell
$dir = "$env:LOCALAPPDATA\Microsoft\Windows Terminal\Fragments\Albedo"
New-Item -ItemType Directory -Force -Path $dir | Out-Null
curl.exe -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-windows-terminal.json -o "$dir\albedo.json"
```
Restart Windows Terminal, open **Settings (`Ctrl + ,`) → Profiles → Defaults** (or a specific profile) **→ Appearance → Color scheme**, and select any **Albedo** flavor. For automatic Windows dark/light switching, you can optionally set this under `"profiles.defaults"` in `settings.json`:
```json
"colorScheme": {
  "dark": "Albedo Umbra",
  "light": "Albedo Antumbra"
}
```

### Editors

#### Neovim (`lazy.nvim`)
```lua
{
  "nullsequitur/albedo",
  name = "albedo",
  lazy = false,
  priority = 1000,
  init = function(plugin)
    vim.opt.rtp:append(plugin.dir .. "/dist/nvim")
  end,
  config = function()
    require("albedo").setup({ transparent = false, italics = true })
    vim.cmd.colorscheme("albedo-umbra") -- albedo-penumbra | albedo-antumbra | albedo-corona
  end,
}
```

#### VS Code
Linux / macOS:
```bash
(
  set -e
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-theme.vsix -o "$tmp/albedo-theme.vsix"
  code --install-extension "$tmp/albedo-theme.vsix" --force
)
```
Windows (PowerShell):
```powershell
$vsix = "$env:TEMP\albedo-theme.vsix"
curl.exe -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-theme.vsix -o "$vsix"
code --install-extension "$vsix" --force
Remove-Item -Force "$vsix"
```
Select **Albedo Umbra / Penumbra / Antumbra / Corona** under **Preferences > Theme > Color Theme**. (For VSCodium or Cursor, replace `code` with `codium` or `cursor`.)

#### Zed
```bash
(
  set -e
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-ports.tar.gz | tar -xz -C "$tmp" zed
  mkdir -p ~/.config/zed/themes
  cp "$tmp"/zed/albedo.json ~/.config/zed/themes/
)
```
In `~/.config/zed/settings.json` (on Windows copy `albedo.json` to `%APPDATA%\Zed\themes\`):
```json
{
  "theme": {
    "mode": "system",
    "dark": "Albedo Umbra",
    "light": "Albedo Antumbra"
  }
}
```

#### Helix
```bash
(
  set -e
  tmp=$(mktemp -d)
  trap 'rm -rf "$tmp"' EXIT
  curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-ports.tar.gz | tar -xz -C "$tmp" helix
  mkdir -p ~/.config/helix/themes
  cp "$tmp"/helix/albedo_*.toml ~/.config/helix/themes/
)
```
In `~/.config/helix/config.toml` (on Windows copy `albedo_*.toml` to `%APPDATA%\helix\themes\`), then run `:config-reload`:
```toml
theme = "albedo_umbra" # albedo_penumbra | albedo_antumbra | albedo_corona
```

### Browsers

#### Chrome / Chromium
```bash
mkdir -p ~/.local/share/albedo-themes
curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-ports.tar.gz | tar -xz -C ~/.local/share/albedo-themes chrome
```
Open `chrome://extensions`, enable **Developer mode**, click **Load unpacked**, and choose `~/.local/share/albedo-themes/chrome/albedo-umbra` (or `albedo-penumbra`, `albedo-antumbra`, `albedo-corona`). Keep that folder on disk (on macOS press `Cmd + Shift + .` in Finder to show `~/.local`). Works in Chrome, Brave, Edge, Vivaldi, and Chromium; note that Google Chrome Stable on Windows/macOS may show a Developer Mode startup notice while unpacked extensions are enabled.

#### Firefox
```bash
mkdir -p ~/.local/share/albedo-themes
curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-ports.tar.gz | tar -xz -C ~/.local/share/albedo-themes firefox
```
For quick testing, open `about:debugging#/runtime/this-firefox`, click **Load Temporary Add-on**, and select `~/.local/share/albedo-themes/firefox/albedo-umbra/manifest.json` (on macOS press `Cmd + Shift + .` to show `~/.local`). Standard release Firefox only retains unsigned themes until restart; permanent installation requires signing via AMO (or Firefox Developer Edition / Nightly with `xpinstall.signatures.required` set to `false`).

### Web and Notes

#### Web / CSS
```bash
mkdir -p css
curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo.css -o css/albedo.css
curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/manifest.json -o css/albedo-manifest.json
```
Link `css/albedo.css` in `<head>` and activate any flavor with `data-theme="albedo-umbra"` (`albedo-penumbra`, `albedo-antumbra`, `albedo-corona`) on `<html>` (`:root` defaults to `albedo-umbra`).

#### Shiki v3
```bash
mkdir -p themes
curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-umbra.json -o themes/albedo-umbra.json
curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-antumbra.json -o themes/albedo-antumbra.json
```
Register the downloaded JSON themes with `createHighlighter({ themes: [umbra, antumbra] })` (in Node 20.10+ ESM, import JSON with `import umbra from "./themes/albedo-umbra.json" with { type: "json" }`). Theme names match their IDs (`"albedo-umbra"`, `"albedo-penumbra"`, `"albedo-antumbra"`, `"albedo-corona"`).

#### Obsidian
```bash
VAULT="/path/to/your/vault"
mkdir -p "$VAULT/.obsidian/snippets"
curl -fsSL https://github.com/nullsequitur/albedo/releases/latest/download/albedo-obsidian.css \
  -o "$VAULT/.obsidian/snippets/albedo.css"
```
In Obsidian, open **Settings > Appearance > CSS snippets** (click the folder icon there to open the hidden `.obsidian/snippets` folder directly on macOS/Windows), click the **Reload snippets** icon, and enable `albedo` (pairs best with Obsidian's **Default** theme). Alternate dark and light pairs are available as `albedo-obsidian-penumbra.css` (Penumbra + Antumbra), `albedo-obsidian-corona.css` (Umbra + Corona), and `albedo-obsidian-penumbra-corona.css` (Penumbra + Corona).

---

## Building and Verifying Locally

Requires Python **3.11+** (stdlib only, zero third-party packages):

```bash
python3 scripts/calibrate_oklch.py  # Solve palette/albedo.json parametrically in OKLCH
python3 scripts/build.py            # Compile dist/ ports and brand/banner SVGs in docs/
python3 scripts/build.py --check    # Enforce optical bounds, syntax, docs zero-hardcoding, README sync, and clean dist/
```

---

## Acknowledgments and Inspiration

Albedo's colors and calibration are original, informed by prior work in open-source color systems:

- **[Catppuccin](https://github.com/catppuccin/catppuccin):** 26-token (12 neutrals, 14 accents) role structure, multi-port build workflow, and the `@catppuccin/palette` v1.7+ perceptual ANSI bright emphasis model (deeper, higher-chroma dark brights rather than washed-out pastels).
- **[Oklab / OKLCH](https://bottosson.github.io/posts/oklab/)** by Björn Ottosson and **[APCA](https://github.com/Myndex/SAPC-APCA)** by Andrew Somers (Myndex): perceptually uniform color space math and modern lightness contrast modeling.
- **[Flexoki](https://stephango.com/flexoki)** by Steph Ango: warm archival-paper and ink ergonomics for prose and code.
- **[Modus Themes](https://protesilaos.com/emacs/modus-themes)** by Protesilaos Stavrou: rigorous contrast verification across light and dark modes.
- **[DM Mono](https://fonts.google.com/specimen/DM+Mono)** by [Colophon Foundry](https://www.colophon-foundry.org/) ([SIL Open Font License 1.1](https://scripts.sil.org/OFL)): typeface used for the `albed[o]` wordmark and banner vector outlines.

---

## License

MIT License. See [`LICENSE`](./LICENSE).
