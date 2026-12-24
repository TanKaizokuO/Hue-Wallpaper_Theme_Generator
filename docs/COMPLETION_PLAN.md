# Completion plan and status

This file records the gaps found when `main` (commit 85ba2eb, after the v0.1.0 tag) was audited, and what became of each one on the `finish/completion-gaps` branch. Status values: **done** (fixed and tested, with the commit), **documented** (the behaviour or limit is now written down) and **not done**.

## Baseline at the audit

| Check | Result |
| --- | --- |
| `pytest --cov=hue --cov-fail-under=80` | 246 passed; coverage 93.91%; GUI code excluded from coverage and untested |
| `ruff check` | 32 findings, 24 of 28 files unformatted, no lint configuration |
| `mypy hue` | 35 errors, no type-check configuration |
| CI | Tests on one Python version only; no lint, type check or `.deb` install step |
| Release v0.1.0 | Ships a `.deb`, a wheel and an sdist; the README said there was no `.deb` |
| Behaviour found by hand | mako 1.8 was given an `include=` line it cannot read; CRLF files got LF marker lines; generating the other mode of an image overwrote its theme; a hook conflict printed a raw regex |

## Gaps

| ID | Priority | Gap | Status | Where to look |
| --- | --- | --- | --- | --- |
| H1 | must | mako older than 1.9 was not detected, and hue wrote an unsupported `include=` line | done, 8a4d67d | `hue/core/hooks.py`, `hue/plugins/mako/manifest.toml`, `tests/test_hooks.py` |
| H2 | must | No lint configuration; 32 findings | done, f2bc158, fc9a6e6, ee58447 | `pyproject.toml` |
| H3 | must | No type-check configuration; mypy errors | done, f2bc158 | `pyproject.toml` |
| H4 | must | CI had no lint or type check and one Python version | done, 1210f07 | `.github/workflows/ci.yml` |
| H5 | must | README install section was wrong about the release files; `.deb` install untested | done, 1210f07 (CI installs the `.deb` and runs it); documented, 9b787d7 (README Install). The release notes for the next release still need to be written when it is published | `.github/workflows/ci.yml`, `README.md` |
| H6 | must | README lacked Configuration, Architecture and Limitations | documented, 9b787d7 | `README.md` |
| H7 | must | README commands were incomplete (`--vibrancy`, `doctor --reload`, `hue-gui`, `undo`) | documented, 9b787d7 | `README.md`, `docs/demo.md` |
| H8 | must | Old repository name in URLs; broken AUR packages | done, 1e8875e (URLs follow the repository name; AUR files removed) | `README.md`, `debian/control`, `debian/copyright` |
| H9 | must | The GUI had no tests | done, ab485a4 (smoke tests); 1210f07 (CI job that runs them under a virtual display) | `tests/test_gui.py` |
| H10 | must | SPEC status line and acceptance checklist were out of date | documented, 05b4032. Four checklist items stay unticked because there is no evidence yet; see `SPEC.md` section 11 | `SPEC.md` |
| H11 | nice | Hook conflicts printed the raw regex | done, 8da0bc6 (`refuse_message`) | `hue/core/hooks.py`, `docs/plugin-authoring.md` |
| H12 | nice | Generating dark then light of one image overwrote the first theme | done, d930356 | `hue/core/palette.py` |
| H13 | nice | CRLF files got LF marker lines; mako's include landed between a comment and its section | done, e8dd3c8 | `hue/core/hooks.py` |
| H14 | nice | No end-to-end test over all bundled plugins | done, fc8482a | `tests/test_e2e.py` |
| H15 | nice | Dead code and a build deprecation warning (`tomli` fallback, `preview.svg`, licence table) | done, f2bc158 (`tomli`), ce03f96 (`preview.svg`, licence) | `pyproject.toml`, `hue/core/plugins.py` |
| H16 | nice | The demo showed only the GUI | done: a recorded CLI session was added in 9b787d7 | `docs/demo.md` |
| H17 | nice | `hue-gui` without libadwaita printed a traceback | done, ab485a4 | `hue/gui/__init__.py` |
| H18 | nice | One commit used a personal email address instead of the GitHub noreply address | not done for old commits (history is not rewritten); new commits use the noreply address | none |

## Cuts

- The AUR packaging (`packaging/aur/`) was removed in 1e8875e: it was never published, could not be tested, and the release recipe was broken.
- The unused optional `preview.svg` was removed from the plugin format in ce03f96.

## Verification beyond the test suite

- The CLI session in `docs/demo.md` ran every command in a throwaway home directory with stubbed reload commands. Checksums of the configs were identical before and after `hue restore`.
- A live apply and restore of the sway, waybar, kitty and foot plugins on a Sway desktop left every watched config file and symlink identical to its state before. mako was correctly refused (installed version 1.8).
- 41 wallpapers, each in dark and light and three vibrancy presets (246 themes), all passed the contrast checks.

## Still open

- Hyprland's Lua config was run in a headless container session (see `docs/compositor-acceptance.md`); the older `hyprland.conf` plugin is covered by fixture and golden tests only.
- The GUI's full flow (wallpaper, edit, apply, undo) has no recorded run, and the `.deb` has not been tried on Linux Mint 22.
- The README and release notes should be revisited when a release is published.
