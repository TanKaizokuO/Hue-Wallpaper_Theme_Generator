# GUI demo and `.deb` check on Linux Mint 22

Both runs below were made on 2026-12-24 in Docker containers, on a virtual display. No desktop session, compositor or themed app was running. hue was installed from a `.deb` built from commit `d23f3cb` the way CI builds it, in an Ubuntu 24.04 container.

The containers started from `linuxmintd/mint22-amd64` (digest `sha256:34ff53d1…cae1f`), which uses Mint's `wilma` package repositories but carries Ubuntu's `base-files`. Before hue was installed, Mint's `base-files` and `mint-info-cinnamon` were installed, after which `/etc/os-release` read `Linux Mint 22 (Wilma)`.

## GUI: choose a wallpaper, edit a colour, apply, undo

![hue-gui: choose a wallpaper, change the accent colour, apply to four apps, undo](gui-demo.gif)

`hue-gui` ran as an ordinary user under Xvfb with Openbox, in a throwaway home directory holding sample Sway, Waybar, kitty and foot configs. All input was X11 pointer events sent with `xdotool`.

`hue undo` goes back to the previous theme, so it needs one. Before the window opened, a theme from the other sample wallpaper was applied with `hue apply`. In the window: choose the sunset wallpaper, change the accent colour, apply to all four apps, then press **Undo** on the toast.

Checksums of the four configs and hue's four generated files:

- after apply: the four generated files had changed, and each contained the edited colour; the four configs, already hooked by the earlier apply, had not changed
- after undo: all eight files were byte-identical to before the apply

`hue-gui` wrote no traceback and no GTK warning. Its only stderr output was two `libEGL` messages saying the virtual display has no DRI3.

**The first apply cannot be undone this way.** In a home that hue had never themed, pressing **Undo** after the first apply showed `no previous theme to apply` and left the theme in place. **Settings → Restore my original look** then returned all four configs byte for byte.

This behaviour changed after the run: undoing the first apply now restores your original files.

The Undo button is on a toast that disappears after a few seconds; resting the pointer on it keeps it open.

## Installing the `.deb`

In a second container, `apt install ./hue-theme_0.1.1_all.deb` pulled GTK 4.14.5, libadwaita 1.5.0, Jinja2 and Pillow from the configured Mint and Ubuntu repositories. As a user without sudo:

- `hue --version`, `hue list plugins` and `hue generate` ran
- `hue apply`, a second `hue apply`, `hue undo` and `hue restore` ran against sample configs, and `restore` returned them byte for byte
- `hue-gui` opened its window

`apt remove hue-theme` then removed every file the package owned, and `apt-get check` and `dpkg --audit` reported no problems. The user's saved themes and hue directories stay in the home directory.

## What this does not show

- A real Linux Mint desktop: the container has no Cinnamon session, login, application menu or GPU.
- Live recolouring: no themed app was running, so every reload reported `not running`.
- Drag and drop, adding wallpaper folders and the light-mode switch were not exercised.
