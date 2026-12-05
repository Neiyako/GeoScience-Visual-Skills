"""Color science primitives used across GSVI.

Implements sRGB <-> CIELAB (D65), WCAG relative luminance and contrast,
and Machado et al. (2009) color-vision-deficiency simulation.

References
----------
WCAG 2.2, https://www.w3.org/TR/WCAG22/#dfn-relative-luminance
Machado, Oliveira & Fernandes (2009), A Physiologically-based Model for
Simulation of Color Vision Deficiency, IEEE TVCG 15(6).
"""
from __future__ import annotations

import re

import numpy as np

__all__ = [
    "hex_to_rgb",
    "rgb_to_hex",
    "srgb_to_linear",
    "linear_to_srgb",
    "rgb_to_lab",
    "lab_to_rgb",
    "delta_e76",
    "relative_luminance",
    "contrast_ratio",
    "best_text_color",
    "cvd_simulate",
    "is_hex_color",
]

_HEX_RE = re.compile(r"^#(?:[0-9a-fA-F]{3}|[0-9a-fA-F]{6})$")

# Severity-1.0 matrices, applied to linear sRGB (Machado et al. 2009).
_MACHADO = {
    "protanopia": np.array(
        [
            [0.152286, 1.052583, -0.204868],
            [0.114503, 0.786281, 0.099216],
            [-0.003882, -0.048116, 1.051998],
        ]
    ),
    "deuteranopia": np.array(
        [
            [0.367322, 0.860646, -0.227968],
            [0.280085, 0.672501, 0.047413],
            [-0.011820, 0.042940, 0.968881],
        ]
    ),
    "tritanopia": np.array(
        [
            [1.255528, -0.076749, -0.178779],
            [-0.078411, 0.930809, 0.147602],
            [0.004733, 0.691367, 0.303900],
        ]
    ),
}

_RGB2XYZ = np.array(
    [
        [0.4124564, 0.3575761, 0.1804375],
        [0.2126729, 0.7151522, 0.0721750],
        [0.0193339, 0.1191920, 0.9503041],
    ]
)
_XYZ2RGB = np.linalg.inv(_RGB2XYZ)
_WHITE_D65 = np.array([0.95047, 1.00000, 1.08883])


def is_hex_color(value: str) -> bool:
    return bool(isinstance(value, str) and _HEX_RE.match(value.strip()))


def hex_to_rgb(value: str) -> np.ndarray:
    """Return a float RGB array in [0, 1] from #rgb or #rrggbb."""
    value = value.strip()
    if not is_hex_color(value):
        raise ValueError(f"invalid hex color: {value!r}")
    h = value[1:]
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
    return np.array([int(h[i : i + 2], 16) for i in (0, 2, 4)], dtype=float) / 255.0


def rgb_to_hex(rgb) -> str:
    rgb = np.clip(np.asarray(rgb, dtype=float), 0.0, 1.0)
    return "#" + "".join(f"{int(round(c * 255)):02x}" for c in rgb[:3])


def srgb_to_linear(rgb):
    rgb = np.clip(np.asarray(rgb, dtype=float), 0.0, 1.0)
    return np.where(rgb <= 0.04045, rgb / 12.92, ((rgb + 0.055) / 1.055) ** 2.4)


def linear_to_srgb(linear):
    linear = np.clip(np.asarray(linear, dtype=float), 0.0, 1.0)
    return np.where(
        linear <= 0.0031308,
        linear * 12.92,
        1.055 * np.power(linear, 1.0 / 2.4) - 0.055,
    )


def rgb_to_lab(rgb):
    """Convert sRGB in [0,1] (..., 3) to CIELAB D65."""
    rgb = np.asarray(rgb, dtype=float)
    if rgb.shape[-1] != 3:
        raise ValueError("last dimension must be 3")
    linear = srgb_to_linear(rgb)
    xyz = linear @ _RGB2XYZ.T
    t = xyz / _WHITE_D65
    delta = 6.0 / 29.0
    f = np.where(t > delta**3, np.cbrt(t), t / (3 * delta**2) + 4.0 / 29.0)
    L = 116.0 * f[..., 1] - 16.0
    a = 500.0 * (f[..., 0] - f[..., 1])
    b = 200.0 * (f[..., 1] - f[..., 2])
    return np.stack([L, a, b], axis=-1)


def lab_to_rgb(lab):
    """Convert CIELAB D65 to sRGB in [0,1] (clipped to gamut)."""
    lab = np.asarray(lab, dtype=float)
    L, a, b = lab[..., 0], lab[..., 1], lab[..., 2]
    fy = (L + 16.0) / 116.0
    fx = fy + a / 500.0
    fz = fy - b / 200.0
    delta = 6.0 / 29.0
    fx3, fy3, fz3 = fx**3, fy**3, fz**3

    def inv(f, f3):
        return np.where(f3 > delta**3, f3, 3 * delta**2 * (f - 4.0 / 29.0))

    xyz = np.stack([inv(fx, fx3), inv(fy, fy3), inv(fz, fz3)], axis=-1) * _WHITE_D65
    linear = xyz @ _XYZ2RGB.T
    return np.clip(linear_to_srgb(linear), 0.0, 1.0)


def delta_e76(lab1, lab2):
    """CIE76 color difference (Euclidean distance in Lab)."""
    lab1 = np.asarray(lab1, dtype=float)
    lab2 = np.asarray(lab2, dtype=float)
    return np.sqrt(np.sum((lab1 - lab2) ** 2, axis=-1))


def relative_luminance(rgb) -> float:
    """WCAG relative luminance of an sRGB color."""
    lin = srgb_to_linear(np.asarray(rgb, dtype=float))
    return float(np.dot(lin[:3], np.array([0.2126, 0.7152, 0.0722])))


def contrast_ratio(rgb1, rgb2) -> float:
    """WCAG contrast ratio (1..21)."""
    l1 = relative_luminance(rgb1)
    l2 = relative_luminance(rgb2)
    hi, lo = max(l1, l2), min(l1, l2)
    return (hi + 0.05) / (lo + 0.05)


def best_text_color(background) -> str:
    """Return #ffffff or #111111, whichever has higher WCAG contrast."""
    bg = np.asarray(background, dtype=float)
    white = np.array([1.0, 1.0, 1.0])
    ink = np.array([0x11 / 255.0, 0x11 / 255.0, 0x11 / 255.0])
    return "#ffffff" if contrast_ratio(bg, white) >= contrast_ratio(bg, ink) else "#111111"


def cvd_simulate(rgb, kind: str = "deuteranopia", severity: float = 1.0):
    """Simulate color-vision deficiency on sRGB colors.

    kind: protanopia | deuteranopia | tritanopia
    severity: 0 (normal) .. 1 (full dichromacy), interpolated linearly.
    """
    kind = kind.lower()
    if kind not in _MACHADO:
        raise ValueError(f"kind must be one of {sorted(_MACHADO)}")
    rgb = np.clip(np.asarray(rgb, dtype=float), 0.0, 1.0)
    if not 0.0 <= severity <= 1.0:
        raise ValueError("severity must be in [0, 1]")
    matrix = np.eye(3) + severity * (_MACHADO[kind] - np.eye(3))
    linear = srgb_to_linear(rgb)
    converted = linear @ matrix.T
    return np.clip(linear_to_srgb(converted), 0.0, 1.0)
