# Chinese and English Scientific Figures / 中英文科研绘图

Use the same scientific and graphical grammar for manuscripts and technical reports. Language, purpose, and text visibility are independent. This reference defines a portable implementation baseline; exact project-specific Chinese font, report typography, scale-bar styling, and other constants require confirmation against the user's source figures.

## Select the profile

| Purpose | Text language |
|---|---|
| English manuscript / SCI | en (default) |
| Chinese manuscript / 中文期刊 | zh |
| Chinese technical report / 中文报告 | zh |
| English technical report | en |

Honor explicit language preferences. Do not generate bilingual labels in a single panel by default; if both languages are requested, make separate versions from the same underlying data and plot configuration. Use filenames such as `figure_zh_with_text.png` and `figure_en_with_text.png` by setting `output_base` accordingly.

## Text and typography

- English: use Arial first, Helvetica then DejaVu Sans fallback; keep the established sizes and complete borders.
- Chinese: use an installed CJK-capable font (e.g. Microsoft YaHei, Noto Sans CJK SC, Source Han Sans SC; these are implementation alternatives, not approved fixed house fonts). Honor any supplied font first. Keep Latin letters/numbers in the established style where supported; verify actual mixed-glyph rendering. For Chinese journal/report typography, retain user-provided final fonts and sizes rather than imposing a generic style.
- For report figures use concise Chinese/English labels and readable units; use the report template's actual final display size. A standalone report title is acceptable if it aids interpretation; avoid repeating a surrounding caption.
- Do not mix translated and untranslated ordinary labels accidentally. Translate axes, legends, colorbar titles, map annotations, category names, regression legend text, and explanatory callouts. Preserve standard scientific symbols, formulas, chemical abbreviations and SI units.
- Use actual units, not translated guesses; for example, concentration (mg/L) / 浓度（mg/L） and load (t/yr) / 负荷（t/yr） only if the plotted data use those units.

| English | 中文 |
|---|---|
| Observed / Predicted | 实测值 / 预测值 |
| Training data / Test data | 训练集 / 测试集 |
| Concentration / Load | 浓度 / 负荷 |
| Total nitrogen (TN) / Total phosphorus (TP) | 总氮（TN） / 总磷（TP） |
| Reduction efficiency | 削减效率 |
| No data | 无数据 |

Adapt terminology to the actual variable. E.g. do not translate a normalized load fraction as an absolute load.

## Report and manuscript layout

- Preserve existing user palette, linewidths, scale limits, category ordering, and scientific meaning across language versions.
- Give maps, time series, scatter/regression and comparison charts clean, aligned layouts; compare equal quantities with common scales and shared legends where appropriate.
- For a report/PPT, inspect at the actual placement size rather than only full-screen. Avoid unnecessary secondary axes, decorative badges, verbose callouts, artificial 3D effects, and giant titles.
- Use short labels, but retain essential units, legend categories and uncertainty descriptions. Keep explanatory method detail in the caption/report text.
- For maps, use verified CRS and boundaries, legible legends/colorbars, consistent comparison extents, and accurate cartographic accessories if needed; see map-standards.md.
- For both text/no-text editions, create the same labels first and hide text without removing reserved layout. For English/Chinese independently, allow a sufficient shared layout for longer labels, then inspect final exports.

## Implementation

Use `apply_house_style(language="en")` or `apply_house_style(language="zh", chinese_font="...")` (omit the override to select installed alternatives). The helper fails if the Chinese profile has no supported installed CJK family. Built-in templates allow `language` and `chinese_font`; supply localized caller-owned labels and category names separately. Do not rename data columns or semantic palette keys just to translate display text.

Verify CJK glyphs, minus signs, superscripts, legends, tick labels and embedded PDF fonts in the rendered files. Chinese and English figures must show the same data. Maintain the original PNG/TIFF/PDF export defaults unless the user specifies otherwise.

## Export both languages

Run a template once per language. Keep the data, units and limits fixed across runs. The following example assumes that the scenario identifiers are shared and the input reductions are already percentages.

```python
from templates.scenario_bar import plot_scenario_bar

for lang in ("zh", "en"):
    fig, paths = plot_scenario_bar(
        ["S1", "S2", "S3"], [12, 19, 24], [1, 2, 3],
        language=lang, version="both", output_base=f"figures/reduction_{lang}",
    )
```

- Pass `version="both"` to write matched `_with_text` and `_no_text` files from one figure per language. Verify matched dimensions within each language. Different language labels can change the tight crop.
- For SHAP, pass a `display_labels` dictionary keyed by feature ID. For broken-axis bars, pass a sequence of display labels in bar order. For maps, pass the localized quantity and unit in `colorbar_label`.
- For mixed-script labels use Matplotlib 3.6+ and a Chinese font with the required glyphs. When only the first face in a Noto CJK collection is listed, the helper can register its SC faces for the current Python process via fontTools. No font files are bundled.
- With Noto CJK OpenType/CFF fonts, some PDF readers report a font-type mismatch even when the glyphs render. Check the rendered PDF and embedded fonts. Use a suitable TrueType Chinese font when the destination requires strict TrueType embedding.
