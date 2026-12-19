"""GTK application entry point."""

import sys


def main() -> int:
    try:
        from .app import main as run
    except (ImportError, ValueError) as exc:
        # Missing PyGObject, GTK 4 or libadwaita typelibs: no traceback for a plain install gap.
        print(
            f"hue-gui: error: GTK 4 and libadwaita 1 are required ({exc}); "
            "install python3-gi, gir1.2-gtk-4.0 and gir1.2-adw-1",
            file=sys.stderr,
        )
        return 1
    return run()
