# hue

[![CI](https://github.com/TanKaizokuO/Hue-Wallpaper_Theme_Generator/actions/workflows/ci.yml/badge.svg)](https://github.com/TanKaizokuO/Hue-Wallpaper_Theme_Generator/actions/workflows/ci.yml)

hue turns a wallpaper into a colour theme and applies it to the apps on a Linux desktop. It works in four steps: **detect** which supported apps you have, **hook** a small marked block into each app's config, **reload** the app, and **undo** everything when you want your old look back.

It has a command-line tool (`hue`) and a GTK 4 / libadwaita window (`hue-gui`). Both use the same core code.

Aether, pywal16, wallust, matugen and Gradience inspired this project. [Aether](https://github.com/bjarneo/aether) offers a GUI; pywal16, wallust and matugen generate palettes and templates; Gradience focused on libadwaita. hue concentrates on the part after the palette exists: finding the apps, editing their configs safely, reloading them and undoing the change.

![hue: pick a wallpaper, review the generated palette and contrast, apply it to detected apps](docs/demo.gif)

A recorded GUI run that also edits a colour and undoes the apply, and the `.deb` check on Linux Mint 22, are in [docs/gui-demo.md](docs/gui-demo.md).

## What it looks like

This is a real run in a throwaway home directory containing sample configs for Sway, Waybar, kitty, foot and mako, with the reload commands stubbed out. The full session, including every other command, is in [docs/demo.md](docs/demo.md). hue 0.1.1 recorded it; later versions correctly name mako 1.10 as the minimum.

```text
$ hue generate ~/Pictures/Wallpapers/red-mountain.jpg
red-mountain

$ hue apply red-mountain
foot: ok: your [colors] section overrides hue's colours; Open new windows to see changes.
kitty: ok: reloaded
sway: ok: reloaded
waybar: ok: reloaded
mako: skipped: configuration left untouched: mako 1.9 or newer is required for include=; upgrade mako, or add "mako" to disabled in ~/.config/hue/config.toml to stop seeing this. (the installed version could not be established with 'mako --version')

$ hue apply red-mountain --only mako
hue: error: mako: configuration left untouched: mako 1.9 or newer is required for include=; upgrade mako, or add "mako" to disabled in ~/.config/hue/config.toml to stop seeing this. (the installed version could not be established with 'mako --version')
[exit 3]

$ hue restore
foot: ok: Open new windows to see changes.
kitty: ok: reloaded
sway: ok: reloaded
waybar: ok: reloaded
```

## Install

Hue needs Python 3.11 or newer and runs on Linux only.

**From a release.** Each release on the [releases page](https://github.com/TanKaizokuO/Hue-Wallpaper_Theme_Generator/releases) has three files: a `.deb`, a wheel and a source archive (sdist). Replace `<version>` with the version you downloaded.

```sh
# Debian, Ubuntu, Linux Mint
sudo apt install ./hue-theme_<version>_all.deb

# Any distribution: a wheel in a virtual environment
python3 -m venv --system-site-packages .venv
.venv/bin/pip install ./hue_theme-<version>-py3-none-any.whl
```

The `.deb` also installs the GTK 4 and libadwaita packages that `hue-gui` needs. CI builds the `.deb` and installs it with `apt`, then runs `hue --version` and `hue list plugins`. CI does not open the GUI from the installed package. The `.deb` does not depend on `python3-materialyoucolor`, because Debian and Ubuntu do not package it. Without that library hue falls back to Pillow k-means to pick the seed colour and builds the palette from it with its own code, so palettes from the `.deb` can differ from palettes made with the wheel, which installs `materialyoucolor` from PyPI.

**From a checkout.**

```sh
git clone https://github.com/TanKaizokuO/Hue-Wallpaper_Theme_Generator.git
cd Hue-Wallpaper_Theme_Generator
python3 -m venv --system-site-packages .venv
.venv/bin/pip install .
. .venv/bin/activate   # puts `hue` and `hue-gui` on your PATH
```

`--system-site-packages` lets the environment see PyGObject, which `hue-gui` needs. The command-line tool does not need it. Install PyGObject (with its Cairo bindings), GTK 4.10 or newer and libadwaita 1.4 or newer with your package manager before creating the environment if you want the GUI.

**With pipx.** pipx installs `hue` into `~/.local/bin`; run `pipx ensurepath` once if that directory is not on your PATH.

```sh
pipx install .    # in a checkout
hue --version
```

For the GUI as well, install the system packages described above and let the pipx environment see them by using the system Python:

```sh
pipx install --python /usr/bin/python3 --system-site-packages .
```

## Usage

Themes are saved as `theme.json` files. Wherever a command takes a `THEME`, you can give a saved theme's name (its slug), a theme directory, or the path to a `theme.json`.

```sh
hue generate IMAGE [--mode dark|light] [--name NAME] [--vibrancy material|vivid|muted]
hue preview THEME
hue apply THEME [--only ID[,ID...]] [--dry-run]
hue undo
hue restore [PLUGIN ...]
hue list [themes|plugins|detected]
hue doctor [--reload]
hue-gui
hue --version
```

**`hue generate`** reads an image, picks a seed colour, builds a palette and saves it. It prints the theme's slug. `--mode` chooses a dark (default) or light palette. `--name` sets the theme name; without it the name comes from the image file name. `--vibrancy` chooses how colourful the palette is: `material` (default) is the standard Material You scheme, `vivid` is more saturated and `muted` is greyer. If you generate the other mode of an image whose theme you already saved, hue keeps both and saves the new one as `<name>-light` or `<name>-dark`, and says so on stderr. An explicit `--name` that matches a saved theme replaces it, with a note.

**`hue preview`** prints every colour with a swatch (when stdout is a colour terminal and `NO_COLOR` is not set) and a contrast table. Text pairs must reach 4.5:1 and the other pairs 3:1.

**`hue apply`** applies a theme to every detected, enabled plugin, then reloads each app. Detected means the app's binary is on `PATH` or its config file exists.

- `--only sway,kitty` limits the run to the plugin IDs you name. An unknown ID is an error. A plugin listed in `disabled` in `config.toml` is never applied, even if you name it.
- `--dry-run` prints a diff of every file that would change and writes nothing and reloads nothing. It does run the version checks described next.
- Some apps are too old for the line hue adds to their config. In that case hue skips that plugin, leaves its config untouched and prints `skipped` with the reason. Today this applies to mako older than 1.10, which hue recognises by asking mako's config parser, because no mako release has a `--version` option. If you name only skipped plugins with `--only`, the command stops with exit code 3 and changes nothing. If you name some skipped plugins and some that work, hue applies the working ones and exits 4.
- Applying the same theme twice changes nothing.

**`hue undo`** steps back through hue's apply history. Each plugin goes back to the theme it had before the latest apply, and a plugin that the latest apply themed for the first time goes back to your original file. Run it again to go back one more apply. Undoing your very first apply restores your original files. When no theme is applied any more (after that, or after `hue restore`), it exits 1 with `nothing to undo`.

**`hue restore`** removes hue's hook blocks and generated files and puts back backed-up originals. Name plugins to restore only those; with no names it restores all of them. After `hue restore` your config files are byte-identical to what they were before hue first touched them (apart from anything you edited yourself in the meantime, which is kept).

**`hue list`** shows saved themes (the default), all plugins with their tier and whether each is detected and enabled, or only the detected plugins.

**`hue doctor`** prints, for each plugin, whether it is detected, whether the installed app version is supported (a `requirement:` line appears when it is not, or cannot be checked), and the state of each hook target. With `--reload` it also runs each plugin's real reload command and reports the result, so it will reload your running apps.

**`hue-gui`** opens the window: choose a wallpaper from your wallpaper folders or a file, switch light mode, choose vibrancy, edit colours, check contrast, save the theme, apply it to the apps you tick, and undo from the confirmation toast. Undo goes back to the previous theme; after your very first apply it restores your original look. Settings lets you disable plugins, add wallpaper folders and restore your original look. If GTK 4 or libadwaita is missing, `hue-gui` prints one error line and exits 1.

**Exit codes**

| Code | Meaning |
| --- | --- |
| 0 | Success |
| 1 | User error, for example an unknown theme, an unreadable image or a path outside your home directory |
| 2 | Applied, but one or more reload commands failed |
| 3 | Stopped before changing anything, for example because rendering failed, a hook conflicts with your config, or `--only` named only skipped plugins |
| 4 | `--only` named some plugins that were skipped; the others were applied |

Set `HUE_NO_RELOAD=1` to skip every reload, for example when you only want to inspect the changes.

## Supported apps

| App | How hue hooks in | Reload |
| --- | --- | --- |
| kitty | `include` line at the end of `kitty.conf` | `SIGUSR1` to kitty; running windows recolour |
| Alacritty | `general.import` entry in `alacritty.toml` | Alacritty reloads its config by itself when `live_config_reload` is on |
| foot | `include=` line before the first section | None; open a new window. A `[colors]` section in your own `foot.ini` still wins, and hue warns |
| GTK 3 and GTK 4 | `@import` at the top of `gtk.css` | None; restart the apps. libadwaita takes the accent colour and surfaces only. Plain GTK apps get the main widgets recoloured, not a full theme |
| Waybar | `@import` at the top of `style.css`; recolours the bar and the active workspace button | `SIGUSR2`, with a restart as fallback |
| Sway | `include` line at the end of the config | `swaymsg reload` |
| Hyprland (`hyprland-lua`) | `dofile()` line at the end of `hyprland.lua` (Hyprland 0.55 and newer) | `hyprctl reload` |
| Hyprland (`hyprland`) | `source =` line at the end of `hyprland.conf` (Hyprland 0.56 and older) | `hyprctl reload` |
| mako | `include=` line before the first section | `makoctl reload`; needs mako 1.10 or newer |

## What hue changes, and what undo does

hue never rewrites a whole config of yours in the normal case. It adds one block between marker comments:

```text
# >>> hue >>>
include ~/.config/hue/out/kitty.conf
# <<< hue <<<
```

Before it first touches a file it saves a backup. If your config file is a symlink (for example into a dotfiles repository), hue edits the file the link points to and keeps the link. The colours themselves live in generated files under `~/.config/hue/out/`. Files with Windows line endings (CRLF) keep them.

These rules always hold:

1. Outside hue's own config, data and state directories, hue only writes inside its marker blocks, or (for a plugin in replace mode, which none of the bundled plugins uses) replaces a file after backing it up.
2. Applying the same theme twice changes nothing.
3. `hue restore` returns the original files.
4. hue refuses to run as root and refuses to write outside `$HOME`, including through a symlink that leads outside it.

If hue is interrupted halfway through an apply, the next `apply`, `undo` or `restore` rolls the unfinished change back first, and refuses to overwrite anything you changed in the meantime.

## Configuration

hue works without a config file. To change its behaviour, create `~/.config/hue/config.toml`:

```toml
disabled = ["mako"]
wallpaper_dirs = ["~/Pictures", "~/Wallpapers"]
plugin_dirs = ["~/src/my-hue-plugins"]
```

| Key | Meaning | Default |
| --- | --- | --- |
| `disabled` | Plugin IDs that are never applied and are shown as not enabled in `hue list plugins` | `[]` |
| `wallpaper_dirs` | Folders the GUI lists wallpapers from. The command line does not use it | `["~/Pictures"]` |
| `plugin_dirs` | Extra folders holding plugins, one subfolder per plugin. Later folders override earlier ones | `[]` |

Each value must be an array of strings; anything else is an error. The GUI's Settings page writes the same file.

XDG environment variables override the default locations, but anything hue writes must stay under `$HOME`.

| Purpose | Default location |
| --- | --- |
| Configuration | `~/.config/hue/config.toml` |
| Generated app files | `~/.config/hue/out/` |
| Saved themes | `~/.local/share/hue/themes/<slug>/theme.json` |
| Your own plugins | `~/.local/share/hue/plugins/<id>/` |
| Backups | `~/.local/state/hue/backups/` |
| Apply history (journal) | `~/.local/state/hue/journal.jsonl` |
| Hook state | `~/.local/state/hue/hooks.json` |

To add or override an app, see the [plugin-authoring guide](docs/plugin-authoring.md).

## How it is built

```text
image -> extract -> palette -> render (Jinja2 templates) -> apply -> reload
                                                    \-> journal, backups, undo
```

- `hue/core/` holds all behaviour: `extract` picks a seed colour and builds a palette, `palette` holds themes and contrast checks, `plugins` loads plugin manifests, `render` fills templates, `hooks` plans where include lines go, and `apply` writes files, takes backups, keeps the journal, reloads and restores.
- `hue/cli.py` and `hue/gui/` are thin interfaces that call only `hue.core`.
- A plugin is a folder with a `manifest.toml` (what to detect, where to hook, how to reload) and a `template.j2` (the generated file). The bundled ones are in `hue/plugins/`.
- [SPEC.md](SPEC.md) is the design and safety specification.

## Limitations

- **What has been run for real.** sway, waybar, kitty and foot on a live Sway desktop. sway, waybar, kitty, mako, GTK and Hyprland's Lua config in headless Sway and Hyprland sessions in an Arch Linux container with no monitor or real input devices ([evidence](docs/compositor-acceptance.md)). **Alacritty** and the older **`hyprland.conf`** plugin are covered by fixture and golden-file tests only.
- **mako** needs 1.10 or newer for `include=`. Ubuntu 24.04 and Linux Mint 22 ship 1.8, so hue skips mako there.
- **libadwaita** apps take the accent colour and surfaces only; hue cannot restyle them fully. GTK apps must be restarted to pick up changes.
- **Your own styles can win.** foot's `[colors]` section and Alacritty's `[colors]` tables override hue's colours (hue warns). For Waybar, hue outranks your `window#waybar` background and text colour and the active workspace button. Module colours in your stylesheet, such as the coloured blocks in Waybar's stock `style.css`, stay as they are; use hue's `@hue_accent`-style colour names there if you want them to follow the theme.
- **Symlinks** that lead outside your home directory are refused, with exit code 1.
- **Reloads are broad.** `swaymsg reload` reloads the whole Sway config, and kitty's signal reloads every running kitty window. `hue doctor --reload` does the same for real.
- **The GUI** needs GTK 4.10 or newer and libadwaita 1.4 or newer (Ubuntu 24.04 and Linux Mint 22, Debian 13, Fedora 39, current Arch). Debian 12 is too old for it; the command-line tool works there. The GUI is covered by smoke tests and a [recorded wallpaper-to-undo run](docs/gui-demo.md), both under a virtual display.
- **The `.deb`** has been installed and run in CI on Ubuntu and, by hand, in a [Linux Mint 22 container](docs/gui-demo.md), not on a Mint desktop. It uses the Pillow fallback described under Install.
- **No Arch package.** The earlier AUR files were removed because they were never published or tested.
- Only the eight apps in the table above are supported. There is no `hue` command to enable or disable plugins; edit `config.toml` or use the GUI.

## Development

Python 3.11 or newer. Create an environment that can see the system PyGObject, then install hue with its development tools:

```sh
python3 -m venv --system-site-packages .venv
.venv/bin/pip install -e '.[dev]'
```

The checks CI runs:

```sh
.venv/bin/ruff check .
.venv/bin/ruff format --check .
.venv/bin/mypy
.venv/bin/pytest --cov=hue --cov-fail-under=80
```

The tests use a fixture home directory and never reload or signal real processes. The GUI tests skip when GTK is missing; CI runs them under `xvfb-run` with `HUE_REQUIRE_GUI=1` so that they cannot be skipped there.

After you change a bundled plugin's output on purpose, update and review the golden files:

```sh
HUE_UPDATE_GOLDEN=1 .venv/bin/pytest tests/test_golden.py
```

Build the wheel and sdist with `python -m build` (install `build` first); the `.deb` comes from `dpkg-buildpackage -us -uc -b`.

## License

GPL-3.0-or-later; see [LICENSE](LICENSE).

More of my projects: [github.com/TanKaizokuO](https://github.com/TanKaizokuO)
