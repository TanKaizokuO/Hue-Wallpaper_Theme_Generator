"""GUI smoke tests: build the pages under a virtual display and drive the core operations.

Skipped when PyGObject, GTK 4, libadwaita or a display is missing. CI sets HUE_REQUIRE_GUI=1 so a
missing GUI stack fails there instead of skipping.
"""

import itertools
import os
import sys
import time

import pytest
from PIL import Image

from hue.core import apply, paths

_IDS = itertools.count()
REQUIRED = os.environ.get("HUE_REQUIRE_GUI") == "1"


def _unavailable(reason):
    if REQUIRED:
        pytest.fail(f"HUE_REQUIRE_GUI=1 but the GUI stack is unusable: {reason}")
    pytest.skip(reason, allow_module_level=True)


try:
    import gi

    gi.require_version("Gtk", "4.0")
    gi.require_version("Adw", "1")
    from gi.repository import Adw, GLib, Gtk
except (ImportError, ValueError) as error:
    _unavailable(str(error))

if not Gtk.init_check():
    _unavailable("no display (run under xvfb-run)")


def pump(condition, timeout=20.0):
    """Run the GLib main context until condition() holds; worker results arrive through it."""
    context = GLib.MainContext.default()
    deadline = time.monotonic() + timeout
    while not condition():
        assert time.monotonic() < deadline, "timed out waiting for the GUI"
        if not context.iteration(False):
            time.sleep(0.005)


@pytest.fixture
def gui(fake_home, fake_bin):
    from hue.gui.app import HueApplication

    pictures = fake_home / "Pictures"
    pictures.mkdir()
    Image.new("RGB", (48, 48), "#c88050").save(pictures / "sunset.png")
    fake_bin("kitty")
    app = HueApplication()
    # Several apps are built in one process; a shared application id would collide on the bus.
    app.set_application_id(f"io.github.tankaizokuo.HueTest{next(_IDS)}")
    app.register(None)
    app.activate()
    yield app
    for window in list(Gtk.Window.list_toplevels()):
        window.destroy()


def first_wallpaper_button(app):
    child = app.home.grid.get_first_child()
    return child.get_child() if child else None


def test_pages_are_built_and_list_wallpapers(gui):
    assert isinstance(gui.window, Adw.ApplicationWindow)
    assert gui.stack.get_visible_child_name() == "home"
    pump(lambda: first_wallpaper_button(gui) is not None)
    assert gui.stack.get_child_by_name("editor") is gui.editor


def test_generate_apply_and_undo(gui, fake_home):
    messages = []
    gui.toast = messages.append
    pump(lambda: first_wallpaper_button(gui) is not None)

    first_wallpaper_button(gui).emit("clicked")
    pump(lambda: gui.theme is not None)
    assert gui.theme.mode == "dark"
    assert gui.stack.get_visible_child_name() == "editor"
    assert gui.editor.title.get_label() == gui.theme.name

    def apply_selected():
        gui.show_apply()
        window = next(w for w in Gtk.Window.list_toplevels() if w.get_title() == "Apply theme")
        pump(lambda: window.button.get_sensitive())
        assert list(window.choices) == ["kitty"]
        window.button.emit("clicked")
        pump(lambda: window.status.get_label() == "Apply complete")
        window.destroy()

    apply_selected()
    output = paths.out_dir() / "kitty.conf"
    dark = output.read_text()
    assert "include" in (fake_home / ".config/kitty/kitty.conf").read_text()

    # Switching to light mode regenerates from the same wallpaper.
    gui.editor.mode.set_active(True)
    pump(lambda: gui.theme.mode == "light")
    apply_selected()
    assert output.read_text() != dark

    gui.undo()
    pump(lambda: "Undo complete" in messages)
    assert output.read_text() == dark
    assert len(apply.journal_entries()) == 3


def test_settings_window_lists_detected_plugins(gui):
    from hue.gui.pages import SettingsWindow

    window = SettingsWindow(gui)
    window.present()
    pump(lambda: window.plugin_group.get_first_child() is not None)
    window.destroy()


def test_gui_entry_point_reports_missing_libadwaita(monkeypatch, capsys):
    import hue.gui

    monkeypatch.setitem(sys.modules, "hue.gui.app", None)
    assert hue.gui.main() == 1
    err = capsys.readouterr().err
    assert err.startswith("hue-gui: error:") and err.count("\n") == 1
