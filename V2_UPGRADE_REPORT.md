# GSVI V2 升级验收报告

日期：2026-12-05 · 版本：0.2.0 · 基线：`b217fcb`（v0.1.0）

## 总体结论

**CONDITIONAL_PASS。**

V2 的核心架构目标——Scientific QA 与 Visual QA 拆分、数据 provenance、引擎状态链、Figure Plan、四套视觉系统路由、气候/地理数据基础设施——已实现并通过测试与全量门禁。但以下事项未完成或未验证，因此不能给 PASS：

- GeoBoundary 技术联调已通过（v0.6.0 真实 resolve/fetch，Bhutan ADM1），但边界官方性与法律合规仍为 `NOT_RUN`，不能据此宣称可直接用于官方地图。
- Scientific Visualization Agent 的自动执行循环（数据检查 → 渲染 → QA → 修复）未实现，只有 Figure Plan 与手工 QA。
- 未为四套视觉系统和每个新增统计图补齐专属示例/模板。
- Windows CI 已配置，但未在本机执行。
- 真实 ERA5/CF 文件、HydroSHEDS/OSM 下载与许可核验未执行。
- 示例的科学正确性没有随图提供 Scientific QA 证据，因此其科学判定为 `NOT_RUN`，不是 `PASS`。

## 架构前后

### 前（v0.1.0）

- 单一结构 QA：文本越界、字号、DPI、字体嵌入、导出尺寸、图像结构，混在一个 `.qa.json` 里。
- QA 不区分「科学假设」与「视觉可读性」，无法表达 `NOT_RUN` 级别的科学证据缺失。
- 无 Figure Plan 契约，无数据源登记，无矢量/栅格读取层，无引擎状态链。
- 引擎只有 `available/missing`，没有 verified / applicable。
- `list_presets()` 扫描目录，本地被忽略的 `atlas.yaml` 会把 12 套污染成 13 套。

### 后（v0.2.0）

```
用户问题
  └─ gsvi.plan.FigurePlan            目标/图表/数据映射/统计/坐标轴/颜色/字体/图例/面板/引擎/输出/QA
       ├─ gsvi.geodata               矢量/栅格读取、CRS、bbox、修复、SHA-256、对齐
       ├─ gsvi.qa.scientific         数据/统计/地理假设 → scientific-qa.json（独立判定）
       ├─ gsvi.qa.visual             字体/间距/灰度/CVD/对比度/期刊 → visual-qa.json（独立判定）
       ├─ gsvi.render.save_figure    合并 .qa.json（向后兼容）+ 环境版本
       └─ gsvi.engines               registered → installed → executable → verified → applicable
```

设计细节见 [ARCHITECTURE.md](ARCHITECTURE.md)，阶段状态见 [ROADMAP.md](ROADMAP.md)。

## 新增能力

### 科学 QA（42 个检查 ID）

- 表格：形状、必需列、类型、缺失、重复、常量列、IQR 离群、时间顺序、单位。
- 数组：可转数值、有限性、缺失、范围、常量。
- 矢量：geometry、CRS、WGS84 范围、几何有效/空、期望 CRS、地理坐标米制误用、边界来源。
- 栅格：CRS、nodata、缺失、north-up、分辨率、网格规则、空/常量值。
- 对齐：矢量–栅格 CRS/范围、网格形状/分辨率/原点偏移。
- 统计声明：样本量、p 值、效应量、CI 顺序、观察性设计 + 因果措辞、多重比较、插值声明、对数坐标非正值、色标范围。

文档：[SCIENTIFIC_QA.md](SCIENTIFIC_QA.md)。

### 视觉 QA（18 个检查 ID）

- Figure：字号/字体家族多样性、层级、图例遮挡（>20%）、面板间距（<1 mm 或 CV>0.6）、空白平衡、画布比例。
- 位图：主色、灰度 L* 分离（<3）、deuteranopia ΔE76 分离（<6）、文字对比度（<3.0 fail / <4.5 warn）、墨量、比例。
- 期刊：Nature / Science / AGU 宽度（±2 mm）、DPI、格式。

文档：[VISUAL_QA.md](VISUAL_QA.md)。

### 数据与地理

- `gsvi.geodata`：SHP / GeoJSON / GPKG / GeoParquet / FlatGeobuf；GeoTIFF/COG / VRT / NetCDF / GRIB / HDF5 / Zarr；CRS、bbox、修复、重投影、裁剪、重采样；SHA-256 provenance。
- `gsvi.geofeatures`：水文分类、Strahler 河宽、等级过滤、派生海岸线（显式标注非官方）、道路等级映射。
- `gsvi.datasources`：10 个数据源登记与本地健康检查；URL 状态恒为 `NOT_RUN`，不自动下载。
- `gsvi.climate`：CF 诊断、时间选择、月气候态、季节循环、距平、线性趋势、Hovmöller、气压层、纬度加权空间平均。
- `gsvi.terrain.hypsometric_curve`：面积–高程曲线与积分。

文档：[GEOGRAPHIC_DATA.md](GEOGRAPHIC_DATA.md)、[DATA_SOURCES.md](DATA_SOURCES.md)。

### Figure Plan 与四套视觉系统

- `FigurePlan`：`goal`、`chart_type`、`data_mapping`、`statistics`、`axes`、`colors`、`typography`、`legend`、`panels`、`engine`、`output`、`qa`、`assumptions`、`questions`。
- 四套系统：`cute`、`academic`、`nature-editorial`、`modern-data`，通过 `design-presets/systems.yaml` 路由到 12 套现有 preset；未新增重复字体/色板。
- 未分配的 preset 会被拒绝，避免系统归属含糊。

### 引擎状态链

- `status_chain()` 区分 registered / installed / executable / verified / applicable。
- `probe_render()` 对 Matplotlib、Seaborn、Plotly、PyVista、Cartopy、GeoPandas 生成真实产物；其他引擎如实 `NOT_RUN`。
- `select_engine(task, language, available_only)` 按任务能力排序。

### 统计图扩展

新增函数：ECDF、ridgeline、strip plot、ROC、precision-recall、calibration、residual、Bland–Altman、bootstrap CI、forest plot、Kaplan–Meier、PCA biplot、parallel coordinates、correlation matrix、radar；渐变新增 heatmap、hexbin、KDE、contour。全部有函数级测试，`CHART_SPECS` 提供用途、输入与注意事项。

## 变更文件

### 新增（核心）

`tools/gsvi/`：`qa/scientific.py`、`qa/visual.py`、`plan.py`、`geodata.py`、`datasources.py`、`geoboundary_adapter.py`、`statcharts.py`、`climate.py`、`systems.py`、`geofeatures.py`。

### 新增（配置、脚本与文档）

`design-presets/manifest.yaml`、`design-presets/systems.yaml`、`data/data-sources.yaml`、`scripts/verify_geoboundary.py`、`ARCHITECTURE.md`、`SCIENTIFIC_QA.md`、`VISUAL_QA.md`、`DATA_SOURCES.md`、`GEOGRAPHIC_DATA.md`、`GEOBOUNDARY_INTEGRATION.md`、`ROADMAP.md`、本报告。

### 修改

`tools/gsvi/qa/report.py`（分类聚合、分项报告）、`qa/__init__.py`、`render.py`（分项 sidecar、环境版本、期刊检查、科学检查透传）、`presets.py`（manifest 枚举）、`paths.py`、`engines.py`（状态链与 probe）、`gradients.py`、`terrain.py`、`cli.py`（`plan` / `systems` / `sources` / `verify-engine`）、`geoboundary_adapter.py`（真实许可结构规范化、`country_hint`/`bbox` 透传）、`pyproject.toml`、`tools/gsvi/__init__.py`（0.2.0）、`README.md`、`CHANGELOG.md`、`DESIGN_SYSTEM.md`、`ENGINE_SELECTION.md`、`SKILL_INDEX.md`、两个 skill 文档。

### 新增测试

14 个新测试文件、100 个测试函数：`test_scientific_qa.py`、`test_visual_qa.py`、`test_plan.py`、`test_geodata.py`、`test_geoboundary_adapter.py`、`test_datasources.py`、`test_statcharts.py`、`test_gradients_extra.py`、`test_climate.py`、`test_systems.py`、`test_engines_status.py`、`test_cli.py`、`test_terrain_extra.py`、`test_geofeatures.py`；并在 `test_render.py` / `test_presets.py` 增加分项报告与 manifest 契约测试，在 GeoBoundary 适配器测试中增加真实许可结构与参数透传断言。

示例输出已按新 render 流程重新生成：新增 34 个 `.visual-qa.json`，`.qa.json` 与 `.meta.json` 更新；回归基线未修改。

## 测试与门禁

| 项目 | 结果 | 证据 |
|---|---|---|
| pytest | **240 passed, 1 skipped** | `python -m pytest -q` |
| 跳过项 | pyarrow 已安装，缺失依赖分支不适用 | `test_geodata.py` |
| 全量门禁 | `GATE_EXIT=0` | `bash tests/run_all.sh` |
| QA sidecar（默认门禁） | 34 幅：9 PASS + 25 CONDITIONAL_PASS | 不含 FAIL |
| 真实示例视觉 QA | 9 幅：0 PASS + 9 CONDITIONAL_PASS | 已重跑；主要警告为灰度/CVD/字号/留白 |
| 真实示例科学 QA | `NOT_RUN` | 未提供科学检查输入 |
| 导出尺寸 | 62 个文件与声明画布吻合（±1 mm） | gate 输出 |
| examples 回归 | PASS（29 张） | dHash + SSIM |
| templates 回归 | PASS（5 张） | dHash + SSIM |

## 性能

- 单元测试：240 项约 8.8 s（本机，macOS）。
- 全量门禁：以本地字体与无头渲染为准，未做跨机基准；不含大型真实栅格。
- 栅格 SHA-256 采用 1 MiB 分块流式读取，避免整文件入内存。

## 依赖

- 新增运行时依赖：无。新模块只依赖已有 NumPy/pandas/Matplotlib/Pillow/SciPy；GeoPandas/rasterio/xarray 仍是 `geographic` 可选组。
- GRIB 读取需要额外的 `cfgrib`，未加入必装依赖；缺失时抛 `DependencyUnavailable`。
- GeoBoundary 不在依赖中，作为可选 SDK；要求 Python ≥ 3.12，GSVI 本身支持 ≥ 3.10。它未发布到 PyPI，联调时从 `git+https://github.com/Neiyako/geoboundary.git@317613f` 安装，并带入 MCP/HTTP/pydantic 等依赖。

## Scientific QA 覆盖

| 类别 | 覆盖 | 状态 |
|---|---|---|
| 表格数据维度/缺失/类型/单位 | 有 | PASS（函数级） |
| 统计方法/样本量/CI/因果/多重比较 | 有（声明级） | PASS（函数级） |
| 地理 CRS/经纬度/几何/边界来源 | 有 | PASS（函数级） |
| 栅格配准/分辨率/方向/对齐 | 有 | PASS（函数级） |
| 真实科学结论正确性 | 无自动判定 | NOT_RUN |
| 示例图科学证据 | 未随示例提供 | NOT_RUN |

## Visual QA 覆盖

| 类别 | 覆盖 | 状态 |
|---|---|---|
| 字体/层级/图例遮挡/面板间距 | 有 | PASS（函数级） |
| 灰度/CVD/文字对比度/墨量 | 有 | PASS（函数级） |
| 画布/导出尺寸/期刊约束 | 有 | PASS（函数级） |
| 34 幅示例图 | 自动检查 | 9 PASS + 25 CONDITIONAL_PASS |
| 9 幅真实示例图 | 自动检查 | 9 CONDITIONAL_PASS，0 FAIL |
| 人工最终印刷尺寸目检 | 未执行 | NOT_RUN |

## GeoBoundary 集成结果

| 项目 | 状态 |
|---|---|
| v0.6.0 API 审计 | PASS |
| 适配器与 fake SDK 测试 | PASS |
| 未安装时 GSVI 独立运行 | PASS |
| 真实 SDK 测试 | PASS（0.6.0，Python 3.13） |
| 真实 resolve | PASS（Singapore / Bhutan 各 1 个候选） |
| 真实网络 fetch | PASS（Bhutan ADM1，20 个 Polygon，EPSG:4326） |
| 几何/哈希校验 | PASS（20/20 有效，SHA-256 一致） |
| GeoBoundary 原生 validate + replay | PASS（14/14 + 4/4） |
| `bbox` 透传（geoBoundaries） | NOT_SUPPORTED（外部限制；fetch 后裁剪） |
| GSVI Scientific QA | CONDITIONAL_PASS（6 pass, 1 warn 非官方） |
| 官方性/许可核验 | NOT_RUN |

详见 [GEOBOUNDARY_INTEGRATION.md](GEOBOUNDARY_INTEGRATION.md)。

## 已知问题

1. **macOS 可编辑安装**：Python 3.13 的 `site.py` 跳过带 UF_HIDDEN 的 `.pth`，导致 `gsvi` 不可导入。处理方式：`chflags nohidden .venv/lib/python*/site-packages/__editable__*.pth` 并升级 setuptools；本机上该标志会被系统异步重置，最终用 `.venv/.../site-packages/gsvi -> tools/gsvi` 符号链接保证 CLI 可用。属于本机环境问题，不是仓库代码缺陷，README 已记录两种处理方式。
2. **本地 `design-presets/atlas.yaml`**：被 `.gitignore` 忽略的本地文件曾污染 preset 枚举；现由 `manifest.yaml` 固定公开契约，本地文件不再影响结果。
3. **25 幅 CONDITIONAL_PASS**：主要来自面板间距、灰度/CVD 分离与文字对比度警告；没有 FAIL。需要人工在目标印刷尺寸下复核。
4. **示例科学判定**：示例未附带 Scientific QA 输入，`scientific_qa` 为 `null`；不要把它读成 PASS。
5. **CI**：Ubuntu/macOS job 已运行过本地等价流程；Windows job 只写入配置，未在本机或远端执行。
6. **PDF 元数据**：重新生成的 PDF 与旧文件存在字节差异，视觉回归以 PNG 为准。
7. **GeoBoundary 分发与依赖**：0.6.0 不在 PyPI，需从 Git 安装；安装会带入 MCP/HTTP 栈，因此未写入必装依赖。联调缓存位于 `/tmp/gsvi-geoboundary`，未进入仓库。

## 未完成项

- GeoBoundary 目标地区边界官方性与法律合规核验（技术联调已完成）。
- Agent 自动执行循环与「QA 失败 → 自动修复」。
- 四套视觉系统、每个新增统计图、气候工作流的专属示例与模板。
- Plotly 3D / PyGMT 渲染适配器。
- 真实 ERA5/CF 文件验证与 GRIB 端到端样例。
- Windows CI 实跑。
- 标准化输出目录（figures / metadata / qa / scripts / report）推广到全部示例。
- 部分任务书要求的图表类型（如专属气候图表模板）仅有底层函数，没有逐项示例。
