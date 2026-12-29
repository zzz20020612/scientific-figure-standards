"""Reusable house style helpers for scientific figures.

Copy or import this module in local projects when applying the user's figure
standards. Keep functions small and explicit so project scripts can adapt them.
"""

from __future__ import annotations

from functools import lru_cache
from pathlib import Path
from tempfile import TemporaryDirectory
from typing import Iterable, Mapping

import matplotlib as mpl
import matplotlib.pyplot as plt
from matplotlib import font_manager
from matplotlib.text import Text
from matplotlib.colors import LinearSegmentedColormap


POLLUTANT_COLORS: Mapping[str, str] = {
    "WW": "#46788E",
    "water": "#46788E",
    "COD": "#78B7C9",
    "TN": "#F6E093",
    "TP": "#E58B7B",
}

DATASET_COLORS: Mapping[str, str] = {
    "Train": "#3769b1",
    "Test": "#d6221b",
}

SCENARIO_COLORS = ["#3182bd", "#9ecae1", "#fd8d3c", "#3769b1"]

SHAP_RAMP = [
    "#067FB8",
    "#4C93BD",
    "#9AC2DB",
    "#BCD6E5",
    "#FDE6DE",
    "#F1B4A1",
    "#E38C7B",
    "#D26872",
]

SUBMISSION_FORMATS = ("png", "tiff", "pdf")


def mm_to_inch(mm: float) -> float:
    """Convert millimeters to inches for final-size submission figures."""
    return mm / 25.4


ENGLISH_FONTS = ("Arial", "Helvetica", "DejaVu Sans")
# Portable fallback suggestions, not a fixed project-specific Chinese font mandate.
CHINESE_FONTS = ("Microsoft YaHei", "Noto Sans CJK SC", "Source Han Sans SC",
                 "PingFang SC", "SimHei", "SimSun")


def localized(language: str, en, zh):
    """Select built-in display strings without changing data/category keys."""
    if language not in {"en", "zh"}:
        raise ValueError("language must be 'en' or 'zh'")
    return en if language == "en" else zh


@lru_cache(maxsize=1)
def _register_noto_sc():
    """Use the SC faces when Matplotlib sees only the first face in Noto's TTC."""
    from fontTools.ttLib import TTCollection

    directory = TemporaryDirectory(prefix="figure-font-")
    sources = {Path(f.fname) for f in font_manager.fontManager.ttflist
               if f.name.startswith("Noto Sans CJK") and Path(f.fname).suffix.lower() == ".ttc"}
    for path in sorted(sources):
        with TTCollection(path, lazy=True) as collection:
            for face in collection.fonts:
                if face["name"].getDebugName(1) == "Noto Sans CJK SC":
                    target = Path(directory.name) / (path.stem + ".otf")
                    face.save(target)
                    font_manager.fontManager.addfont(str(target))
                    break
    # Keep temporary faces available throughout rendering, including PDF export.
    return directory


def _chinese_families(override):
    candidates = (override,) if override else CHINESE_FONTS
    installed = {f.name for f in font_manager.fontManager.ttflist}
    if not installed.intersection(candidates) and "Noto Sans CJK SC" in candidates:
        _register_noto_sc()
        installed = {f.name for f in font_manager.fontManager.ttflist}
    for family in candidates:
        if family not in installed:
            continue
        path = font_manager.findfont(font_manager.FontProperties(family=[family]),
                                     fallback_to_default=False)
        face = font_manager.get_font(path)
        if all(face.get_char_index(ord(c)) for c in "中文地图"):
            # A list of concrete families allows per-glyph fallback in mixed labels.
            latin = next(name for name in ENGLISH_FONTS if name in installed)
            return [latin, family]
    raise RuntimeError(f"No CJK font with Chinese glyphs found among {candidates}. "
                       "Install a Chinese font or specify chinese_font.")


def apply_house_style(base_font_size: float = 12, complete_spines: bool = True,
                      *, language: str = "en", chinese_font: str | None = None) -> None:
    """Apply the user's default scientific-figure style."""
    localized(language, "", "")
    families = _chinese_families(chinese_font) if language == "zh" else ["sans-serif"]
    mpl.rcParams.update(
        {
            "font.family": families,
            "font.sans-serif": list(ENGLISH_FONTS),
            "font.size": base_font_size,
            "axes.linewidth": 1.0,
            "axes.unicode_minus": False,
            "axes.spines.left": True,
            "axes.spines.bottom": True,
            "axes.spines.top": complete_spines,
            "axes.spines.right": complete_spines,
            "figure.facecolor": "white",
            "axes.facecolor": "white",
            "savefig.facecolor": "white",
            "svg.fonttype": "none",
            "pdf.fonttype": 42,
        }
    )


def make_shap_cmap(name: str = "user_shap_diverging", n: int = 1500) -> LinearSegmentedColormap:
    return LinearSegmentedColormap.from_list(name, SHAP_RAMP, N=n)


def style_axes(ax, *, complete_spines: bool = True, grid: bool = False) -> None:
    for side in ("left", "bottom", "top", "right"):
        ax.spines[side].set_visible(complete_spines or side in ("left", "bottom"))
        ax.spines[side].set_linewidth(1.0)
    ax.tick_params(axis="both", which="major", direction="out", length=4, width=1)
    if grid:
        ax.grid(True, linestyle="--", linewidth=0.5, alpha=0.5, color="gray")
    else:
        ax.grid(False)


def _make_text_invisible(text) -> None:
    """Hide text without changing its layout reservation."""
    text.set_alpha(0)
    text.set_color((0, 0, 0, 0))


def hide_text_preserve_layout(fig) -> None:
    """Hide visible text while preserving text objects, padding, and layout."""
    # Gridliner and deferred ticks are created at draw time.
    fig.canvas.draw()
    for text in fig.findobj(match=Text):
        _make_text_invisible(text)


def strip_text_for_no_text(fig) -> None:
    """Backward-compatible alias for the no-text layout-preserving standard."""
    hide_text_preserve_layout(fig)


def save_figure(
    fig,
    output_base: str | Path,
    *,
    version: str = "with_text",
    formats: Iterable[str] = SUBMISSION_FORMATS,
    dpi: int = 300,
    tight: bool = True,
) -> list[Path]:
    """Save a submission-ready figure with house defaults and a version suffix."""
    if version not in {"with_text", "no_text", "both"}:
        raise ValueError("version must be 'with_text', 'no_text' or 'both'")
    output_base = Path(output_base)
    output_base.parent.mkdir(parents=True, exist_ok=True)
    extensions = tuple(ext.lstrip(".").lower() for ext in formats)
    saved: list[Path] = []

    def export(suffix):
        for ext in extensions:
            path = output_base.with_name(f"{output_base.name}_{suffix}.{ext}")
            fig.savefig(path, facecolor="white", bbox_inches="tight" if tight else None,
                        dpi=dpi)
            saved.append(path)

    if version in {"with_text", "both"}:
        export("with_text")
    if version in {"no_text", "both"}:
        fig.canvas.draw()
        original = [(t, t.get_color(), t.get_alpha()) for t in fig.findobj(match=Text)]
        # Cartopy may build fresh labels during export, e.g. for vector backends.
        grid_styles = [(gl, key, getattr(gl, key)) for ax in fig.axes
                       for gl in ax.get_children() for key in ("xlabel_style", "ylabel_style")
                       if isinstance(getattr(gl, key, None), dict)]
        try:
            for gl, key, style in grid_styles:
                setattr(gl, key, dict(style, alpha=0))
            for text, _, _ in original:
                _make_text_invisible(text)
            export("no_text")
        finally:
            if version == "both":
                for gl, key, style in grid_styles:
                    setattr(gl, key, style)
                for text, color, alpha in original:
                    text.set_color(color)
                    text.set_alpha(alpha)
    return saved
