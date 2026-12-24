# CLI demo

A complete run of the command line, using real output. It ran in a throwaway home directory that held sample Sway, Waybar, kitty, foot and mako configs, with the reload commands (`pkill`, `swaymsg`) replaced by stubs, so no running program was touched. Home paths are shown as `~`. The wallpaper is `~/Pictures/Wallpapers/red-mountain.jpg`. hue 0.1.1 produced this output. Since then the mako check has changed: the minimum is 1.10, not 1.9, and hue no longer relies on `mako --version`, which no mako release has.

The sandbox has an older mako (1.8), which cannot read the `include=` line hue writes, so hue skips mako and says so. The last line of the transcript is a checksum comparison of every watched config before the run and after `hue restore`: they match.

```text
$ hue --version
hue 0.1.1

$ hue generate ~/Pictures/Wallpapers/red-mountain.jpg
red-mountain

$ hue generate ~/Pictures/Wallpapers/red-mountain.jpg --mode light
hue: note: kept saved dark theme 'red-mountain'; saved this light theme as 'red-mountain-light'
red-mountain-light

$ hue generate ~/Pictures/Wallpapers/red-mountain.jpg --vibrancy vivid --name 'Red Mountain Vivid'
red-mountain-vivid

$ hue list themes
red-mountain
red-mountain-light
red-mountain-vivid

$ hue list plugins
ID	Tier	Name	Detected	Enabled
alacritty	1	Alacritty	no	yes
foot	1	foot	yes	yes
gtk	1	GTK	no	yes
kitty	1	kitty	yes	yes
hyprland	2	Hyprland	no	yes
mako	2	mako	yes	yes
sway	2	Sway	yes	yes
waybar	2	Waybar	yes	yes

$ hue list detected
foot
kitty
mako
sway
waybar

$ hue preview red-mountain
background       #121317
surface          #1e2023
surface_alt      #282c34
foreground       #e2e2e7
muted            #a8abb5
accent           #b2c8ed
accent_fg        #1b314f
border           #4f525b
error            #ffb3ae
warning          #fcbc03
success          #86da7e
ansi[0]          #1b1b1b
ansi[1]          #e4677f
ansi[2]          #67e478
ansi[3]          #d4e467
ansi[4]          #6791e4
ansi[5]          #d767e4
ansi[6]          #67d4e4
ansi[7]          #d3d3d3
ansi[8]          #555555
ansi[9]          #f19dad
ansi[10]         #9df1a8
ansi[11]         #e6f19d
ansi[12]         #9db9f1
ansi[13]         #e89df1
ansi[14]         #9de6f1
ansi[15]         #ffffff

Pair                             Ratio  Required  Result
foreground / background          14.38      4.50  PASS
foreground / surface             12.65      4.50  PASS
foreground / surface_alt         10.84      4.50  PASS
muted / background                8.09      3.00  PASS
muted / surface                   7.12      3.00  PASS
muted / surface_alt               6.10      3.00  PASS
ansi[1] / background              5.79      3.00  PASS
ansi[2] / background             11.44      3.00  PASS
ansi[3] / background             13.34      3.00  PASS
ansi[4] / background              5.96      3.00  PASS
ansi[5] / background              6.14      3.00  PASS
ansi[6] / background             10.71      3.00  PASS

$ hue doctor
alacritty: detected no
  ~/.config/alacritty/alacritty.toml: no-target
foot: detected yes
  ~/.config/foot/foot.ini: missing
gtk: detected no
  ~/.config/gtk-3.0/gtk.css: no-target
  ~/.config/gtk-4.0/gtk.css: no-target
kitty: detected yes
  ~/.config/kitty/kitty.conf: missing
hyprland: detected no
  ~/.config/hypr/hyprland.conf: no-target
mako: detected yes
  requirement: unsupported, apply will skip this plugin: mako 1.9 or newer is required for include=; upgrade mako, or add "mako" to disabled in ~/.config/hue/config.toml to stop seeing this. (the installed version could not be established with 'mako --version')
  ~/.config/mako/config: missing
sway: detected yes
  ~/.config/sway/config: missing
waybar: detected yes
  ~/.config/waybar/style.css: missing

$ hue apply red-mountain --dry-run
--- ~/.config/hue/out/foot.ini
+++ ~/.config/hue/out/foot.ini
@@ -0,0 +1,21 @@
+[colors]
+foreground=e2e2e7
+background=121317
+selection-foreground=1b314f
+selection-background=b2c8ed
+regular0=1b1b1b
+regular1=e4677f
+regular2=67e478
+regular3=d4e467
+regular4=6791e4
+regular5=d767e4
+regular6=67d4e4
+regular7=d3d3d3
+bright0=555555
+bright1=f19dad
+bright2=9df1a8
+bright3=e6f19d
+bright4=9db9f1
+bright5=e89df1
+bright6=9de6f1
+bright7=ffffff
[... 115 more diff lines omitted ...]
foot: ok: your [colors] section overrides hue's colours
kitty: ok
sway: ok
waybar: ok
mako: skipped: configuration left untouched: mako 1.9 or newer is required for include=; upgrade mako, or add "mako" to disabled in ~/.config/hue/config.toml to stop seeing this. (the installed version could not be established with 'mako --version')

$ hue apply red-mountain
foot: ok: your [colors] section overrides hue's colours; Open new windows to see changes.
kitty: ok: reloaded
sway: ok: reloaded
waybar: ok: reloaded
mako: skipped: configuration left untouched: mako 1.9 or newer is required for include=; upgrade mako, or add "mako" to disabled in ~/.config/hue/config.toml to stop seeing this. (the installed version could not be established with 'mako --version')

$ hue apply red-mountain --dry-run
foot: ok: your [colors] section overrides hue's colours
kitty: ok
sway: ok
waybar: ok
mako: skipped: configuration left untouched: mako 1.9 or newer is required for include=; upgrade mako, or add "mako" to disabled in ~/.config/hue/config.toml to stop seeing this. (the installed version could not be established with 'mako --version')

$ hue apply red-mountain --only mako
hue: error: mako: configuration left untouched: mako 1.9 or newer is required for include=; upgrade mako, or add "mako" to disabled in ~/.config/hue/config.toml to stop seeing this. (the installed version could not be established with 'mako --version')
[exit 3]

$ hue apply red-mountain --only kitty,mako
kitty: ok: reloaded
mako: skipped: configuration left untouched: mako 1.9 or newer is required for include=; upgrade mako, or add "mako" to disabled in ~/.config/hue/config.toml to stop seeing this. (the installed version could not be established with 'mako --version')
[exit 4]

$ hue apply red-mountain-light --only kitty
kitty: ok: reloaded

$ hue undo
foot: ok: your [colors] section overrides hue's colours; Open new windows to see changes.
kitty: ok: reloaded
sway: ok: reloaded
waybar: ok: reloaded

$ hue restore kitty
kitty: ok: reloaded

$ hue restore
foot: ok: Open new windows to see changes.
sway: ok: reloaded
waybar: ok: reloaded

$ hue doctor --reload
alacritty: detected no
  ~/.config/alacritty/alacritty.toml: no-target
  reload: ok: Alacritty reloads changes when live_config_reload is enabled.
foot: detected yes
  ~/.config/foot/foot.ini: missing
  reload: ok: Open new windows to see changes.
gtk: detected no
  ~/.config/gtk-3.0/gtk.css: no-target
  ~/.config/gtk-4.0/gtk.css: no-target
  reload: ok: Restart GTK apps; libadwaita takes accent and surfaces only.
kitty: detected yes
  ~/.config/kitty/kitty.conf: missing
  reload: ok: reloaded
hyprland: detected no
  ~/.config/hypr/hyprland.conf: no-target
  reload: failed: /bin/sh: 1: hyprctl: not found
mako: detected yes
  requirement: unsupported, apply will skip this plugin: mako 1.9 or newer is required for include=; upgrade mako, or add "mako" to disabled in ~/.config/hue/config.toml to stop seeing this. (the installed version could not be established with 'mako --version')
  ~/.config/mako/config: missing
  reload: ok: reloaded
sway: detected yes
  ~/.config/sway/config: missing
  reload: ok: reloaded
waybar: detected yes
  ~/.config/waybar/style.css: missing
  reload: ok: reloaded

$ hue apply nonexistent
hue: error: Cannot load theme nonexistent: [Errno 2] No such file or directory: '~/.local/share/hue/themes/nonexistent'
[exit 1]

$ hue generate /nonexistent.jpg
hue: error: Cannot read image /nonexistent.jpg: [Errno 2] No such file or directory: '/nonexistent.jpg'
[exit 1]

sandbox configs byte-identical after restore
```
