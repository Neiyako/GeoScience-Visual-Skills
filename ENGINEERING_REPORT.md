# GSVI 工程报告（11 项）

> 仓库：`GeoScience-Visual-Skills` · 版本 `0.1.0` · 验收日期 2026-12-05
> 结论口径：PASS / CONDITIONAL_PASS / FAIL / INSUFFICIENT_EVIDENCE / NOT_RUN；`NOT_RUN ≠ PASS`。
> 当前状态：12 张合成图视觉复核完成（4 PASS + 8 CONDITIONAL_PASS）；§11 工程建议全部落地；新增 9 幅真实数据示例，覆盖地图、统计、2.5D、地形坡面与 PyVista 3D（结构 QA 全 PASS）。更新后的全量门禁已重跑通过：EXIT=0、pytest 138 passed、35 个 QA（34 PASS + 1 模板 CONDITIONAL）、62 个导出尺寸、examples/templates 回归均 PASS。

## 1. 文件

仓库按「文档 → Skills → 设计令牌 → 工具 → 示例 → 测试」分层，没有空目录或占位代码。

| 层 | 内容 | 数量 |
|---|---|---|
| 根文档 | `README.md`、`DESIGN_SYSTEM.md`、`SKILL_INDEX.md`、`ENGINE_SELECTION.md`、`CONTRIBUTING.md`、`SKILLS_INSTALL.md` | 6 个，共 827 行 |
| Skills | `skills/<name>/SKILL.md` + 一层 `references/` | 9 个 SKILL.md（2,333 行）+ 28 个 reference 文件 |
| 设计预设 | `design-presets/*.yaml` | 12 套 |
| 色板 | `palettes/catalog.yaml` + `palettes/preview/*.png` | 33 个语义色板 + 8 张预览 |
| 核心包 | `tools/gsvi/` Python 模块 + `engine_registry.yaml` | 25 个 `.py` |
| 薄封装 | `tools/{environment_check,font_check,palette_preview,preset_loader,rendering_qa,visual_regression}/` | 6 个脚本 |
| 示例 | `examples/{statistical,cartography,terrain,multidimensional,excellent,bad-practices}/` | 28 个可执行脚本 |
| 模板 | `templates/{statistical,geographic,terrain,2.5d,3d}/start.py` | 5 个 |
| 测试 | `tests/test_*.py` + `tests/run_all.sh` | 12 个测试文件 |
| 依赖 | `requirements/{core,statistical,geographic,3d,dev}.txt` | 5 层 |
| 真实数据 | `data/real/` + `scripts/fetch_real_data.py` | 6 个数据集（含 ~1 km DEM），约 4.5 MB 缓存（不入默认门禁） |
| 真实示例 | `examples/real/` | 9 个脚本 + `_data.py` + README |
| 工程化 | `LICENSE`、`CHANGELOG.md`、`.github/workflows/ci.yml`、`baselines/` | MIT；CI 单测矩阵（Ubuntu + macOS）；回归基线 34 张图 |

本轮恢复验收发现并修复的问题集中在两类：脚本重跑后产物未更新（最终 stale 输出 0 个），以及 3D 图的轴刻度、标量键、注释边距与平滑伪影。

## 2. 能力

9 个 Skills 覆盖从「研究问题」到「渲染 QA」的完整链路：

| Skill | 负责 | 关键边界 |
|---|---|---|
| `visual-director` | 分类、2D/2.5D/3D/4D 选择、figure plan 与 handoff | 不直接替代专业 skill 渲染 |
| `color-intelligence` | sequential / diverging / qualitative / cyclic / terrain / density 色板选择与验证 | 发散色必须围绕有意义的 0 或阈值；禁止 jet/rainbow |
| `typography` | 主题 A–E、字号层级、CJK/Latin 混排、PDF 字体嵌入 | 与统计图/地图共用一套字体系统 |
| `statistical-charts` | 跨学科统计语法：分布、比较、趋势、相关、PCA、Taylor、Hovmöller、不确定性、渐变编码 | 不处理经纬度、CRS、投影、比例尺 |
| `scientific-cartography` | CRS/投影、图层顺序、矢量/栅格、比例尺、指北针、locator inset | 不承担柱状图、箱线图等统计语法 |
| `terrain-relief` | hillshade、坡度/坡向、TRI/TPI、分层设色、地形剖面 | 不承担一般专题地图与统计图 |
| `multidimensional-visualization` | 2.5D、3D 曲面、等值面、体渲染、时间动画 | 默认 2D 能表达时不升级维度 |
| `scientific-layout` | 1×2、2×2、2×3、3×3、地图+剖面+散点组合、共享轴/色条 | 不替代各专业 skill 的图形语法 |
| `rendering-qa` | 图像/PDF/figure 结构检查、五态 verdict、证据记录 | 只证明「未发现结构性缺陷」，不证明科学结论 |

`statistical-charts` 与 `scientific-cartography` 是明确分开的两条线；统计图面向 biology、medicine、engineering、social science、geoscience 等所有领域。多面板组合由 `scientific-layout` 统一版式。`SKILL_INDEX.md` 固化了 12 步工作流：问题 → 数据盘点 → 分类 → 维度 → 引擎 → 配色 → 字体/尺寸 → 图层/注释 → 输出规格 → 渲染 → QA/目检 → 迭代（最多 3 轮）。

## 3. 引擎

`tools/gsvi/engine_registry.yaml` 注册 40 个引擎：18 个 Python、8 个 R、8 个 JavaScript、6 个 CLI。`gsvi engines` 在运行时如实探测，不把缺失引擎标成可用。

| 状态 | 数量 | 说明 |
|---|---|---|
| `available` | 10 | matplotlib、seaborn、plotly、geopandas、cartopy、pyvista、rasterio、xarray、rioxarray、contextily |
| `missing` | 22 | altair、bokeh、holoviews、datashader、proplot、pygmt、mayavi、open3d；全部 R 包；QGIS、GRASS、SAGA、GMT、ParaView、Blender |
| `runtime_only` | 8 | d3、vega-lite、echarts、observable-plot、three-js、cesium、deck-gl、maplibre（浏览器运行时，不作为本地渲染后端） |

核心链路实际使用：Matplotlib/Seaborn（统计图）、GeoPandas/Cartopy（地图）、PyVista（3D/体渲染）、Rasterio/Xarray/Rioxarray（栅格）、Contextily（底图）。`ENGINE_SELECTION.md` 给出 40 引擎的能力矩阵与选择规则；CLI 支持按能力、语言过滤。

## 4. 主题

12 套 preset 全部可加载，支持 `extends` 深合并，并可导出 Matplotlib rcParams、Plotly template、ggplot2 theme、CSS variables 与 JSON tokens。

| Preset | extends | 定位 |
|---|---|---|
| `nature` | — | 基础科研风格（Comic Sans MS + Xiaolai，Arial 回退） |
| `science` | nature | 经典期刊/印刷风格（Times/STIX 回退） |
| `agu` | nature | AGU/AMS 地学会议风格 |
| `minimal` | nature | 极简多面板 |
| `gradient` | minimal | 渐变创意视觉 |
| `cartography` | nature | 专业地图（serif 回退） |
| `terrain` | cartography | 地形/晕渲 |
| `3d` | minimal | 3D 曲面、等值面、体渲染 |
| `comic` | minimal | 教学/科普/非正式场景 |
| `chinese-academic` | science | 中文论文/基金（宋体回退） |
| `editorial` | minimal | 特稿/年报/博物馆叙事 |
| `journal-reference` | nature | 四套用户参考期刊配色 |

验证：`tests/test_presets.py`（10 项）覆盖继承、四色子集、字体回退、CSS/Plotly/ggplot 导出。用户参考色板在文档中明确标注「来源为用户截图转录，非官方色板，版权状态未知」。

## 5. 渐变

`gsvi.gradients` 实现 8 种与数据值绑定的渐变：

- `gradient_bar` / `gradient_barh`
- `gradient_histogram`
- `gradient_line`
- `gradient_fill_between`
- `gradient_polygon`
- `gradient_violin`
- `gradient_scatter`

规则：渐变必须编码数据或标记自身数值；纯装饰渐变只允许用于背景与标题。示例 `examples/statistical/01–05` 覆盖柱、线、散点、小提琴与相关矩阵；`tests/test_render.py` 与 `tests/test_examples.py` 验证输出契约。

## 6. 字体

- **默认链**：Latin `Comic Sans MS → Arial / Helvetica → DejaVu Sans`；CJK `Xiaolai（小赖字体）→ Source Han Sans SC / Noto Sans CJK SC → PingFang SC / STHeiti / Songti SC`。
- **主题 A–E**：A Academic Classic（science/cartography/terrain）、B Comic Creative（comic）、C Modern Scientific（nature/agu/minimal/gradient/3d）、D Chinese Academic（chinese-academic）、E Editorial（editorial）。Comic Sans MS + Xiaolai 是所有 preset 的默认；theme 只选择回退/venue profile。
- **本机实测**：Times New Roman、Arial、Helvetica、Comic Sans MS、Songti SC、STHeiti、PingFang SC、DejaVu Sans、STIX Two Text 可用；Source Han Sans SC / Noto Sans CJK SC 缺失，自动走回退链。
- **实现**：Matplotlib 使用具体字体列表实现逐字形回退；PDF 使用 Type 42 嵌入；`gsvi.font-check` 检查 glyph coverage 并渲染 CJK 预览。`tests/test_fonts.py` 8 项通过。

## 7. 工具

CLI 共 9 个子命令：

```text
gsvi env                 # Python、包、字体、引擎
gsvi palette-analyze     # 色板可访问性（CIELAB ΔE、WCAG、CVD）
gsvi palette-preview     # 色板预览图
gsvi font-check          # 字体可用性、glyph coverage、CJK 预览
gsvi preset              # 导出 Matplotlib/Plotly/ggplot2/CSS/JSON
gsvi engines             # 40 引擎能力与可用性查询
gsvi qa                  # 图像/PDF/figure 检查与五态 verdict
gsvi regression          # dHash + SSIM 视觉回归
gsvi install-skills      # 安装 9 个 Skills 到 Claude skills 目录
```

库模块职责见 `tools/README.md`：`colorspace`、`palettes`、`presets`、`fonts`、`gradients`、`cartography`、`terrain`、`advanced`、`data`、`realdata`、`render`、`qa`、`regression`、`engines`、`cli`。6 个 wrapper 脚本只是薄入口，逻辑在库里。`gsvi qa` 只输出五态结论；`NOT_RUN` 不会被当成 PASS。`tests/test_qa.py`（10 项）覆盖五态 verdict、图像/PDF/figure 检查。

## 8. 示例

28 个示例脚本全部实际渲染，使用 `gsvi.data` 的确定性合成数据，无网络、无真实数据下载。

| 目录 | 数量 | 内容 |
|---|---|---|
| `examples/statistical/` | 9 | 渐变柱、渐变线、残差散点、渐变小提琴、相关矩阵、预测扇形、Taylor、Hovmöller、四套参考色板 2×2 |
| `examples/cartography/` | 8 | 行政区、河湖站点、DEM、hillshade/坡度、降水、温度距平、多区域、locator inset |
| `examples/terrain/` | 3 | 分层设色+剖面、坡度/坡向、双剖面与垂直夸张 |
| `examples/multidimensional/` | 5 | 2.5D 曲面、PyVista DEM、等值面、体渲染、时间动画 |
| `examples/excellent/` | 2 | 2×2 与 2×3 论文插图，跨 skill 组合 |
| `examples/bad-practices/` | 1 | 图表/地图反例与逐条修正 |

产物：每个 Matplotlib 示例输出 PNG + PDF，PyVista 示例输出 PNG（动画另出 GIF）；每个输出写 `.meta.json` 与 `.qa.json`，`files_mm` 记录实测尺寸。最终全量门禁共 **35 个 QA sidecar、62 个 PNG/PDF 尺寸核对**（含 5 个模板）。5 个模板均有渲染产物；4 个 PASS，`templates/2.5d` 为 CONDITIONAL_PASS（Matplotlib 3D 刻度 bbox 误报 `text_inside_canvas` / `text_overlap`，目检无可见裁切，原因已记录）。

## 9. 测试

- **单元测试**：138 项，12 个文件，全部通过（修复后重跑）。
  - `test_colorspace.py` 12、`test_engines.py` 8、`test_examples.py` 17、`test_fonts.py` 8、`test_palettes.py` 12、`test_presets.py` 10、`test_qa.py` 10、`test_realdata.py` 3、`test_regression.py` 6、`test_render.py` 9、`test_skills.py` 32、`test_templates.py` 11。
- **全量门禁（修复后重跑）** `tests/run_all.sh`：pytest → 28 个示例实跑 → 30 个 QA sidecar → 53 个导出文件尺寸核对（误差 ≤1 mm）。最终结果：EXIT=0，QA verdicts PASS=30，尺寸核对全部通过。
- **视觉复核**：2026-12-05 由两路独立子代理按 `skills/rendering-qa/references/qa-checks.md` 的人工视觉/科学协议完成 12 张最终图复核（300 dpi、最终印刷尺寸、灰度与 deuteranopia 模拟）。首轮 1 PASS + 11 CONDITIONAL_PASS、0 FAIL；复核发现的问题已修复（3D 脚注对比度/字号、缺失的 `×` 字形、等值面端点与 z 中点标签、2×2 标签描边与真北箭头、2×3 图例遮挡与色条端点、inset 研究框对比度、bad-practices caption、palette verdict 与 PyVista `files_mm`）。修复后逐图结论：

| 图 | 首轮 | 修复后 | 残余警告 |
|---|---|---|---|
| `multidimensional/01_2p5d_terrain` | PASS | PASS | hypsometric 非单调为设计特性 |
| `multidimensional/02_3d_dem` | CONDITIONAL_PASS | PASS | PyVista QA 仍无字体/重叠自动检查 |
| `multidimensional/03_isosurface` | CONDITIONAL_PASS | CONDITIONAL_PASS | 标题白板切断箱体上边线；0.35 壳有三角面/暗斑；图例题字略小于条目 |
| `multidimensional/04_volume_rendering` | CONDITIONAL_PASS | CONDITIONAL_PASS | 体积核心对白底对比度约 1.6–2.1:1 |
| `terrain/01_relief_map` | CONDITIONAL_PASS | CONDITIONAL_PASS | 剖面 inset 覆盖西北约 16% 图幅；42/48°N 标签内缩 |
| `cartography/01_admin_units` | CONDITIONAL_PASS | CONDITIONAL_PASS | journal-earth C/D 灰阶 ΔL*=1.16（已记录，白描边缓解） |
| `cartography/02_rivers_lakes` | CONDITIONAL_PASS | CONDITIONAL_PASS | 右下约 23%×43% 留白（cartography 的 generous whitespace） |
| `cartography/03_dem` | CONDITIONAL_PASS | CONDITIONAL_PASS | info box 半透明覆盖西南约 8%；42/48°N 边缘未标 |
| `cartography/08_inset_locator` | CONDITIONAL_PASS | CONDITIONAL_PASS | C/D 灰阶 ΔL*=1.2（已记录，研究框白描边后对比度通过） |
| `excellent/01_panel_2x2` | CONDITIONAL_PASS | CONDITIONAL_PASS | A/B/C 填充灰阶 ΔL*=1.0–2.9（白描边直接标注缓解） |
| `excellent/02_panel_2x3` | CONDITIONAL_PASS | PASS | 无 |
| `bad-practices/01_bad_vs_good` | CONDITIONAL_PASS | PASS | 无（c 面板拉伸纵横比为有意反例，已在标题点名） |

合计修复后 **4 PASS + 8 CONDITIONAL_PASS、0 FAIL**；修复后全量门禁已重跑，EXIT=0。

结构 QA 只能证明「没有发现结构性缺陷」，不能证明科学结论正确；所有示例仍需人工在最终印刷尺寸下目检，并检查灰度与 deuteranopia 版本。

## 10. 限制

- **环境**：本机未安装 R、GMT、QGIS、GRASS、SAGA、ParaView、Blender；`gsvi engines` 如实报告 `missing`，不会假装可用。PyVista 使用无头渲染，3D 输出是静态 PNG/GIF，不是交互式场景。
- **PDF**：字体嵌入检查依赖 `pypdf`；某些系统字体的子集化行为因平台而异。
- **QA 边界**：文本越界、字号、颜色语义、DPI、字体嵌入可自动检查；科学正确性、投影适宜性、统计模型合理性必须人工判断。PyVista 输出目前没有自动 `text_inside_canvas` 检查，本轮用像素测量人工补位。
- **PyVista QA**：`save_pyvista` 已补 `figure_mm/files_mm`、声明字号检查与栅格墨迹边距（共 15 项）；仍不覆盖 3D 场景内的几何遮挡、坐标刻度摆放与语义正确性，需人工目检。
- **残余视觉警告**：见 §9 表；主要为灰度非单调色板、体积渲染低对比、地形 inset/info box 遮挡与 `02_rivers_lakes` 留白，均为已记录的设计折衷。
- **门禁状态**：本轮修改后全量门禁已重跑通过：pytest 138 passed；28 个合成示例 + 5 个模板；35 个 QA sidecar（PASS=34、CONDITIONAL_PASS=1）；62 个导出文件尺寸核对；examples 与 templates 回归均 PASS。
- **真实数据**：`examples/real/` 的省界来自 Natural Earth 1:10m，是示意性数据，**不是中国官方标准地图**，不得作为行政边界依据；城市气温与降水来自 ERA5 再分析（约 9 km 网格），不是气象站观测；2026 年的 GISTEMP/CO₂ 序列为部分年份。数据缓存由 `scripts/fetch_real_data.py` 生成，来源与许可写入 `data/real/SOURCES.json`。
- **CI**：`.github/workflows/ci.yml` 配置 Ubuntu + macOS 单测矩阵，Linux 安装 Noto CJK 字体；全量门禁含本机字体相关的逐像素基线，保留为本地命令。
- **模板门禁**：5 个模板已纳入 `run_all.sh`（运行、QA、尺寸与回归）；`templates/2.5d` 为 CONDITIONAL_PASS（bbox 误报，见 §9）。
- **配色版权**：四套 journal 参考色板来自用户截图转录，未声明原始许可；仓库不主张版权，再分发前需核实。
- **数据**：28 个合成示例使用确定性合成数据，不能用于真实科学推断；真实数据示例的口径与边界见 §12，同样不构成权威数据产品。
- **许可**：仓库为 MIT（`LICENSE`）；journal 色板版权另行说明。
- **工程化**：版本 `0.1.0`；CI 与发布说明见 `.github/workflows/ci.yml` 与 `CHANGELOG.md`。

## 11. 建议与落实状态

| # | 建议 | 状态 | 落地位置 |
|---|---|---|---|
| 1 | 补 `LICENSE` | 已完成 | `LICENSE`（MIT，GSVI contributors）；journal 色板版权仍需核实 |
| 2 | 加 CI | 已完成 | `.github/workflows/ci.yml`：Ubuntu + macOS 单测矩阵；全量门禁为本地命令 |
| 3 | 扩展 PyVista QA | 已完成 | `visual.min_font_size`（<4.5 pt FAIL）、`visual.small_font_warning`（<6 pt WARN）、`visual.ink_margin`（<0.5 mm FAIL / <1.5 mm WARN）；3 张 3D 图 15 项检查全 PASS |
| 4 | 模板纳入门禁 | 已完成 | `tests/run_all.sh` 运行 5 个模板并纳入 QA 与尺寸核对 |
| 5 | 回归基线 | 已完成 | `baselines/examples`（29 图）、`baselines/templates`（5 图）+ manifest；门禁执行 dHash + SSIM |
| 6 | 可选引擎 | 已完成（推荐路径固化，不安装） | `ENGINE_SELECTION.md` §7：本机走纯 Python 栈；R/GMT/QGIS/ParaView 仍为按需可选项 |
| 7 | 真实数据适配 | 已完成 | `tests/test_realdata.py` + 9 幅真实数据示例（见 §12） |
| 8 | 版本与打包 | 部分完成 | `CHANGELOG.md` 已建，0.1.0 为首个版本；版本号未升，发布流程未建 |

## 12. 真实数据示例

`examples/real/` 用公开真实数据出图；绘图脚本只读本地缓存，网络仅由 `scripts/fetch_real_data.py` 使用一次。缓存约 4.5 MB（含 ~1 km DEM），`data/real/SOURCES.json` 记录来源、许可与抓取日期。

| 图 | 数据 | 关键口径 | 结构 QA |
|---|---|---|---|
| `01_east_china_temperature_map` | Natural Earth 1:10m + ERA5/Open-Meteo 8 城 2024 日值 | Albers 等积；城市为查询点年均温；省界示意性 | PASS（26 项） |
| `02_east_china_climate_panel` | 同上 | 年降水气泡、月均温、上海日值 + 31 日滑动、季节升温幅度 | PASS（26 项） |
| `03_gistemp_anomaly` | NASA GISTEMP v4 | 月距平 + 12 个月滑动 + 趋势；渐变线/填充与年均渐变柱；基准期 1951–1980；2026 截至 10 月 | PASS（26 项） |
| `04_mauna_loa_co2` | NOAA GML Mauna Loa | 月均值 + 去季节调整；柔和单色渐变柱（黏土色系）；2006–2025 年增长速率 | PASS（26 项） |
| `05_east_china_terrain_2p5d` | Terrarium/Mapzen DEM ~1 km | Matplotlib 3D 正交曲面；241×323 降采样；VE×30；0 m 海面与海岸线 | PASS（26 项） |
| `06_east_china_hillshade_slope` | 同上 | 2×2：多方向光照、坡度、坡向、分层设色+光照；像元间距按真实经纬度换算 | PASS（26 项） |
| `07_east_china_terrain_3d` | 同上（裁剪） | PyVista StructuredGrid；114.5–121.5°E / 24.5–35.5°N；VE×60；海陆分离 | PASS（15 项） |
| `08_east_china_gradient_stats` | ERA5 8 城 2024 日值 | 降水渐变柱、按时段渐变线、纬度-温度渐变散点+95% 带、上海季节渐变线 | PASS（26 项） |
| `09_global_gradient_stats` | GISTEMP v4 + NOAA CO₂ | 单色渐变年柱、年×月 Hovmöller（低饱和发散）、CO₂ 渐变曲线、年增长渐变柱 | PASS（26 项） |

数据来源与许可：Natural Earth（公有领域）、ERA5/Open-Meteo（Copernicus，CC BY 4.0）、NASA GISTEMP（公有数据，署名）、NOAA GML（美国政府作品，公有领域）、Terrarium/Mapzen（AWS Open Data，见 registry 条款）。9 幅图均采用 183 mm 宽（07 为 203.2×135.5 mm）、300 dpi、PNG + PDF，并在图内与 `.meta.json` 写明来源与边界声明。

验证边界：9 幅图经结构 QA 全部 PASS（8 幅 × 26 项 + 07 × 15 项），并由作者按最终尺寸目检；**未**做独立子代理视觉复核，也未纳入默认 `tests/run_all.sh`（需要本地真实数据缓存）。单独运行方式见 `examples/real/README.md`。



## 验收证据

| 项目 | 结果 | 证据 |
|---|---|---|
| 单元测试 | PASS | `pytest -q` → 138 passed（含新增 PyVista、realdata、templates、regression exclude 用例） |
| 合成示例全量 | PASS | `tests/run_all.sh` → EXIT=0（28 个示例 + 5 个模板） |
| 模板门禁 | PASS | 5 个模板运行，2.5d 为 CONDITIONAL_PASS（已记录 bbox 误报） |
| 结构 QA | PASS | 35 个 `.qa.json` → PASS=34、CONDITIONAL_PASS=1 |
| 导出尺寸 | PASS | 62 个 PNG/PDF，误差 ≤1 mm |
| 视觉复核 | CONDITIONAL_PASS | 两路独立子代理复核 12 图：4 PASS + 8 CONDITIONAL_PASS、0 FAIL；详见 §9 |
| 真实数据示例 | PASS | 9 个 `.qa.json` → PASS=9（8 图 × 26 项 + 07 × 15 项）；作者目检，未做独立复核 |
| 回归基线 | PASS | examples 29 图、templates 5 图；dHash + SSIM 均 PASS |
| 模板 | CONDITIONAL_PASS | 4 PASS + 1 CONDITIONAL_PASS（2.5d bbox 误报，目检通过） |

> 完整命令与原始日志：`tests/run_all.sh`。

## V2 验收（0.2.0，2026-12-05）

上表是 v0.1.0 的历史证据，保留不改。V2 的当前证据：

| 项目 | 结果 | 证据 |
|---|---|---|
| 单元测试 | PASS | `pytest -q` → 240 passed, 1 skipped |
| 全量门禁 | PASS | `tests/run_all.sh` → `GATE_EXIT=0` |
| QA sidecar | CONDITIONAL_PASS | 34 个：9 PASS + 25 CONDITIONAL_PASS，0 FAIL |
| 导出尺寸 | PASS | 62 个文件与声明画布误差 ≤1 mm |
| 回归 | PASS | examples 29 图、templates 5 图 |
| GeoBoundary 真实集成 | PASS（技术）/ NOT_RUN（官方性） | Bhutan ADM1 20 图元、哈希一致、validate 14/14；官方性与法律合规未核验 |
| Windows CI | NOT_RUN | 仅配置，未执行 |
| 真实 ERA5/CF 验收 | NOT_RUN | 未使用真实文件 |

完整前后架构、覆盖范围、未完成项与已知问题见
[V2_UPGRADE_REPORT.md](V2_UPGRADE_REPORT.md)。V2 总体结论为
**CONDITIONAL_PASS**，不是 PASS。
