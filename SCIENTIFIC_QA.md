# Scientific QA（科学正确性审核）

Scientific QA 回答一个问题：**图背后的数据、统计与空间假设是否自洽、是否被证据支持**。它不评价字体、间距或配色，那些属于 [Visual QA](VISUAL_QA.md)。

两条 QA 线路独立产出报告与独立判定。合并报告 `.qa.json` 只为向后兼容，不能替代分项结论。

## 五态判定

| 判定 | 含义 |
|---|---|
| `PASS` | 所有已运行检查通过 |
| `CONDITIONAL_PASS` | 存在 `warn`，图可用但必须人工复核或补证据 |
| `FAIL` | 至少一个检查失败 |
| `INSUFFICIENT_EVIDENCE` | 必填检查为 `not_run`，或没有任何检查 |
| `NOT_RUN` | 该模块根本没有运行；**不能写成 PASS** |

聚合规则：`fail` → `FAIL`；必填 `not_run` → `INSUFFICIENT_EVIDENCE`；仅有 `warn` → `CONDITIONAL_PASS`；全部 `pass` → `PASS`。

## 覆盖范围

| 输入 | 检查 ID | 检查内容 |
|---|---|---|
| `DataFrame` | `scientific.data.shape` | 行数下限（默认 10），低于阈值给 `warn` |
| | `scientific.data.columns` | 必需列是否存在 |
| | `scientific.data.types` | 指定列是否为数值类型 |
| | `scientific.data.missing` | 缺失比例（默认阈值 20%） |
| | `scientific.data.duplicates` | 完全重复行 |
| | `scientific.data.constant` | 零方差列 |
| | `scientific.data.outliers` | IQR × 3 离群比例 |
| | `scientific.time.order` | 时间列能否解析、是否单调 |
| | `scientific.units` | 单位是否声明；`require_units=True` 时缺失单位 → `not_run` |
| 数值数组 | `scientific.array.numeric` | 是否可转数值 |
| | `scientific.array.finite` | NaN / Inf 比例 |
| | `scientific.array.missing` | 缺失比例（默认 20%） |
| | `scientific.array.range` | 是否落在期望范围 |
| | `scientific.array.constant` | 常量数组 |
| 矢量层 | `scientific.geo.geometry` | 是否有 geometry 列 |
| | `scientific.geo.crs` | CRS 是否定义 |
| | `scientific.geo.lonlat_range` | WGS84 经纬度越界 |
| | `scientific.geo.geometry_valid` | 无效几何；可修复性写入 evidence |
| | `scientific.geo.geometry_empty` | 空几何 |
| | `scientific.geo.crs_matches` | 是否等于期望 CRS |
| | `scientific.geo.planar_metrics` | 地理坐标系上使用米制距离/面积 |
| | `scientific.geo.boundary_provenance` | `official` / `publisher` / `license` / `scale`；缺失给 `not_run` 或 `warn` |
| 栅格 | `scientific.raster.crs` | CRS |
| | `scientific.raster.nodata` | nodata 是否声明 |
| | `scientific.raster.missing` | 缺失栅格比例 |
| | `scientific.raster.orientation` | 是否为 north-up（y 步长为负） |
| | `scientific.raster.resolution` | 像元尺寸；与期望分辨率比较 |
| | `scientific.raster.grid` | 仿射网格是否规则 |
| | `scientific.raster.values` | 全空或常量栅格 |
| 矢量–栅格 | `scientific.geo.alignment_crs` | 两者 CRS 是否一致 |
| | `scientific.geo.alignment_extent` | 矢量是否落在栅格范围内 |
| 网格对网格 | `scientific.raster.shape_match` | 形状是否一致 |
| | `scientific.raster.resolution_matches` | 分辨率是否一致 |
| | `scientific.raster.grid` | 原点偏移（默认 0.5 像元容差） |
| 统计声明 | `scientific.stats.sample_size` | 样本量（默认 30 以下给 `warn`） |
| | `scientific.stats.p_value` | p 值是否在 `[0, 1]` |
| | `scientific.stats.effect_size` | 效应量是否报告 |
| | `scientific.stats.ci` | 置信区间上下界是否有序 |
| | `scientific.stats.causal_claim` | 观察性设计 + 因果措辞 → `fail` |
| | `scientific.stats.multiple_comparisons` | 多重比较未校正 → `warn` |
| | `scientific.stats.interpolation` | 插值未声明方法 → `warn` |
| | `scientific.stats.log_scale` | 对数坐标下存在 `<= 0` 数据 → `fail` |
| | `scientific.stats.color_range` | 色标范围是否覆盖数据范围 |

## API

```python
from gsvi.qa.scientific import (
    audit_statistics,
    inspect_alignment,
    inspect_array,
    inspect_dataframe,
    inspect_geo,
    inspect_grid_alignment,
    inspect_raster,
)

checks = inspect_dataframe(
    frame,
    required_columns=["time", "temperature"],
    numeric_columns=["temperature"],
    units={"temperature": "degC"},
    time_column="time",
    require_units=True,
)
checks += audit_statistics(
    n=len(frame), p_value=0.003, effect_size=0.42,
    ci=(0.18, 0.66), design="observational", claim="X causes Y",
)
```

把检查附加到渲染流程，写出 `<stem>.scientific-qa.json`：

```python
from gsvi.render import save_figure

save_figure(
    fig,
    "figures/temperature",
    scientific_checks=checks,
    scientific_context={"dataset": "ERA5", "period": "1991-2020"},
    journal="nature",
)
```

`scientific_checks` 为空时不生成科学 QA 报告；此时 `metadata.json` 的 `scientific_qa` 为 `null`，不会被伪装成 `PASS`。

## 边界

- 自动检查只能发现**可测的**问题。模型选择、因果识别策略、领域理论、抽样代表性仍需同行评审。
- 单位来自调用方，库不做单位换算；单位缺失且要求证据时结果是 `NOT_RUN` / `INSUFFICIENT_EVIDENCE`。
- 默认示例没有科学 QA 检查，因此其科学正确性为 `NOT_RUN`，而不是 `PASS`。
- 离群值不一定错误；`scientific.data.outliers` 只报告比例与阈值，不自动删点。
- 边界来源检查依赖调用方传入 `official` / `publisher` / `license` / `scale`；适配器可从 GeoBoundary provenance 填充。未安装时该路径为 `NOT_RUN`；安装后已用 Bhutan ADM1 真实返回验证（6 pass + 1 warn 非官方）。
