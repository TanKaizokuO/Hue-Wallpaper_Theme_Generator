# Compositor acceptance run (Sway and Hyprland)

Evidence for the two compositor checks in [SPEC.md](../SPEC.md) section 11. Run on 2026-12-24, headless, in Arch Linux containers, with the code of the change that added this file. hue was installed with `pip` from the working tree and its real reload commands ran (`swaymsg reload`, `hyprctl reload`, `pkill -USR1 -x kitty`, `pkill -USR2 -x waybar`, `makoctl reload`). Nothing was stubbed.

## Result

| | Sway | Hyprland (Lua config) |
| --- | --- | --- |
| Compositor borders | recoloured live | recoloured live |
| kitty, two open windows | recoloured live | recoloured live |
| Waybar bar and active workspace | recoloured live | recoloured live |
| mako, new notification | recoloured live | recoloured live |
| GTK 3, GTK 4 and libadwaita apps | recoloured after restarting the app | recoloured after restarting the app |
| Process IDs of compositor, kitty, Waybar, mako | unchanged by apply and by restore | unchanged by apply and by restore |
| `hue restore` | all 5 config files byte-identical, original colours back | all 5 config files byte-identical, original colours back |

Sway, before and after `hue apply`:

![Sway before](images/acceptance-sway-before.png)
![Sway after](images/acceptance-sway-after.png)

Hyprland, before and after `hue apply`:

![Hyprland before](images/acceptance-hyprland-before.png)
![Hyprland after](images/acceptance-hyprland-after.png)

## Setup

Versions: Sway 1.12, Hyprland 0.57.2, mako 1.11.0, Waybar 0.16.0, kitty 0.51.1, GTK 3.24.52, GTK 4.24.2, libadwaita 1.10.0, grim 1.5.0, Python 3.14.10, materialyoucolor 3.1.0.

- A normal user, a new home directory, and its own runtime directory and D-Bus session, in a container with its own process namespace.
- **Sway:** `WLR_BACKENDS=headless WLR_RENDERER=pixman`. The config is `/etc/sway/config` with the terminal set to kitty, the `bar` block replaced by `exec waybar` and `exec mako`, and a 1280x720 output.
- **Hyprland:** it could not start on its own without a seat, so it ran as a window inside a headless `mutter`, using the host GPU's render node. The config is the shipped `hyprland.lua` with scale 1, the mascot wallpaper off, and Waybar and mako started from `hyprland.start`.
- **Waybar:** the stock `config.jsonc` and `style.css`. On Hyprland the Sway modules were swapped for `hyprland/workspaces` and `hyprland/window`.
- **kitty and mako:** a font size, and a timeout and anchor. No GTK config existed.

## Steps

```sh
hue generate ~/Pictures/sample-sunset.png   # a generated gradient image
hue doctor
hue apply sample-sunset
hue apply sample-sunset --dry-run           # printed no diff
hue doctor --reload                         # exit 0, every reload ok
hue restore
```

Each stage was captured with `grim`, with a fresh notification each time, and every screenshot was looked at. `hue apply` on Hyprland printed:

```text
foot: ok: Open new windows to see changes.
gtk: ok: Restart GTK apps; libadwaita takes accent and surfaces only.
kitty: ok: reloaded
hyprland-lua: ok: ok
mako: ok: reloaded
waybar: ok: reloaded
```

## Pixel samples

Share of pixels in each region that match the theme's colour (within 1 of 255 per channel, because Hyprland's output was off by one) after `hue apply`. **Before the apply and after the restore every one of these was 0.0%.** Shares below 100% are text, Waybar's own module blocks, or other widgets.

| Region | Theme colour | Sway | Hyprland |
| --- | --- | --- | --- |
| focused border | accent `#efb7cf` | 100.0% | 100.0% |
| kitty (focused) background | background `#181214` | 94.1% | 93.6% |
| kitty (focused) ANSI red | ansi[1] `#e4676d` | 0.2% | 0.2% |
| unfocused border | border `#5d4f54` | 100.0% | 100.0% |
| kitty (unfocused) background | background `#181214` | 96.5% | 96.2% |
| kitty (unfocused) ANSI red | ansi[1] `#e4676d` | 0.2% | 0.2% |
| waybar bar | background `#181214` | 39.6% | 41.6% |
| waybar active workspace | accent `#efb7cf` | 95.0% | 95.0% |
| mako background | surface `#241e20` | 85.6% | 85.6% |
| mako border | accent `#efb7cf` | 100.0% | 100.0% |
| GTK 3 widget factory | background `#181214` | 76.8% | 76.4% |
| GTK 3 widget factory | surface `#241e20` | 1.6% | 1.7% |
| GTK 3 widget factory | surface_alt `#35292e` | 10.0% | 10.1% |
| GTK 3 widget factory | accent `#efb7cf` | 3.3% | 3.5% |
| GTK 4 widget factory | background `#181214` | 79.7% | 79.3% |
| GTK 4 widget factory | surface `#241e20` | 0.2% | 0.2% |
| GTK 4 widget factory | surface_alt `#35292e` | 8.9% | 9.1% |
| GTK 4 widget factory | accent `#efb7cf` | 3.5% | 3.7% |
| libadwaita demo | background `#181214` | 70.1% | 67.9% |
| libadwaita demo | surface `#241e20` | 24.7% | 26.5% |
| libadwaita sample window | background `#181214` | 78.3% | 78.6% |
| libadwaita sample window | surface `#241e20` | 19.1% | 18.7% |
| libadwaita sample window | accent `#efb7cf` | 1.4% | 1.4% |

## Bugs this run found

All were fixed in the same change, and the run above is the rerun with the fixes.

1. **mako was never themed.** hue looked for a version with `mako --version`, which no mako release supports, so it skipped every mako. The stated minimum (1.9) was also wrong: `include=` arrived in 1.10. hue now probes mako's config parser. The probe was tried on mako 1.11 (accepted) and on Ubuntu 24.04's 1.8 (refused).
2. **Waybar did not change with its stock `style.css`**, whose own rules came after hue's import and won.
3. **Hyprland 0.57 no longer reads `hyprland.conf`.** hue reported `ok` while changing nothing. There is now a `hyprland-lua` plugin, and hue says so when none of a plugin's config files exists.
4. **Plain GTK 3 and GTK 4 apps did not change**, because the stock themes ignore the named colours hue set. Only libadwaita apps did.
5. **GTK was detected only through its demo apps** or an existing config. `gtk-launch` and `gtk4-launch` now count too.
6. **Waybar's restart fallback** used a `hyprctl dispatch` form that Hyprland rejects with a Lua config.

## What this does not show

- No monitor, real input device, login manager or logout was involved, and no suspend, multi-monitor or long session. It shows that no restart of the compositor was needed, not how a daily desktop behaves.
- Hyprland was nested in another compositor, not running on DRM/KMS.
- Hyprland 0.56 and older with `hyprland.conf` was not run; that plugin has fixture and golden tests only.
- Waybar's module blocks keep their stock colours. hue recolours the bar and the active workspace button.
- For GTK, the widget-factory demos, the libadwaita demo, zenity and a small sample window were checked, with the stock themes only. Some details keep stock colours, such as switch knobs and the GTK 4 entry focus ring.
- One dark theme was used. Light mode was not run here.
