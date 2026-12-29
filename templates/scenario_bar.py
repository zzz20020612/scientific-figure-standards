"""House-style scenario bar template."""

from __future__ import annotations

from pathlib import Path

import matplotlib.pyplot as plt
from matplotlib.patches import Patch

from scripts.figure_style import SCENARIO_COLORS, apply_house_style, localized, save_figure


def plot_scenario_bar(
    scenarios,
    values,
    scenario_types,
    *,
    output_base: str | Path = "scenario_bar",
    version: str = "with_text",
    ylabel: str | None = None,
    legend_labels=None,
    formats=("png", "tiff", "pdf"),
    dpi: int = 300,
    language: str = "en",
    chinese_font: str | None = None,
):
    apply_house_style(base_font_size=12, complete_spines=True, language=language, chinese_font=chinese_font)
    if ylabel is None:
        ylabel = localized(language, "Reduction Efficiency (%)", "削减效率 (%)")
    if legend_labels is None:
        legend_labels = localized(language,
            ("Single-factor scenario", "Multi-factor scenario", "Integrated scenario"),
            ("单因素情景", "多因素情景", "综合集成情景"))
    fig, ax = plt.subplots(figsize=(9, 6))

    bar_colors = [SCENARIO_COLORS[int(t) - 1] for t in scenario_types]
    bars = ax.bar(scenarios, values, color=bar_colors, width=0.55, alpha=1)

    label_fontsize = 20
    for bar in bars:
        height = bar.get_height()
        ax.annotate(
            f"{height:g}%",
            (bar.get_x() + bar.get_width() / 2, height),
            xytext=(0, 4 if height >= 0 else -4), textcoords="offset points",
            ha="center",
            va="bottom" if height >= 0 else "top",
            fontsize=label_fontsize,
            color="black",
        )
    ax.set_ylabel(ylabel, fontsize=20, labelpad=10)
    ax.tick_params(axis="both", which="major", labelsize=label_fontsize, length=4, width=1, colors="black")
    ax.tick_params(axis="x", labelrotation=90)
    legend_elements = [Patch(facecolor=SCENARIO_COLORS[i], label=legend_labels[i]) for i in range(min(3, len(legend_labels)))]
    legend = ax.legend(handles=legend_elements, loc="upper left", fontsize=20, frameon=False)
    lo, hi = min(0, min(values)), max(0, max(values))
    span = hi - lo or 1
    ax.set_ylim(lo - (0.2 * span if lo < 0 else 0), hi + 0.35 * span)
    # Keep the upper-left legend when clear, including with longer translated labels.
    fig.canvas.draw()
    legend_box = legend.get_window_extent().expanded(1.03, 1.05)
    if any(legend_box.overlaps(item.get_window_extent()) for item in [*bars, *ax.texts]):
        legend.set_bbox_to_anchor((0, 1.02 + legend_box.height / ax.bbox.height))
    for spine in ax.spines.values():
        spine.set_visible(True)
        spine.set_linewidth(1)
    ax.grid(False)

    saved = save_figure(fig, output_base, version=version, formats=formats, dpi=dpi)
    plt.close(fig)
    return fig, saved
