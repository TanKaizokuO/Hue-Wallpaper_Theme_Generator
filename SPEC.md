# hue — Specification

> Status: v0.1.1 · 2026-12-19 · License: GPL-3.0 · v0.1.0 was tagged 2026-11-13; the checklist in §11 is ticked only where a command or test shows the result

**hue** turns a wallpaper into a colour theme and *actually applies it* to the apps on any Linux desktop: it detects your configs, hooks in safely, reloads live, and undoes cleanly.

---

## 1. Problem

Wallpaper-to-theme tools already exist, but each stops short:

| Tool | Gap |
|---|---|
| Aether | GUI is good, but outside Omarchy "Apply" only writes files to `~/.config/aether/theme/`. It's AUR-first. |
| pywal16 / wallust / matugen | CLI only. You wire every app by hand, and there's no undo. |
| Gradience | Themes libadwaita only (and the project is archived). |

hue fills the gap: **detect → hook → reload → undo**, on any distro, with a GUI on top.

## 2. Goals and non-goals

**Goals**
- G1. Wallpaper → readable palette (dark or light) in under 2 s for a 4K image.
- G2. One-click apply to every detected, supported app, with live reload where the app supports it.
- G3. Never destroy user config: changes are minimal, reversible and backed up.
- G4. Adding an app means adding a plugin folder, with no core code changes.
- G5. Installable on Mint/Ubuntu/Debian, Arch and Fedora without building from source.

**Non-goals (v1)**
- Full desktop-shell theming (GNOME Shell, Cinnamon, KDE Plasma styles). Accent colours come later.
- Icon or cursor theme generation.
- Hosting a theme marketplace.
- macOS and Windows.

## 3. Users

1. **Tiling-Wayland users** (Hyprland, Sway, niri): heavy customisers, the early adopters.
2. **Any-desktop terminal and GTK users**: want matching terminal, tmux, editor and GTK colours.
3. **Plugin authors**: add support for their favourite app through a PR.

## 4. Core concepts

| Term | Meaning |
|---|---|
| **Palette** | The canonical colour set (§5). The single source of truth. |
| **Theme** | A saved palette plus metadata (name, wallpaper, mode). |
| **Plugin** | A folder describing one app: how to detect it, the template, how to hook it in, how to reload it (§6). |
| **Hook** | The single line hue adds to a user config to include its managed file. |
| **Apply transaction** | An atomic render + hook + reload run, with a recorded undo journal (§7). |

## 5. Palette schema

`~/.local/share/hue/themes/<slug>/theme.json`

```json
{
  "schema": 1,
  "name": "Dusk Harbor",
  "mode": "dark",
  "wallpaper": "/home/u/Pictures/harbor.jpg",
  "colors": {
    "background": "#14161b", "surface": "#1d2027", "surface_alt": "#262a33",
    "foreground": "#e6e8ee", "muted": "#9aa0ad",
    "accent": "#6fa8ff", "accent_fg": "#0b1220",
    "border": "#3a3f4b", "error": "#ff7a7a", "warning": "#f5c56b", "success": "#7fd18b",
    "ansi": ["#1d2027","#ff7a7a","#7fd18b","#f5c56b","#6fa8ff","#c792ea","#6fd6d6","#c9ccd4",
             "#3a3f4b","#ff9a9a","#9fe3a9","#ffd98a","#93bfff","#dbb0f5","#93e6e6","#ffffff"]
  }
}
```

**Extraction rules**
- Use Material Color Utilities (`materialyoucolor`) for the seed and tonal palettes. Pillow k-means is the fallback.
- **Contrast floor:** `foreground` against `background`, `surface` and `surface_alt` must reach ≥ 4.5:1, and `muted` ≥ 3:1. Adjust lightness, never hue, until each pair passes.
- ANSI 1–6 keep their semantic hues (red, green, yellow, blue, magenta, cyan), tinted toward the seed, each ≥ 3:1 against `background`.
- Output is deterministic: the same image and settings give the same palette.

## 6. Plugin format

```
plugins/kitty/
  manifest.toml
  template.j2
```

```toml
id = "kitty"
name = "kitty"
tier = 1                          # 1 any desktop · 2 tiling wayland · 3 desktop accents

[detect]
binaries = ["kitty"]
configs  = ["$XDG_CONFIG_HOME/kitty/kitty.conf"]

[output]
path = "$XDG_CONFIG_HOME/hue/out/kitty.conf"     # managed file, always overwritten

[hook]
target = "$XDG_CONFIG_HOME/kitty/kitty.conf"
line   = "include {output}"       # added once, inside hue markers
position = "end"                  # end | start
create_if_missing = true

[reload]
strategy = "signal"               # signal | command | restart | none
command  = "pkill -USR1 -x kitty"
note     = "Running windows recolour immediately."
```

- Templates are Jinja2 with filters `hex`, `rgb`, `rgba(alpha)`, `strip_hash`, `lighten(n)`, `darken(n)`.
- Hook lines are wrapped in markers so hue can always find and remove them:
  ```
  # >>> hue >>>
  include ~/.config/hue/out/kitty.conf
  # <<< hue <<<
  ```
- Apps with no include mechanism use `hook.mode = "replace"`. hue then backs up the original file and symlinks it. This is allowed only with a visible warning in the UI.
- **Reload pitfall, waybar:** `SIGUSR2` reloads CSS but does not reliably apply config or module changes. hue only touches waybar's CSS, so `signal` is the default, with `restart` (`pkill -x waybar; swaymsg exec waybar` / `hyprctl dispatch exec waybar`, or `hl.dsp.exec_cmd` with a Lua config) as the fallback.

**v0.1 plugin set:** kitty, alacritty, foot, gtk (3+4), waybar, sway, hyprland, mako. Added since: hyprland-lua.

## 7. Apply and undo

**Apply(theme, plugins):**
1. Resolve plugins: detected ∩ enabled.
2. Render every template to a temp dir. If any render fails, abort with nothing written.
3. **Backup:** the first time hue touches a target, copy it to `~/.local/state/hue/backups/<plugin>/<timestamp>/`.
4. Move rendered files atomically into `~/.config/hue/out/` (write to temp, then `rename`).
5. Insert hook lines that aren't already present (idempotent).
6. Run reloads in parallel with a 5 s timeout each. A failed reload is a warning, not a rollback.
7. Write a journal entry to `~/.local/state/hue/journal.jsonl`: theme, plugins, files touched, hooks added.

**Undo (`hue undo`)** re-applies the previous journal entry's theme. Each plugin returns to the theme it had before the latest apply; a plugin that the latest apply themed for the first time is restored to its original file. With no earlier theme, as after the first apply, every applied plugin is restored to its original files, and the journal records that position as `cursor: null`, so a later apply is undone back to the originals. An interrupted undo is rolled back by the next command. With an empty journal, or with nothing applied (after such an undo, or after `hue restore`), it exits 1.
**Restore (`hue restore [plugin…]`)** removes hue's hook markers and outputs, restores `replace`-mode backups and reloads. The result must be byte-identical to the pre-hue state for `include`-mode plugins.

**Safety invariants**
- I1. hue writes outside `~/.config/hue/`, `~/.local/share/hue/` and `~/.local/state/hue/` only inside marker blocks, or in `replace` mode after a backup.
- I2. Applying the same theme twice changes nothing.
- I3. `restore` after any sequence of applies gives the original files back.
- I4. hue never runs as root and never writes outside `$HOME`.

## 8. Interfaces

### CLI
```
hue generate <image> [--mode dark|light] [--name N] [--vibrancy material|vivid|muted]   # → saves theme, prints slug
hue preview  <theme>                                   # terminal swatches + contrast report
hue apply    <theme> [--only kitty,waybar] [--dry-run] # --dry-run prints a diff
hue undo
hue restore  [plugin…]
hue list     [themes|plugins|detected]
hue doctor   [--reload]                                # detection, version requirements, hook health; --reload runs the reload commands
```
Exit codes: 0 ok · 1 user error · 2 partial apply (some reloads failed) · 3 aborted, nothing changed · 4 `--only` named a skipped plugin and the rest were applied.

### Behaviour changes since v0.1.0
- **Version requirements.** A hook may declare `requires` (`command`, `min_version`, `message`, `strict`). During apply and dry-run hue runs the command; a plugin whose app is too old is skipped, with its config and output untouched and a `skipped` result carrying the message. `strict = true` also skips when the version cannot be established. A `requires` without `min_version` is a capability probe: exit status 0 means supported. Bundled mako uses one, because `include=` needs 1.10 and no mako release has `--version`. `--only` naming only skipped plugins exits 3 with nothing written; naming some exits 4 after applying the rest. `hue doctor` prints a `requirement:` line.
- **Hyprland Lua config.** Hyprland 0.57 no longer reads `hyprland.conf`, so a second bundled plugin, `hyprland-lua`, hooks `hyprland.lua` with `dofile()`. Each of the two is detected by its config file.
- **Nothing hooked.** When none of a plugin's hook targets exists and hue may not create them, the result says so instead of a bare `ok`.
- **GTK and Waybar rules.** Stock GTK 3/4 themes ignore the named colours, so the GTK output also sets the main widgets of windows that are not libadwaita's. Waybar rules carry a doubled id so that they outrank its stock `style.css`.
- **Conflicts in words.** A hook's `refuse_if` match is reported with its `refuse_message` (a generic sentence if unset), never the raw regex.
- **Dark and light of one image.** Generating the other mode of an image whose theme is saved keeps both and saves the new one as `<name>-light` or `<name>-dark`.
- **Line endings.** CRLF files keep CRLF in hue's marker lines, and a `before_section` include goes above the section's leading comments.
- **GUI without libadwaita.** `hue-gui` prints one error line and exits 1 instead of a traceback.
- **Packaging.** The AUR files were removed; CI builds the `.deb`, installs it and runs it. The `.deb` has no `python3-materialyoucolor` and uses the Pillow fallback.

### GUI (GTK4 + libadwaita)
- **Home:** wallpaper grid from `~/Pictures` and configured folders, plus drag-and-drop.
- **Editor:** swatch row (click → `Gtk.ColorDialog`), dark/light toggle, "regenerate from seed", contrast badges on each pair.
- **Preview:** mock terminal, bar, window border and GTK widgets, re-rendered live.
- **Apply sheet:** detected apps with checkboxes, then Apply. Shows per-app results and an **Undo** toast.
- **Settings:** plugin enable/disable, wallpaper folders, "Restore my original look".
- The GUI only calls `hue.core`. Nothing in the GUI is unavailable from the CLI.

## 9. Architecture

```
hue/
  core/
    extract.py    image → Palette
    palette.py    schema, validation, contrast fixes
    plugins.py    discover, load manifests, detect
    render.py     Jinja env + filters
    apply.py      transaction, hooks, backups, journal, reload
  cli.py          argparse/typer entry point
  gui/            libadwaita app (Adw.Application)
plugins/          bundled; users add more in ~/.local/share/hue/plugins/
tests/
```

- Python ≥ 3.11 and PyGObject. Dependencies: `jinja2`, `pillow`, `materialyoucolor`.
- Paths follow XDG strictly. Config lives in `~/.config/hue/config.toml`.
- Development: a `.venv` in the repo with `--system-site-packages` (for PyGObject).

## 10. Distribution

| Channel | Priority |
|---|---|
| `.deb` (Mint/Ubuntu/Debian), built in CI | v0.1 |
| pipx (CLI; GUI if system PyGObject is present) | v0.1 |
| Fedora COPR | v0.2 |
| Flatpak | Deferred: the sandbox blocks `~/.config` writes and host reloads (would need `flatpak-spawn --host`) |

## 11. MVP (v0.1) acceptance criteria

- [x] `hue generate` on 20 sample wallpapers: every palette passes the §5 contrast floor. *Evidence (2026-12-19): 41 images, dark and light, three vibrancy presets each (246 themes), every contrast check passed.*
- [x] On a fresh Sway + kitty + waybar + mako + GTK setup, `hue apply` recolours Sway, kitty, waybar and mako without a logout; GTK apps take hue's colours when restarted, also without a logout (libadwaita apps take the accent and surfaces only). *Evidence (2026-12-24): a headless Sway 1.12 session in an Arch Linux container, with screenshots, pixel samples, unchanged process IDs and a byte-identical restore; see [docs/compositor-acceptance.md](docs/compositor-acceptance.md). Not a physical desktop. Earlier, a live Sway desktop took sway, waybar, kitty and foot.*
- [x] Same on Hyprland. *Evidence (2026-12-24): the same run on Hyprland 0.57.2 with its Lua config, nested in a headless compositor in a container; see [docs/compositor-acceptance.md](docs/compositor-acceptance.md). `hyprland.conf` on Hyprland 0.56 and older was not run.*
- [x] `hue restore` leaves every touched file byte-identical to the original (tested with a fixture `$HOME`). *Evidence: `tests/test_e2e.py` applies every bundled plugin and restores byte for byte; a live apply and restore on a real Sway session also left all watched files and symlinks identical.*
- [x] Applying the same theme twice produces an empty diff. *Evidence: a `--dry-run` after an apply printed no diff, and checksums were unchanged after a second apply (see docs/demo.md and the idempotence tests).*
- [x] The GUI completes wallpaper → edit → apply → undo without errors. *Evidence (2026-12-24, Linux Mint 22 container, virtual display): a recorded run driven by X input chose a wallpaper, changed the accent colour, applied and undid with no traceback or GTK warning; configs and generated files were byte-identical to before the apply. The run started from an earlier apply. At the time, undoing a first-ever apply reported `no previous theme to apply`; it now restores the original files (§7). See docs/gui-demo.md.*
- [x] Installs from the `.deb` on Linux Mint 22. *Evidence (2026-12-24): in a Linux Mint 22 container, not a desktop install, `apt` installed the `.deb` with its dependencies; a non-root user ran the CLI through apply and restore, `hue-gui` opened on a virtual display, and `apt remove` was clean. See docs/gui-demo.md.*
- [x] The README has a demo GIF and a plugin-authoring guide. *Evidence: `docs/demo.gif`, `docs/demo.md` and `docs/plugin-authoring.md` are linked from the README.*
- [x] Core test coverage ≥ 80%; every plugin has a golden-file render test. *Evidence: see the coverage figure in the pull request; `tests/test_golden.py` renders all nine bundled plugins.*

## 12. Roadmap

- **v0.2:** tmux, btop, yazi, starship, VS Code (a generated local theme extension, plus Open VSX compatibility), rofi, swaync, niri, COPR.
- **v0.3:** community plugin index, theme import/export (including Aether and pywal formats), a wallpaper-change trigger.
- **v0.4:** desktop accent colours: KDE, Cinnamon, GNOME `accent-color`.

## 13. Risks and open questions

| Risk / question | Mitigation / decision needed |
|---|---|
| Name clash: "hue" is widely used (Philips Hue CLIs, PyPI) | Check PyPI and Debian availability. The package may need to be `hue-theme` with the binary still `hue`. |
| Apps without an include mechanism | `replace` mode plus backup plus warning, and a per-plugin `hook.mode` field. |
| libadwaita ignores most custom CSS | Document it as "accent + surfaces only". Don't promise full GTK4 restyling. |
| Reload signals differ by version (waybar example in §6) | Per-plugin `strategy` with a fallback, and `hue doctor` to test it. |
| Material palettes look washed out for some images | Offer extraction "vibrancy" presets (Material / Vivid / Muted). |
| Overlap with Aether | Position as the apply layer; offer Aether theme import; credit it in the README. |

## 14. Prior art

- Aether — https://github.com/bjarneo/aether
- pywal16, wallust, matugen (palette generators with templates)
- Gradience (libadwaita themer, archived)
