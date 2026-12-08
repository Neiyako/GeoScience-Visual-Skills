# 可爱风科研绘图 Skills（GSVI）

[English](README.en.md) · **简体中文** · [在线文档站](https://neiyako.github.io/GeoScience-Visual-Skills/)

> **GeoScience Visual Skills (GSVI)** 是一套「可爱风」科研绘图 Skills + Python 工具包：用 Comic Sans MS + 小赖字体、奶油纸底色、柔和色板与圆润线条，把统计图、地图、地形和 3D 图做得既专业又可爱。流程不是只给设计建议，而是可执行、可复现、可 QA。

**GSVI (GeoScience Visual Skills)** is a Claude Code skills bundle and Python toolkit for publication-grade scientific and geoscience figures — statistical charts, thematic maps, terrain relief and 2.5D/3D surfaces — with a cute default style (Comic Sans MS + Xiaolai), 12 design presets, 59 semantic colour palettes, and automated Scientific QA / Visual QA. Every figure is generated from runnable scripts, so results are reproducible and machine-checked rather than suggested.

[![CI](https://github.com/Neiyako/GeoScience-Visual-Skills/actions/workflows/ci.yml/badge.svg)](https://github.com/Neiyako/GeoScience-Visual-Skills/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Neiyako/GeoScience-Visual-Skills)](https://github.com/Neiyako/GeoScience-Visual-Skills/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

![可爱风真实数据示例：华东气温地图，cute-style real-data example gallery](docs/images/hero.jpg)

**9 个 Claude Code Skills · 12 套设计预设 · 4 套视觉系统 · 59 个语义色板 · 40 个引擎注册 · 46 个可执行示例 · 5 个模板 · 328 项测试**

> V2 在不移除任何既有 preset、色板、示例或 skill 的前提下，新增独立的 **Scientific QA** 与 **Visual QA**、结构化 Figure Plan、地理/气候数据基础设施、引擎状态链与四套视觉系统路由。科学判定与视觉判定不再混为一谈；未运行的检查写 `NOT_RUN`，不写 `PASS`。

## 可爱，但不失严谨

- **默认就是可爱风**：12 套 preset 全部优先使用 **Comic Sans MS + Xiaolai（小赖字体）**；中文有手写温度，英文与数字保留 Comic Sans 的圆润感。
- **`comic` preset 是完整方案**：奶油纸 `#fffaf0`、2 pt 描边、点状网格、`gsvi-pastel` 色板，适合教学、科普、组会与开源项目配图。
- **可爱不等于不严谨**：定量编码、色板可访问性、最小字号、导出尺寸、结构 QA 与 dHash + SSIM 回归照常执行；可爱是视觉语言，不是降低标准的理由。
- **正式场合可切换版式**：期刊或学位论文可用 `journal-reference`、`chinese-academic` 的版式与色板；固定主字体仍是 Comic Sans MS + Xiaolai。若期刊明确要求其他字体，必须由用户显式提出，并记录为 STANDARD 例外或 CUSTOM tokens。

## 真实数据 × 可爱风展示

下面 9 张图全部由 `examples/real/` 的脚本从仓库内真实数据缓存生成，输出 PNG + PDF + SVG，并附带 `.meta.json` 与 `.qa.json`。9 张图的结构 QA 为 **PASS**；V2 的视觉 QA 已重跑，9 张全部为 **CONDITIONAL_PASS**（主要警告为灰度分离、CVD 分离、字号种类与留白），0 FAIL。图中的中文使用小赖字体，拉丁与数字使用 Comic Sans MS；可爱是默认外观，结论与数据不受影响。这些真实示例没有附带 Scientific QA 输入，其科学正确性判定为 **NOT_RUN**，不能把结构/视觉 QA 的结果当成科学通过。

| | | |
|---|---|---|
| ![华东 2024 年均气温地图，East China 2024 annual mean temperature map](docs/images/gallery-01-temperature-map.jpg) | ![城市气候季节结构图，urban climate seasonal structure panel](docs/images/gallery-02-climate-panel.jpg) | ![全球温度距平 1880–2026，global temperature anomaly time series](docs/images/gallery-03-gistemp.jpg) |
| **华东 2024 年均气温**<br>Albers 等积投影地图 + 8 城市柱状对比 | **城市气候季节结构**<br>地图、月均温、日序列与升温幅度 2×2 | **全球温度距平 1880–2026**<br>渐变时间序列 + 最近 20 年柱状 |
| ![莫纳罗亚 CO2 曲线，Mauna Loa CO2 record](docs/images/gallery-04-co2.jpg) | ![华东地形 2.5D 渲染，East China 2.5D terrain relief](docs/images/gallery-05-terrain-2p5d.jpg) | ![山体阴影 坡度 坡向四面板，hillshade slope aspect panels](docs/images/gallery-06-hillshade-slope.jpg) |
| **莫纳罗亚 CO₂ 1958–2026**<br>月均值、去季节调整与年增长 | **华东地形 2.5D**<br>约 1 km DEM，垂直夸张 ×30 | **光照 / 坡度 / 坡向**<br>多方向山体阴影 + 分层设色四面板 |
| ![PyVista 3D 地表模型，PyVista 3D terrain surface](docs/images/gallery-07-terrain-3d.jpg) | ![华东气候渐变统计图，gradient-encoded climate statistics](docs/images/gallery-08-gradient-east-china.jpg) | ![全球气候渐变统计图，global gradient climate chart](docs/images/gallery-09-gradient-global.jpg) |
| **PyVista 3D 地表**<br>约 1 km DEM，垂直夸张 ×60 | **气候渐变编码**<br>降水、温度与纬度关系的 2×2 面板 | **全球气候渐变统计**<br>时间序列与分布的渐变编码 |

数据来源：Natural Earth（公有领域）、ERA5 / Open-Meteo（CC BY 4.0）、NASA GISTEMP v4、NOAA GML、Terrarium / Mapzen DEM（AWS Open Data）。省界为示意性数据，非中国官方标准地图，不得作为行政边界依据。来源、许可与提取方式见 [data/real/SOURCES.json](data/real/SOURCES.json) 和 [examples/real/README.md](examples/real/README.md)。

## 两条明确分开的线路

| 线路 | Skill | 负责 | 不负责 |
|---|---|---|---|
| 统计图 | `statistical-charts` | 跨学科图表语法：分布、比较、趋势、相关、PCA、Taylor、Hovmöller、不确定性、渐变编码 | 经纬度、CRS、投影、比例尺 |
| 地图 | `scientific-cartography` | CRS、投影、图层顺序、行政区/栅格、比例尺、指北针、locator inset | 柱状图、箱线图、Taylor 等统计语法 |
| 地形 | `terrain-relief` | DEM、hillshade、坡度/坡向、TRI/TPI、分层设色、地形剖面 | 一般专题地图与统计图 |
| 多维 | `multidimensional-visualization` | 2.5D、3D 曲面、等值面、体渲染、时间动画 | 默认 2D 就能表达的图 |
| 统筹 | `visual-director` | 分类、2D/2.5D/3D/4D 选择、figure plan 与 handoff | 直接替代专业 skill 渲染 |

`statistical-charts` 明确面向 biology、medicine、engineering、social science、geoscience 等所有领域；地图与空间假设只属于 `scientific-cartography`。两者组合的多面板图由 `scientific-layout` 统一版式，`color-intelligence` 与 `typography` 横切所有线路，最后由 `rendering-qa` 做结构检查。

## 核心能力

- **12 套可执行 preset**：`nature`、`science`、`agu`、`minimal`、`gradient`、`cartography`、`terrain`、`3d`、`comic`（可爱风完整方案）、`chinese-academic`、`editorial`、`journal-reference`。支持 `extends` 深合并，可导出 Matplotlib rcParams、Plotly template、ggplot2 theme、CSS variables 与 JSON tokens。`design-presets/manifest.yaml` 固定公开契约，本地新增 YAML 不会改变 preset 数量。
- **4 套视觉系统**：`cute`、`academic`、`nature-editorial`、`modern-data`，通过 `design-presets/systems.yaml` 路由到现有 preset；不复制字体与色板。
- **59 个语义色板**：按 sequential / diverging / qualitative / cyclic / terrain / density 分类。发散色围绕有意义的 0 或阈值；定性色不插值成渐变；禁止 jet/rainbow。
- **40 个引擎注册表**：18 个 Python、8 个 R、8 个 JavaScript、6 个 CLI。状态链区分 registered / installed / executable / verified / applicable；`verify-engine` 会生成真实产物后才标 verified，其余如实 `NOT_RUN`。
- **Scientific QA（42 个检查）**：数据维度、缺失、类型、单位、时间顺序；矢量 CRS、几何有效性、经纬度范围、边界来源；栅格配准、分辨率、方向、对齐；样本量、CI、因果措辞、多重比较、插值、对数坐标与色标范围。独立写入 `.scientific-qa.json`。
- **Visual QA（18 个检查）**：字号与层级、图例遮挡、面板间距、灰度与 deuteranopia 分离、文字对比度、墨量、画布比例、期刊宽度/DPI/格式。独立写入 `.visual-qa.json`；合并 `.qa.json` 仅为向后兼容。
- **Figure Plan**：`gsvi.plan.plan_figure()` 把问题转成结构化计划（图表、数据映射、统计、坐标轴、颜色、字体、图例、面板、引擎、输出、QA、假设与待确认问题），可写 JSON 交接给下游。
- **地理与气候数据基础设施**：矢量 SHP/GeoJSON/GPKG/GeoParquet/FlatGeobuf 与 GeoTIFF/COG/NetCDF/GRIB/HDF5/Zarr 读取、CRS/bbox/修复/对齐、SHA-256 provenance；CF 诊断、距平、趋势、Hovmöller、气压层与纬度加权平均。
- **GeoBoundary 可选集成**：v0.6.0 真实 resolve/fetch 已联调（Bhutan ADM1，20 个图元，EPSG:4326，SHA-256 一致，原生 validate 14/14）；默认禁网，边界官方性与许可合规仍需人工确认。
- **扩展统计图**：ECDF、ridgeline、ROC/PR、校准、残差、Bland–Altman、bootstrap CI、forest、Kaplan–Meier、PCA biplot、平行坐标、相关矩阵、雷达图，以及渐变 heatmap/hexbin/KDE/contour。
- **真实数据示例**：地图、统计、2.5D、地形坡面与 PyVista 3D，全部可从本地缓存复现。
- **回归基线**：dHash + SSIM 对比 `baselines/`，视觉改动不再靠肉眼记忆。

## 快速开始

```bash
git clone https://github.com/Neiyako/GeoScience-Visual-Skills.git
cd GeoScience-Visual-Skills
python3 -m venv .venv
.venv/bin/pip install -e ".[dev,statistical,geographic,three-d]"
.venv/bin/python -m gsvi.cli env
```

运行单元测试与全量门禁（当前基线：327 passed, 1 skipped）：

```bash
.venv/bin/python -m pytest -q
bash tests/run_all.sh
```

重跑真实数据示例（使用 `data/real/` 的本地缓存，不联网）：

```bash
for f in examples/real/0*.py; do .venv/bin/python "$f"; done
```

生成配色预览：

```bash
.venv/bin/python -m gsvi.cli palette-preview --out palettes/preview/all.png
```

## Agent 一键部署

把下面整段提示词粘给 Claude Code、Codex 或其他能执行命令的 agent，即可完成安装、验证与 Skills 接入：

```text
把 https://github.com/Neiyako/GeoScience-Visual-Skills 部署到 ~/GeoScience-Visual-Skills：
克隆后运行 python3 -m venv .venv && .venv/bin/pip install -e ".[dev,statistical,geographic,three-d]"，
再运行 .venv/bin/python -m gsvi.cli env、.venv/bin/python -m pytest -q（应 327 passed, 1 skipped）、bash tests/run_all.sh，
并用 .venv/bin/python -m gsvi.cli install-skills --target ~/.claude/skills 安装 9 个 Skills。
同名 skill 先问我；不装 R/GMT/QGIS，不改全局配置，不把 NOT_RUN 当 PASS；
最后报告安装路径、pytest 结果、skills 列表与门禁结论。
```

## 目录

```
ARCHITECTURE.md           仓库审计、V2 架构、阶段计划与验证政策
DESIGN_SYSTEM.md          设计原则、色板语义、渐变规则、字体、版式与四套视觉系统
SCIENTIFIC_QA.md          科学正确性检查、五态判定、API 与边界
VISUAL_QA.md              视觉/输出检查、阈值、期刊约束与边界
DATA_SOURCES.md           10 个数据源登记、provenance 与不自动下载政策
GEOGRAPHIC_DATA.md        矢量/栅格读取、CRS、对齐、地形、水文与基础设施
GEOBOUNDARY_INTEGRATION.md GeoBoundary v0.6.0 审计、适配器与真实联调证据
ROADMAP.md                V2 各阶段五态状态与下一优先级
V2_UPGRADE_REPORT.md      V2 验收报告：前后架构、测试、限制与未完成项
SKILL_INDEX.md            9 个 Skills 的路由表与 12 步工作流
ENGINE_SELECTION.md       40 个引擎的能力矩阵、状态链与选择规则
CONTRIBUTING.md           Skill 格式、统计/地图分线、合成数据政策
SKILLS_INSTALL.md         把 9 个 Skills 安装到 Claude Code
ENGINEERING_REPORT.md     工程验收报告与已知问题记录
skills/                   9 个 SKILL.md + 各自一层 references/
design-presets/           12 套 YAML + manifest.yaml + systems.yaml
palettes/                 59 个语义色板 + catalog.yaml + 预览
tools/gsvi/               核心 Python 包与 CLI
tools/*/                  6 个薄封装脚本
examples/                 37 个示例：28 个合成数据 + 9 个真实数据
data/                     合成数据说明 + data/real 缓存 + data-sources.yaml
tests/                    pytest 与 tests/run_all.sh
templates/                5 个起始模板：statistical / geographic / terrain / 2.5d / 3d
baselines/                dHash + SSIM 回归基线
docs/images/              README 展示图（由 examples/real 输出压缩生成）
scripts/                  fetch_real_data.py 与 verify_geoboundary.py 等数据/联调脚本
requirements/             core / statistical / geographic / 3d / dev
```

## 设计系统

![59 个语义色板预览，59 semantic colour palettes preview](docs/images/palettes.jpg)

- **强制设计执行**：`DESIGN_CONSTITUTION.md` + `design-presets/constitution.yaml` 是强制规则；`gsvi.design.DesignSession` 负责加载 tokens、初始化适配器、审计实时图与 PNG/PDF/SVG 产物、修正安全项，并在 STRICT 失败时把产物移入 `.gsvi-rejected/`，交付路径不留文件。默认 `strict`；`standard` 需要具名 `DesignException`；`custom` 仍强制内部一致。设计 QA 是独立的第三份报告（`.design-qa.json`），不与科学/视觉 QA 合并。
- **字体**：默认走可爱风，preset **固定使用** **Comic Sans MS + Xiaolai（小赖字体）**；Arial / Times / Source Han / Songti 作为缺字回退。Matplotlib 使用具体字体列表实现逐字形回退，PDF 使用 Type 42 嵌入。`comic` 进一步提供奶油纸底色、粗描边、点状网格与 `gsvi-pastel` 色板；若期刊明确禁止非正式字体，必须由用户显式要求其他字体，并记录为 STANDARD 例外或 CUSTOM tokens；切换 preset 本身不改变固定主字体。
- **渐变**：`gsvi.gradients` 实现 bar、barh、hist、line、fill_between、polygon、violin、scatter 的渐变编码。渐变必须编码数据或标记自身数值；纯装饰渐变只用于背景与标题。
- **用户参考色板**：`journal-soft`、`journal-muted`、`journal-earth`、`journal-pastel`（各 10–12 色）以及 2026 年新增的 `journal-nature`、`journal-science`、`journal-lancet`、`journal-nejm`、`journal-cell`、`journal-wong`、`journal-medical`、`journal-immunology`、`journal-diverging`、`journal-biomed-pastel`、`gradient-2026-*` 四组，以及 2026-12-08 转录的 `journal-spectrum` 九色定性组与 `journal-sky`/`journal-cobalt`/`journal-orchid`/`journal-blush`/`journal-ochre`/`journal-rose` 六套三段色阶，均来自用户提供的截图转录；分析结论如实标为 PASS / CONDITIONAL_PASS / FAIL，并给出推荐子集。**不是官方期刊色板，版权状态未知，再分发前需自行核实。**

## 示例

| 目录 | 内容 |
|---|---|
| `examples/statistical/` | 9 个跨学科统计图：渐变柱、渐变线、残差散点、渐变小提琴、相关矩阵、预测扇形、Taylor、Hovmöller、四套参考色板 2×2 |
| `examples/cartography/` | 8 个合成岛屿地图：行政区、河湖站点、DEM、hillshade/坡度、降水、温度距平、多区域、locator inset |
| `examples/terrain/` | 3 个地形图：分层设色+剖面、坡度/坡向、双剖面与垂直夸张 |
| `examples/multidimensional/` | 5 个 2.5D/3D/4D：2.5D 曲面、PyVista DEM、等值面、体渲染、时间动画 |
| `examples/excellent/` | 2×2 与 2×3 论文插图，展示跨 skill 组合 |
| `examples/bad-practices/` | 图表与地图反例，以及逐条修正 |
| `examples/real/` | 9 个真实数据示例：气温地图、气候面板、GISTEMP、CO₂、2.5D、坡度/坡向、3D、渐变统计 |
| `examples/design-enforcement/` | 合规图通过设计审计；默认色图被 STRICT 拒绝且不交付文件 |
| `templates/` | statistical / geographic / terrain / 2.5d / 3d 起始模板 |

合成示例全部使用 `gsvi.data` 的确定性合成数据，无网络、无真实数据下载。每个输出都写 `.meta.json` 与 `.qa.json`，导出尺寸记录在 `files_mm`；`design-enforcement` 示例额外写 `.design-qa.json`。

## CLI 与 Python API

```bash
gsvi env
gsvi plan "比较 1991–2020 与 2021–2024 的生长季升温" --rows 240 --time --json
gsvi systems --json
gsvi sources --health --json
gsvi verify-engine matplotlib --status
gsvi palette-analyze journal-soft
gsvi palette-preview --kind qualitative --out palettes/preview/qualitative.png
gsvi font-check --preset nature --preview palettes/preview/fonts-nature.png
gsvi design verify-presets
gsvi design audit out/fig.png out/fig.pdf out/fig.svg --preset nature
gsvi design batch out/a.png out/b.png
gsvi preset journal-reference --format css --out build/journal.css
gsvi engines --capability gradient --language python
gsvi qa examples/statistical/output/01_gradient_bar.png
gsvi regression capture --source examples/statistical/output --baseline out/baseline-statistical
gsvi regression check --baseline out/baseline-statistical --current examples/statistical/output
gsvi install-skills --target ~/.claude/skills
```

Agent 生成图的入口是 `gsvi.design.DesignSession`：一次会话完成 Constitution/tokens 加载、adapter rc 初始化、实时图审计、安全项修正、PNG/PDF/SVG 保存、产物审计和 STRICT 交付门，并写 `.qa.json`、`.visual-qa.json`、`.scientific-qa.json`（传入 `scientific_checks=` 时）与 `.design-qa.json`。`gsvi.render.save_figure` 仍保留给旧代码，是结构 QA 写入器，不单独构成设计合规证据。3D 使用 `gsvi.render.save_pyvista`，动画使用 `save_animation`；Figure Plan 使用 `gsvi.plan.plan_figure` / `write_plan`。

## 测试与验收

- **328 个 pytest 用例**（327 passed，1 个环境相关 skip）：颜色空间、色板、preset、字体、引擎状态链、QA 五态与分项报告、回归、Skills 格式、示例与模板契约、真实数据 roundtrip、地理/栅格读取、统计数据、气候工作流、Figure Plan、数据源登记与 GeoBoundary 适配器，以及 85 个设计强制测试（Constitution、tokens、适配器、auditor、enforcement、DesignSession、对抗场景、CLI）。
- **全量门禁** `tests/run_all.sh`：单元测试 → 全部合成示例 → 5 个模板 → QA sidecar → 导出尺寸核对 → 与 `baselines/` 的 dHash + SSIM 回归。任一 FAIL / INSUFFICIENT_EVIDENCE / NOT_RUN、尺寸超出 1 mm 或回归 FAIL 即失败。
- **当前门禁结果**：`pytest 327 passed, 1 skipped`；默认门禁 42 个 QA sidecar（11 PASS + 31 CONDITIONAL_PASS，0 FAIL）；77 个导出文件尺寸吻合；examples 回归 29 张、templates 回归 5 张全 PASS（新增的 `design-enforcement` 合规图是 extra，未纳入既有基线）。真实示例另行重跑：9 个视觉 QA 全部 CONDITIONAL_PASS，0 FAIL；科学 QA 未提供输入，判定 NOT_RUN。
- **CI**：GitHub Actions 在 Ubuntu + macOS + Windows 上运行 328 个单元测试（Linux 安装 Noto CJK 字体）。Windows job 已配置但尚未在远端或本机执行，状态为 `NOT_RUN`。全量门禁含逐像素回归，基线依赖本机字体，因此在本地运行。

结构 QA 只能证明「没有发现结构性缺陷」，不能证明科学结论正确。Scientific QA、Visual QA 与 Design QA 是三条独立线路：分别检查数据/统计/空间假设、可读性与输出约束、以及 Constitution/token 合规。Design QA 的 `PASS` 只表示设计合规，不代表科学或视觉通过。所有示例仍需人工在最终印刷尺寸下目检，并检查灰度与 deuteranopia 版本。未提供 Scientific QA 输入的示例，其科学判定是 `NOT_RUN`。

## 已知限制

- **环境**：当前机器未安装 R、GMT、QGIS、GRASS、SAGA、ParaView、Blender；`gsvi engines` 会如实报告 `missing`。GeoBoundary 0.6.0 仅为联调安装在项目 venv 中，不是 GSVI 必装依赖。PyVista 使用无头渲染；3D 示例输出静态 PNG/GIF，不是交互式场景。
- **macOS 可编辑安装**：Python 3.13 的 `site.py` 会跳过带 UF_HIDDEN 标志的 `.pth`，导致 `import gsvi` 失败。处理方式是升级 setuptools，并对 `.venv/lib/python*/site-packages/__editable__*.pth` 执行 `chflags nohidden`；若系统反复重置该标志，可把 `tools/gsvi` 符号链接到 `.venv/lib/python*/site-packages/gsvi` 作为开发环境兜底。这是本机环境问题，不是仓库代码缺陷。
- **PDF**：字体嵌入检查依赖 `pypdf`；某些系统字体的子集化行为可能因平台而异。示例默认使用本机可解析的字体链。
- **QA 边界**：Scientific QA 只能检查可测的数据/统计/空间假设，不能证明领域结论；Visual QA 不能发现遮挡关键数据或误导性坐标轴截断。科学正确性与最终印刷可读性仍需人工判断。
- **GeoBoundary**：可选集成已完成真实联调：Bhutan ADM1 20 个图元、EPSG:4326、本地文件 SHA-256 与来源一致、GeoBoundary 原生 validate 14/14 通过。GSVI 不依赖它，也不会自动下载边界；网络必须显式开启。边界官方性、目标地区制图合规与法律许可审查仍为 `NOT_RUN`。详见 [GEOBOUNDARY_INTEGRATION.md](GEOBOUNDARY_INTEGRATION.md)。
- **Agent 执行循环**：V2 提供 Figure Plan 与分项 QA，但尚未实现自动「检查 → 渲染 → QA → 修复」闭环；关键科学参数未知时仍需向用户提问。
- **示例覆盖**：四套视觉系统、每个新增统计图和气候工作流尚未各自配齐专属示例与模板；真实 ERA5/CF 文件未用于验收。
- **配色版权**：四套 journal 参考色板来自用户截图转录，未声明原始许可；仓库不主张其版权，再分发前请核实。
- **示例数据**：`examples/` 下 28 个合成示例不能用于真实科学推断；`examples/real/` 的 9 幅图使用 Natural Earth、ERA5（Open-Meteo）、NASA GISTEMP 与 NOAA CO₂ 的真实数据，由 `scripts/fetch_real_data.py` 生成缓存，来源与许可见 `data/real/SOURCES.json`。边界为示意性数据，非中国官方标准地图。
- **许可**：代码与文档以 MIT 发布，见 [LICENSE](LICENSE)。

## 文档

- [ARCHITECTURE.md](ARCHITECTURE.md) — 审计、前后架构与验证政策
- [SCIENTIFIC_QA.md](SCIENTIFIC_QA.md) — 科学正确性审核
- [VISUAL_QA.md](VISUAL_QA.md) — 视觉与输出审核
- [DATA_SOURCES.md](DATA_SOURCES.md) — 数据源登记与来源政策
- [GEOGRAPHIC_DATA.md](GEOGRAPHIC_DATA.md) — 地理数据系统
- [GEOBOUNDARY_INTEGRATION.md](GEOBOUNDARY_INTEGRATION.md) — GeoBoundary 集成与未验证项
- [ROADMAP.md](ROADMAP.md) — V2 阶段状态
- [V2_UPGRADE_REPORT.md](V2_UPGRADE_REPORT.md) — V2 验收报告
- [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) — 设计原则、色板语义、字体与版式
- [SKILL_INDEX.md](SKILL_INDEX.md) — 9 个 Skills 的路由与 12 步工作流
- [ENGINE_SELECTION.md](ENGINE_SELECTION.md) — 40 个引擎的能力矩阵与状态链
- [SKILLS_INSTALL.md](SKILLS_INSTALL.md) — 安装到 Claude Code
- [CONTRIBUTING.md](CONTRIBUTING.md) — 贡献与数据政策
- [ENGINEERING_REPORT.md](ENGINEERING_REPORT.md) — 工程验收报告
- [data/README.md](data/README.md) / [examples/real/README.md](examples/real/README.md) — 数据与真实示例
- [CHANGELOG.md](CHANGELOG.md) — 版本记录

## 安装 Skills

```bash
.venv/bin/python -m gsvi.cli install-skills --target ~/.claude/skills
```

`--copy` 生成冻结副本，`--force` 覆盖同名 skill。细节见 [SKILLS_INSTALL.md](SKILLS_INSTALL.md)。

## 常见问题（FAQ）

**GSVI 是什么？**
GeoScience Visual Skills（GSVI）是一套面向科研绘图的 Claude Code Skills 与 Python 工具包（`gsvi` CLI + `gsvi.render` API）。它把「研究问题 → Figure Plan → 渲染 → 结构 / 视觉 / 科学 QA」串成可执行流程，默认输出可爱风（Comic Sans MS + 小赖字体）。

**它和 Matplotlib、R ggplot2、Plotly 是什么关系？**
不是替代品，而是建立在这些引擎之上的**风格与质控层**。仓库登记了 40 个引擎（18 Python、8 R、8 JavaScript、6 CLI），12 套 preset 可导出 Matplotlib rcParams、Plotly template、ggplot2 theme、CSS variables 与 JSON tokens。可以只取设计系统，也可以跑完整流程。

**可爱风适合正式论文吗？**
适合教学、科普、组会与开源项目配图。期刊或学位论文可切换到 `journal-reference`、`chinese-academic` 的版式与色板；固定主字体仍是 Comic Sans MS + Xiaolai，其他字体需用户显式指定并记录例外。Figure Plan 与 QA 流程保持不变。

**支持中文和 CJK 字体吗？**
支持。默认 CJK 字体链为小赖字体 → Source Han Sans SC → Noto Sans CJK SC → PingFang SC；Matplotlib 按字形回退，PDF 使用 Type 42 嵌入，`gsvi font-check` 可检查缺字与回退。

**运行需要联网吗？**
不需要。单元测试、合成示例与真实数据示例都从仓库内缓存运行。GeoBoundary 集成默认禁网，联网必须显式开启。

**数据从哪来，可以商用吗？**
28 个合成示例使用确定性合成数据，不能用于真实科学推断；`examples/real/` 的 9 幅图使用 Natural Earth、ERA5 / Open-Meteo、NASA GISTEMP v4、NOAA GML 与 Terrarium DEM，来源与许可见 [data/real/SOURCES.json](data/real/SOURCES.json)。代码与文档以 MIT 发布。

**为什么不只生成图，还要做 QA？**
Scientific QA（42 项）、Visual QA（18 项）与 Design QA 是三条独立线路，分别检查数据 / 统计 / 空间假设、可读性 / 输出约束与 Constitution/token 合规。未运行的检查记为 `NOT_RUN`，不冒充 `PASS`。

**AI 助手如何直接使用这个仓库？**
README 的「Agent 一键部署」段落可整段粘贴给 Claude Code、Codex 等能执行命令的 agent；机器可读索引见 [llms.txt](llms.txt)。

## 引用

如果 GSVI 对你的论文、课程或项目有帮助，可按 [CITATION.cff](CITATION.cff) 引用：

```bibtex
@software{gsvi2026,
  title  = {GeoScience Visual Skills (GSVI)},
  author = {Neiyako},
  year   = {2026},
  url    = {https://github.com/Neiyako/GeoScience-Visual-Skills},
  note   = {Claude Code skills for publication-grade scientific and geoscience figures}
}
```

## License

代码与文档以 [MIT](LICENSE) 发布。四套 journal 参考色板来自用户截图转录，仓库不主张其版权；再分发前请自行核实。
