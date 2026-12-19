"""Extract deterministic, readable themes from wallpaper images."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from PIL import Image, UnidentifiedImageError

from .color import from_hsl, rgb_to_hex, to_hsl
from .palette import Theme, enforce_contrast


class ExtractError(Exception):
    """Wallpaper could not be read."""


def _open_image(image: str | Path) -> tuple[Path, Image.Image]:
    path = Path(image).expanduser().resolve()
    try:
        with Image.open(path) as source:
            source.thumbnail((128, 128))
            return path, source.convert("RGB")
    except (OSError, ValueError, UnidentifiedImageError) as exc:
        raise ExtractError(f"Cannot read image {path}: {exc}") from exc


def _material_seed(image: Image.Image) -> str:
    from materialyoucolor.quantize import QuantizeCelebi
    from materialyoucolor.score.score import Score, ScoreOptions

    raw = image.tobytes()  # RGB; getdata() is deprecated in Pillow >= 12
    pixels = [(raw[i], raw[i + 1], raw[i + 2], 255) for i in range(0, len(raw), 3)]
    populations = QuantizeCelebi(pixels, 128)
    argb = Score.score(populations, ScoreOptions(filter=False))[0]
    return f"#{argb & 0xFFFFFF:06x}"


def _fallback_seed(image: Image.Image) -> str:
    quantized = image.quantize(colors=16, method=Image.Quantize.MEDIANCUT, kmeans=3)
    counts: list[tuple[int, Any]] = quantized.getcolors() or []
    palette = quantized.getpalette() or [0, 0, 0]
    _, index = max(counts, key=lambda item: (item[0], -item[1]))
    return rgb_to_hex(*palette[index * 3 : index * 3 + 3])


def seed_color(image: str | Path) -> str:
    _, thumbnail = _open_image(image)
    try:
        return _material_seed(thumbnail)
    except Exception:  # materialyoucolor missing or failing: use the Pillow fallback
        pass
    return _fallback_seed(thumbnail)


def _material_roles(seed: str, mode: str, vibrancy: str) -> dict[str, str]:
    from materialyoucolor.hct.hct import Hct
    from materialyoucolor.palettes.tonal_palette import TonalPalette
    from materialyoucolor.scheme.scheme_neutral import SchemeNeutral
    from materialyoucolor.scheme.scheme_tonal_spot import SchemeTonalSpot
    from materialyoucolor.scheme.scheme_vibrant import SchemeVibrant

    scheme_class = {"material": SchemeTonalSpot, "vivid": SchemeVibrant, "muted": SchemeNeutral}[
        vibrancy
    ]
    scheme = scheme_class(Hct.from_int(0xFF000000 | int(seed[1:], 16)), mode == "dark", 0.0)
    neutral = scheme.neutral_palette
    variant = scheme.neutral_variant_palette
    primary = scheme.primary_palette
    error = scheme.error_palette
    warning = TonalPalette.from_hue_and_chroma(85, 60)
    success = TonalPalette.from_hue_and_chroma(145, 55)

    def tone(palette, value):
        return f"#{palette.tone(value) & 0xFFFFFF:06x}"

    if mode == "dark":
        return {
            "background": tone(neutral, 6),
            "surface": tone(neutral, 12),
            "surface_alt": tone(variant, 18),
            "foreground": tone(neutral, 90),
            "muted": tone(variant, 70),
            "accent": tone(primary, 80),
            "accent_fg": tone(primary, 20),
            "border": tone(variant, 35),
            "error": tone(error, 80),
            "warning": tone(warning, 80),
            "success": tone(success, 80),
        }
    return {
        "background": tone(neutral, 98),
        "surface": tone(neutral, 94),
        "surface_alt": tone(variant, 90),
        "foreground": tone(neutral, 10),
        "muted": tone(variant, 35),
        "accent": tone(primary, 40),
        "accent_fg": tone(primary, 100),
        "border": tone(variant, 65),
        "error": tone(error, 40),
        "warning": tone(warning, 40),
        "success": tone(success, 40),
    }


def _fallback_roles(seed: str, mode: str, vibrancy: str) -> dict[str, str]:
    hue, saturation, _ = to_hsl(seed)
    saturation = {"material": max(0.35, saturation), "vivid": max(0.75, saturation), "muted": 0.25}[
        vibrancy
    ]

    def color(s, lightness):
        return from_hsl(hue, s, lightness)

    if mode == "dark":
        return {
            "background": color(0.12, 0.06),
            "surface": color(0.12, 0.11),
            "surface_alt": color(0.14, 0.16),
            "foreground": color(0.1, 0.9),
            "muted": color(0.1, 0.7),
            "accent": color(saturation, 0.7),
            "accent_fg": color(saturation, 0.12),
            "border": color(0.14, 0.3),
            "error": from_hsl(0, 0.7, 0.7),
            "warning": from_hsl(55, 0.8, 0.7),
            "success": from_hsl(120, 0.5, 0.7),
        }
    return {
        "background": color(0.12, 0.98),
        "surface": color(0.12, 0.94),
        "surface_alt": color(0.14, 0.89),
        "foreground": color(0.1, 0.1),
        "muted": color(0.1, 0.3),
        "accent": color(saturation, 0.35),
        "accent_fg": color(saturation, 0.98),
        "border": color(0.14, 0.6),
        "error": from_hsl(0, 0.7, 0.35),
        "warning": from_hsl(45, 0.8, 0.3),
        "success": from_hsl(120, 0.5, 0.3),
    }


def _ansi(seed: str, mode: str) -> list[str]:
    seed_hue, _, _ = to_hsl(seed)

    def tint(h):
        return (h + ((seed_hue - h + 180) % 360 - 180) * 0.08) % 360

    hues = (0, 120, 55, 220, 300, 185)
    normal_lightness = 0.65 if mode == "dark" else 0.32
    bright_lightness = 0.78 if mode == "dark" else 0.42
    normal = [from_hsl(tint(h), 0.7, normal_lightness) for h in hues]
    bright = [from_hsl(tint(h), 0.75, bright_lightness) for h in hues]
    neutrals = (
        ("#1b1b1b", "#d3d3d3", "#555555", "#ffffff")
        if mode == "dark"
        else ("#e8e8e8", "#353535", "#aaaaaa", "#000000")
    )
    return [neutrals[0], *normal, neutrals[1], neutrals[2], *bright, neutrals[3]]


def extract(
    image: str | Path, mode: str = "dark", name: str | None = None, vibrancy: str = "material"
) -> Theme:
    if mode not in ("dark", "light"):
        raise ValueError("Mode must be dark or light")
    if vibrancy not in ("material", "vivid", "muted"):
        raise ValueError("Vibrancy must be material, vivid, or muted")
    path, thumbnail = _open_image(image)
    try:
        seed = _material_seed(thumbnail)
        colors = _material_roles(seed, mode, vibrancy)
    except Exception:  # materialyoucolor missing or failing: use the Pillow fallback
        seed = _fallback_seed(thumbnail)
        colors = _fallback_roles(seed, mode, vibrancy)
    return enforce_contrast(
        Theme(
            name or path.stem.replace("_", " ").replace("-", " ").title(),
            mode,
            colors,
            _ansi(seed, mode),
            str(path),
        )
    )
