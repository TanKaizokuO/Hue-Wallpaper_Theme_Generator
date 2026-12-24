"""All bundled plugins applied to a realistic fixture HOME, then restored byte for byte."""

import os
import stat
from dataclasses import replace

import pytest

from hue.core import apply as engine
from hue.core import paths
from hue.core.config import Config
from hue.core.plugins import load_plugin
from hue.core.render import render

HOME_FILES = {
    # Plain, with an existing [general] table and an unrelated section.
    ".config/alacritty/alacritty.toml": (
        b"[window]\nopacity = 0.95\n\n[general]\nlive_config_reload = true\n\n[font]\nsize = 11.0\n"
    ),
    # CRLF file with a leading comment and a [colors] section that hue must warn about.
    ".config/foot/foot.ini": (
        b"# foot\r\nfont=monospace:size=11\r\n\r\n# colours\r\n[colors]\r\nbackground=000000\r\n"
    ),
    ".config/gtk-3.0/gtk.css": b"/* mine */\n@define-color accent_color #123456;\n",
    ".config/gtk-3.0/settings.ini": b"[Settings]\ngtk-application-prefer-dark-theme=1\n",
    ".config/hypr/hyprland.conf": (
        b"monitor=,preferred,auto,1\nsource = ~/.config/hypr/binds.conf\n"
    ),
    ".config/hypr/hyprland.lua": b"hl.config({ general = { border_size = 2 } })\n",
    ".config/hypr/binds.conf": b"bind = SUPER, Q, killactive\n",
    # No trailing newline.
    ".config/kitty/kitty.conf": b"font_size 11\nbackground_opacity 0.9",
    # mako: a comment attached to a section, CRLF line endings.
    ".config/mako/config": (
        b"font=monospace 10\r\n\r\n# critical notifications\r\n"
        b"[urgency=high]\r\ntext-color=#ff0000\r\n"
    ),
    ".config/sway/config": (
        b"set $mod Mod4\ninclude /etc/sway/config.d/*\nbindsym $mod+Return exec foot\n"
    ),
    ".config/waybar/style.css": b"* { font-size: 13px; }\n",
    "dotfiles/gtk4.css": b"/* kept in a dotfiles repo */\nwindow { padding: 2px; }\n",
}
HUE_DIRS = (".config/hue", ".local/share/hue", ".local/state/hue")


@pytest.fixture
def realistic_home(fake_home):
    for relative, content in HOME_FILES.items():
        path = fake_home / relative
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
    for relative in (".config/gtk-4.0", ".local/share", ".local/state"):
        (fake_home / relative).mkdir(parents=True, exist_ok=True)
    # A symlinked dotfile that stays inside HOME.
    (fake_home / ".config/gtk-4.0/gtk.css").symlink_to(fake_home / "dotfiles/gtk4.css")
    (fake_home / ".config/hypr/hyprland.conf").chmod(0o600)
    return fake_home


def snapshot(home):
    state = {}
    for path in sorted(home.rglob("*")):
        relative = path.relative_to(home).as_posix()
        if any(relative == d or relative.startswith(d + "/") for d in HUE_DIRS):
            continue
        mode = stat.S_IMODE(path.lstat().st_mode)
        if path.is_symlink():
            state[relative] = ("link", os.readlink(path))
        elif path.is_dir():
            state[relative] = ("dir", mode)
        else:
            state[relative] = ("file", mode, path.read_bytes())
    return state


def runner(command, timeout):
    # Every command succeeds, including mako's include= probe; nothing is executed.
    return 0, ""


def test_all_bundled_plugins_apply_and_restore_byte_for_byte(realistic_home, theme):
    original = snapshot(realistic_home)
    config = Config()
    configured = engine.configured_plugins(config)

    dry = engine.apply(theme, dry_run=True, config=config, runner=runner)
    assert snapshot(realistic_home) == original
    ids = {r.id for r in dry.results}
    assert ids == {
        "alacritty",
        "foot",
        "gtk",
        "hyprland",
        "hyprland-lua",
        "kitty",
        "mako",
        "sway",
        "waybar",
    }

    result = engine.apply(theme, config=config, runner=runner)
    assert {r.id: r.status for r in result.results} == dict.fromkeys(ids, "ok")
    assert result.exit_code == 0
    applied = snapshot(realistic_home)
    assert applied != original
    for name in ids:
        assert configured[name].output_path.is_file(), name

    # The symlink survives and the hook is written into its referent.
    link = realistic_home / ".config/gtk-4.0/gtk.css"
    assert link.is_symlink()
    assert b">>> hue >>>" in (realistic_home / "dotfiles/gtk4.css").read_bytes()
    # CRLF files keep CRLF; the mako include sits above the section's comment.
    for relative in (".config/foot/foot.ini", ".config/mako/config"):
        data = (realistic_home / relative).read_bytes()
        assert data.count(b"\n") == data.count(b"\r\n"), relative
    mako = (realistic_home / ".config/mako/config").read_bytes()
    assert mako.index(b"include=") < mako.index(b"# critical notifications")
    messages = " ".join(r.message for r in result.results if r.id == "foot")
    assert "[colors] section overrides" in messages

    # Repeating the apply, and dry-running it, change nothing.
    assert engine.apply(theme, dry_run=True, config=config, runner=runner).diff == ""
    again = engine.apply(theme, config=config, runner=runner)
    assert again.diff == ""
    assert snapshot(realistic_home) == applied

    # A second theme, then undo, then a full restore.
    second = replace(theme, name="Second", colors={**theme.colors, "background": "#102030"})
    engine.apply(second, config=config, runner=runner)
    assert engine.undo(runner=runner).theme == theme.slug
    results = engine.restore(runner=runner)
    assert {r.id for r in results} == ids
    assert snapshot(realistic_home) == original
    assert not list(paths.out_dir().glob("*"))


def test_undoing_the_first_apply_returns_every_bundled_config(realistic_home, theme):
    original = snapshot(realistic_home)
    engine.apply(theme, config=Config(), runner=runner)
    assert engine.undo(runner=runner).theme is None
    assert snapshot(realistic_home) == original
    assert not list(paths.out_dir().glob("*"))


def test_mako_is_skipped_but_everything_else_applies_and_restores(realistic_home, theme):
    original = snapshot(realistic_home)

    def old_mako(command, timeout):
        return (1, "") if "mako -c" in command else (0, "")

    result = engine.apply(theme, config=Config(), runner=old_mako)
    statuses = {r.id: r.status for r in result.results}
    assert statuses.pop("mako") == "skipped"
    assert set(statuses.values()) == {"ok"} and len(statuses) == 8
    assert (realistic_home / ".config/mako/config").read_bytes() == HOME_FILES[
        ".config/mako/config"
    ]
    assert not (paths.out_dir() / "mako.conf").exists()
    second = replace(theme, name="Second", colors={**theme.colors, "background": "#102030"})
    engine.apply(second, config=Config(), runner=old_mako)
    assert engine.undo(runner=old_mako).theme == theme.slug
    engine.restore(runner=old_mako)
    assert snapshot(realistic_home) == original


def test_missing_hook_target_is_reported_instead_of_a_silent_ok(fake_home, theme, monkeypatch):
    plugin = load_plugin(paths.bundled_plugins_dir() / "waybar")
    monkeypatch.setattr(engine, "is_detected", lambda plugin: True)
    result = engine.apply(theme, plugins={"waybar": plugin}, config=Config(), runner=runner)
    assert "~/.config/waybar/style.css does not exist" in result.results[0].message
    assert "nothing hooked" in result.results[0].message
    engine.restore(runner=runner)


def test_waybar_rules_outrank_the_same_selectors_in_a_users_stylesheet(theme):
    css = render(load_plugin(paths.bundled_plugins_dir() / "waybar"), theme)
    assert "window#waybar#waybar {" in css
    assert "#workspaces#workspaces button.focused" in css
