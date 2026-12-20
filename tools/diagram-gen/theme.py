"""Semantic Light and Dark color palettes and typography helpers."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Dict

FONT_SANS = (
    "Inter, -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, "
    "'Helvetica Neue', Arial, sans-serif"
)
FONT_MONO = "'JetBrains Mono', 'SF Mono', Consolas, Menlo, monospace"


@dataclass(frozen=True)
class PaletteStyle:
    fill: str
    header_fill: str
    stroke: str
    header_text: str
    body_text: str
    pill_bg: str
    arrow: str


@dataclass(frozen=True)
class Theme:
    name: str
    bg: str
    border: str
    title: str
    subtitle: str
    text: str
    muted: str
    divider: str
    shadow_color: str
    shadow_opacity: str
    label_bg: str
    label_border: str
    palettes: Dict[str, PaletteStyle]

    def palette(self, key: str) -> PaletteStyle:
        return self.palettes.get(key, self.palettes["slate"])


LIGHT_THEME = Theme(
    name="light",
    bg="#ffffff",
    border="#e2e8f0",
    title="#0f172a",
    subtitle="#64748b",
    text="#1e293b",
    muted="#475569",
    divider="#e2e8f0",
    shadow_color="#0f172a",
    shadow_opacity="0.07",
    label_bg="#ffffff",
    label_border="#cbd5e1",
    palettes={
        "indigo": PaletteStyle("#eef2ff", "#e0e7ff", "#6366f1", "#3730a3", "#1e293b", "#ffffff", "#4f46e5"),
        "blue": PaletteStyle("#eff6ff", "#dbeafe", "#3b82f6", "#1e40af", "#1e293b", "#ffffff", "#2563eb"),
        "teal": PaletteStyle("#f0fdfa", "#ccfbf1", "#14b8a6", "#115e59", "#1e293b", "#ffffff", "#0d9488"),
        "amber": PaletteStyle("#fffbeb", "#fef3c7", "#f59e0b", "#92400e", "#1e293b", "#ffffff", "#d97706"),
        "emerald": PaletteStyle("#ecfdf5", "#d1fae5", "#10b981", "#065f46", "#1e293b", "#ffffff", "#059669"),
        "purple": PaletteStyle("#faf5ff", "#f3e8ff", "#a855f7", "#6b21a8", "#1e293b", "#ffffff", "#9333ea"),
        "rose": PaletteStyle("#fff1f2", "#ffe4e6", "#f43f5e", "#9f1239", "#1e293b", "#ffffff", "#e11d48"),
        "slate": PaletteStyle("#f8fafc", "#e2e8f0", "#64748b", "#334155", "#1e293b", "#ffffff", "#475569"),
    },
)

DARK_THEME = Theme(
    name="dark",
    bg="#0f172a",
    border="#334155",
    title="#f8fafc",
    subtitle="#94a3b8",
    text="#e2e8f0",
    muted="#cbd5e1",
    divider="#334155",
    shadow_color="#000000",
    shadow_opacity="0.40",
    label_bg="#1e293b",
    label_border="#475569",
    palettes={
        "indigo": PaletteStyle("#1e1b4b", "#312e81", "#818cf8", "#e0e7ff", "#e2e8f0", "#0f172a", "#818cf8"),
        "blue": PaletteStyle("#172554", "#1e3a8a", "#60a5fa", "#dbeafe", "#e2e8f0", "#0f172a", "#60a5fa"),
        "teal": PaletteStyle("#042f2e", "#115e59", "#2dd4bf", "#ccfbf1", "#e2e8f0", "#0f172a", "#2dd4bf"),
        "amber": PaletteStyle("#271a03", "#78350f", "#fbbf24", "#fef3c7", "#e2e8f0", "#0f172a", "#fbbf24"),
        "emerald": PaletteStyle("#022c22", "#065f46", "#34d399", "#d1fae5", "#e2e8f0", "#0f172a", "#34d399"),
        "purple": PaletteStyle("#2e1065", "#581c87", "#c084fc", "#f3e8ff", "#e2e8f0", "#0f172a", "#c084fc"),
        "rose": PaletteStyle("#2c0a14", "#881337", "#fb7185", "#ffe4e6", "#e2e8f0", "#0f172a", "#fb7185"),
        "slate": PaletteStyle("#1e293b", "#334155", "#94a3b8", "#f1f5f9", "#cbd5e1", "#0f172a", "#94a3b8"),
    },
)

THEMES = {"light": LIGHT_THEME, "dark": DARK_THEME}


def estimate_text_width(text: str, font_size: float, mono: bool = False) -> float:
    """Conservative pixel width estimator preventing box overflow."""
    if not text:
        return 0.0
    factor = 0.62 if mono else 0.56
    total = 0.0
    for ch in text:
        code = ord(ch)
        if code > 0x2E7F:
            total += font_size * 1.02
        elif ch in "WM@%#":
            total += font_size * (factor + 0.16)
        elif ch in "ilI1.,|:;'! ":
            total += font_size * (factor - 0.16 if not mono else factor)
        elif ch.isupper():
            total += font_size * (factor + 0.08 if not mono else factor)
        else:
            total += font_size * factor
    return total


def wrap_text(text: str, max_width: float, font_size: float, mono: bool = False) -> list[str]:
    """Word-wrap text conservatively to fit within max_width pixels."""
    if not text:
        return []
    if estimate_text_width(text, font_size, mono=mono) <= max_width:
        return [text]
    words = text.split()
    lines: list[str] = []
    current = ""
    for word in words:
        candidate = f"{current} {word}".strip()
        if current and estimate_text_width(candidate, font_size, mono=mono) > max_width:
            lines.append(current)
            current = word
        else:
            current = candidate
    if current:
        lines.append(current)
    return lines or [text]
