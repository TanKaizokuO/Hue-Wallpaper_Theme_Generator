"""Small, deterministic sRGB and HSL colour helpers."""

from __future__ import annotations

import colorsys
import re


def hex_to_rgb(h: str) -> tuple[int, int, int]:
    if not isinstance(h, str) or not re.fullmatch(r"#?(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})", h):
        raise ValueError(f"Invalid hex colour: {h!r}")
    value = h.removeprefix("#")
    if len(value) == 3:
        value = "".join(c * 2 for c in value)
    return int(value[0:2], 16), int(value[2:4], 16), int(value[4:6], 16)


def rgb_to_hex(r: float, g: float, b: float) -> str:
    return "#{:02x}{:02x}{:02x}".format(*(max(0, min(255, round(v))) for v in (r, g, b)))


def normalize_hex(h: str) -> str:
    return rgb_to_hex(*hex_to_rgb(h))


def to_hsl(h: str) -> tuple[float, float, float]:
    r, g, b = (v / 255 for v in hex_to_rgb(h))
    hue, lightness, saturation = colorsys.rgb_to_hls(r, g, b)
    return hue * 360, saturation, lightness


def from_hsl(h: float, s: float, lightness: float) -> str:
    rgb = colorsys.hls_to_rgb((h % 360) / 360, max(0, min(1, lightness)), max(0, min(1, s)))
    return rgb_to_hex(*(v * 255 for v in rgb))


def lighten(h: str, n: float) -> str:
    hue, saturation, lightness = to_hsl(h)
    return from_hsl(hue, saturation, lightness + n / 100)


def darken(h: str, n: float) -> str:
    return lighten(h, -n)


def mix(a: str, b: str, t: float) -> str:
    t = max(0, min(1, t))
    return rgb_to_hex(
        *(x * (1 - t) + y * t for x, y in zip(hex_to_rgb(a), hex_to_rgb(b), strict=True))
    )


def relative_luminance(h: str) -> float:
    channels = (v / 255 for v in hex_to_rgb(h))
    linear = (v / 12.92 if v <= 0.04045 else ((v + 0.055) / 1.055) ** 2.4 for v in channels)
    return sum(c * w for c, w in zip(linear, (0.2126, 0.7152, 0.0722), strict=True))


def contrast_ratio(a: str, b: str) -> float:
    x, y = sorted((relative_luminance(a), relative_luminance(b)))
    return (y + 0.05) / (x + 0.05)
