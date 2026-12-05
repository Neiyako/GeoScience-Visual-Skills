# Visual QA（视觉与输出审核）

Visual QA 回答一个问题：**这张图在目标尺寸、灰度、色觉缺陷与期刊约束下是否仍然可读、可分辨、可交付**。它不判断科学结论；科学正确性属于 [Scientific QA](SCIENTIFIC_QA.md)。

## 两条独立线路

`gsvi.qa.aggregate_split()` 把同一组检查分成三份：

- `scientific`：仅 `category="scientific"`。
- `visual`：`category` 为 `visual` 或 `output`（导出尺寸、DPI、字体嵌入）。
- `combined`：历史 `.qa.json` 契约，判定取最差项。

`render.save_figure()` 总是写 `<stem>.visual-qa.json`；只有传入 `scientific_checks` 时才写 `<stem>.scientific-qa.json`。两者都存在时，`.qa.json` 保存合并结果。

## 图形对象检查（渲染前）

| 检查 ID | 规则 |
|---|---|
| `visual.figure_renderable` | Figure 可绘制 |
| `visual.font_size_variety` | 不同字号 ≤ 6；超出给 `warn` |
| `visual.font_family_variety` | 字体家族 ≤ 3；超出给 `warn` |
| `visual.type_hierarchy` | 最大/最小字号比 ≥ 1.25；否则 `warn` |
| `visual.legend_occlusion` | 图例覆盖超过所在坐标区 20% → `warn` |
| `visual.panel_spacing` | 相邻面板最小间距 ≥ 1 mm；间距变异系数 > 0.6 → `warn` |
| `visual.whitespace_balance` | 空白分布失衡 → `warn` |
| `visual.canvas_ratio` | 画布宽高比在 0.25–4 之外 → `warn` |

## 位图检查（导出后）

对每个 PNG 输出运行：

| 检查 ID | 规则 |
|---|---|
| `visual.image_available` | 文件存在且可读 |
| `visual.dominant_colors` | 主色少于两种时跳过分离检查（记 `pass` 并说明） |
| `visual.grayscale_separation` | 主色两两 L* 差 < 3.0 → `warn`（建议加纹理或直接标注） |
| `visual.cvd_separation` | deuteranopia 模拟下 ΔE76 < 6.0 → `warn` |
| `visual.text_contrast` | 前景/背景对比度 < 3.0:1 → `fail`；3.0–4.5:1 → `warn` |
| `visual.ink_balance` | 墨量分布失衡 → `warn` |
| `visual.canvas_ratio` | 宽高比在 0.25–4 之外 → `warn` |

对比度使用图像 1% 与 99% 亮度分位作为前景/背景候选，避免把少量深色文字平均进背景。

## 期刊约束

`inspect_journal_conformance(journal, width_mm, height_mm, dpi, formats)` 支持：

| 期刊键 | 允许宽度（mm） | 最低 DPI | 格式 |
|---|---|---|---|
| `nature` | 89, 183 | 300 | pdf, eps, tif, tiff |
| `science` | 55, 120, 183 | 300 | pdf, eps, tif, tiff |
| `agu` | 95, 190 | 300 | pdf, eps, tif, tiff |

宽度容差 ±2.0 mm。其他期刊返回 `NOT_RUN` 并说明没有内置规范；不会猜测。

## API

```python
from gsvi.qa.visual import (
    inspect_figure_visual,
    inspect_image_visual,
    inspect_journal_conformance,
    inspect_visual,
)

checks = inspect_figure_visual(fig, min_gap_mm=1.5)
checks += inspect_image_visual("figures/temperature.png")
checks += inspect_journal_conformance(
    journal="nature", width_mm=89, height_mm=120, dpi=300,
    formats=("pdf", "tif"))
```

或使用统一入口：

```python
report = inspect_visual(
    fig=fig, image="figures/temperature.png", journal="nature",
    width_mm=89, height_mm=120, dpi=300, formats=("pdf",),
)
```

## 当前示例基线

全量门禁的 34 幅图：9 幅 `PASS`，25 幅 `CONDITIONAL_PASS`。条件通过主要来自面板间距、灰度分离、CVD 分离与文字对比度警告，没有 `FAIL`。这是有意的：自动视觉检查宁可多报警告，也不把没有人工确认的图判成 PASS。

## 边界

- 图片级色差检查基于量化主色，不等价于完整色觉模拟；分类编码仍需人工看灰度与 deuteranopia 版本。
- 文字对比度在复杂照片/地形图上只能给出保守估计；四幅真实地图因此为 `CONDITIONAL_PASS`。
- 期刊规范只覆盖 Nature、Science、AGU 的常见宽度；其他期刊需要显式传入规则或人工核对。
- 这些检查不能发现遮挡重要数据、误导性坐标轴截断或配色语义错误；仍需人工审图。
