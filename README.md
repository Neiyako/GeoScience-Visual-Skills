# 可爱风科研绘图 Skills（GSVI）

> 一套主打「可爱风」的科研绘图 Skills 体系：用 Comic Sans MS + 小赖字体、奶油纸底色、柔和色板与圆润线条，把统计图、地图、地形和 3D 图做得既专业又可爱。流程不是只给设计建议，而是可执行、可复现、可 QA。

[![CI](https://github.com/Neiyako/GeoScience-Visual-Skills/actions/workflows/ci.yml/badge.svg)](https://github.com/Neiyako/GeoScience-Visual-Skills/actions/workflows/ci.yml)
[![Release](https://img.shields.io/github/v/release/Neiyako/GeoScience-Visual-Skills)](https://github.com/Neiyako/GeoScience-Visual-Skills/releases)
[![License: MIT](https://img.shields.io/badge/license-MIT-blue.svg)](LICENSE)
[![Python](https://img.shields.io/badge/python-3.10%2B-blue.svg)](pyproject.toml)

![可爱风真实数据示例](docs/images/hero.jpg)

**9 个 Claude Code Skills · 12 套设计预设 · 33 个语义色板 · 40 个引擎注册 · 37 个可执行示例 · 5 个模板**

## 可爱，但不失严谨

- **默认就是可爱风**：12 套 preset 全部优先使用 **Comic Sans MS + Xiaolai（小赖字体）**；中文有手写温度，英文与数字保留 Comic Sans 的圆润感。
- **`comic` preset 是完整方案**：奶油纸 `#fffaf0`、2 pt 描边、点状网格、`gsvi-pastel` 色板，适合教学、科普、组会与开源项目配图。
- **可爱不等于不严谨**：定量编码、色板可访问性、最小字号、导出尺寸、结构 QA 与 dHash + SSIM 回归照常执行；可爱是视觉语言，不是降低标准的理由。
- **正式场合可切换**：期刊或学位论文可用 `journal-reference`、`chinese-academic` 换回正式字体，同一套 figure plan 与 QA 流程不变。

## 真实数据 × 可爱风展示

下面 9 张图全部由 `examples/real/` 的脚本从仓库内真实数据缓存生成，输出 PNG + PDF + SVG，并附带 `.meta.json` 与 `.qa.json`。9 张图的导出规格与结构 QA 均为 **PASS**。图中的中文使用小赖字体，拉丁与数字使用 Comic Sans MS；可爱是默认外观，结论与数据不受影响。

| | | |
|---|---|---|
| ![华东气温地图](docs/images/gallery-01-temperature-map.jpg) | ![气候季节结构](docs/images/gallery-02-climate-panel.jpg) | ![GISTEMP](docs/images/gallery-03-gistemp.jpg) |
| **华东 2024 年均气温**<br>Albers 等积投影地图 + 8 城市柱状对比 | **城市气候季节结构**<br>地图、月均温、日序列与升温幅度 2×2 | **全球温度距平 1880–2026**<br>渐变时间序列 + 最近 20 年柱状 |
| ![Mauna Loa CO2](docs/images/gallery-04-co2.jpg) | ![2.5D 地形](docs/images/gallery-05-terrain-2p5d.jpg) | ![光照坡度坡向](docs/images/gallery-06-hillshade-slope.jpg) |
| **莫纳罗亚 CO₂ 1958–2026**<br>月均值、去季节调整与年增长 | **华东地形 2.5D**<br>约 1 km DEM，垂直夸张 ×30 | **光照 / 坡度 / 坡向**<br>多方向山体阴影 + 分层设色四面板 |
| ![3D 地形](docs/images/gallery-07-terrain-3d.jpg) | ![华东渐变统计](docs/images/gallery-08-gradient-east-china.jpg) | ![全球渐变统计](docs/images/gallery-09-gradient-global.jpg) |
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

- **12 套可执行 preset**：`nature`、`science`、`agu`、`minimal`、`gradient`、`cartography`、`terrain`、`3d`、`comic`（可爱风完整方案）、`chinese-academic`、`editorial`、`journal-reference`。支持 `extends` 深合并，可导出 Matplotlib rcParams、Plotly template、ggplot2 theme、CSS variables 与 JSON tokens。
- **33 个语义色板**：按 sequential / diverging / qualitative / cyclic / terrain / density 分类。发散色围绕有意义的 0 或阈值；定性色不插值成渐变；禁止 jet/rainbow。
- **40 个引擎注册表**：18 个 Python、8 个 R、8 个 JavaScript、6 个 CLI。`gsvi engines` 在运行时如实探测，缺失引擎标为 `missing`，不假装可用。
- **结构化 QA**：`PASS` / `CONDITIONAL_PASS` / `FAIL` / `INSUFFICIENT_EVIDENCE` / `NOT_RUN` 五态，`NOT_RUN ≠ PASS`；检查文本越界、最小字号、DPI、字体嵌入、导出尺寸与图像结构。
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

运行单元测试与全量门禁：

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
目标：在本机部署 GeoScience Visual Skills，并验证安装。

1. 克隆仓库到 ~/GeoScience-Visual-Skills（若目录已存在，先询问是否复用）：
   git clone https://github.com/Neiyako/GeoScience-Visual-Skills.git ~/GeoScience-Visual-Skills
   cd ~/GeoScience-Visual-Skills

2. 创建虚拟环境并安装：
   python3 -m venv .venv
   .venv/bin/pip install -e ".[dev,statistical,geographic,three-d]"

3. 检查引擎：
   .venv/bin/python -m gsvi.cli env
   如实报告 missing 引擎；不要额外安装 R、GMT、QGIS、GRASS、SAGA、ParaView、Blender。

4. 运行单元测试：
   .venv/bin/python -m pytest -q
   必须全部通过（当前基线 138 passed）。

5. 安装 9 个 Skills 到 Claude Code：
   .venv/bin/python -m gsvi.cli install-skills --target ~/.claude/skills
   若提示同名 skill 已存在，先列出冲突并询问，不要直接覆盖。

6. 运行全量门禁：
   bash tests/run_all.sh
   若仅因本机缺少 Comic Sans MS / Xiaolai 字体导致逐像素回归差异，报告差异；不要修改 baselines/。

7. 输出报告：仓库路径、Python 与关键包版本、gsvi env 摘要、pytest 结果、
   已安装 skills 列表、门禁结论（PASS / CONDITIONAL_PASS / FAIL / NOT_RUN）。

约束：除克隆仓库与 pip 安装外，不要联网下载示例数据；不要修改全局配置；
不要删除或覆盖用户文件；任何一步失败先报告，不要跳过测试，也不要把 NOT_RUN 当成 PASS。
```

## 目录

```
DESIGN_SYSTEM.md          设计原则、色板语义、渐变规则、字体与版式
SKILL_INDEX.md            9 个 Skills 的路由表与 12 步工作流
ENGINE_SELECTION.md       40 个引擎的能力矩阵与选择规则
CONTRIBUTING.md           Skill 格式、统计/地图分线、合成数据政策
SKILLS_INSTALL.md         把 9 个 Skills 安装到 Claude Code
ENGINEERING_REPORT.md     工程验收报告与已知问题记录
skills/                   9 个 SKILL.md + 各自一层 references/
design-presets/           12 套 YAML，可导出 Matplotlib/Plotly/ggplot2/CSS/JSON
palettes/                 33 个语义色板 + catalog.yaml + 预览
tools/gsvi/               核心 Python 包与 CLI
tools/*/                  6 个薄封装脚本
examples/                 37 个示例：28 个合成数据 + 9 个真实数据
data/                     合成数据说明 + data/real 真实数据缓存与来源
tests/                    pytest 与 tests/run_all.sh
templates/                5 个起始模板：statistical / geographic / terrain / 2.5d / 3d
baselines/                dHash + SSIM 回归基线
docs/images/              README 展示图（由 examples/real 输出压缩生成）
requirements/             core / statistical / geographic / 3d / dev
```

## 设计系统

![色板预览](docs/images/palettes.jpg)

- **字体**：默认走可爱风，preset 优先使用 **Comic Sans MS + Xiaolai（小赖字体）**；Arial / Times / Source Han / Songti 作为缺字回退。Matplotlib 使用具体字体列表实现逐字形回退，PDF 使用 Type 42 嵌入。`comic` 进一步提供奶油纸底色、粗描边、点状网格与 `gsvi-pastel` 色板；若期刊明确禁止非正式字体，可切换到 `journal-reference` 等正式主题。
- **渐变**：`gsvi.gradients` 实现 bar、barh、hist、line、fill_between、polygon、violin、scatter 的渐变编码。渐变必须编码数据或标记自身数值；纯装饰渐变只用于背景与标题。
- **用户参考色板**：`journal-soft`、`journal-muted`、`journal-earth`、`journal-pastel` 来自用户提供的截图转录，每套含 10–12 色全集与推荐的 4–6 色子集；分析结论如实标为 PASS / CONDITIONAL_PASS / FAIL。**不是官方期刊色板，版权状态未知，再分发前需自行核实。**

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
| `templates/` | statistical / geographic / terrain / 2.5d / 3d 起始模板 |

合成示例全部使用 `gsvi.data` 的确定性合成数据，无网络、无真实数据下载。每个输出都写 `.meta.json` 与 `.qa.json`，导出尺寸记录在 `files_mm`。

## CLI 与 Python API

```bash
gsvi env
gsvi palette-analyze journal-soft
gsvi palette-preview --kind qualitative --out palettes/preview/qualitative.png
gsvi font-check --preset nature --preview palettes/preview/fonts-nature.png
gsvi preset journal-reference --format css --out build/journal.css
gsvi engines --capability gradient --language python
gsvi qa examples/statistical/output/01_gradient_bar.png
gsvi regression capture --source examples/statistical/output --baseline out/baseline-statistical
gsvi regression check --baseline out/baseline-statistical --current examples/statistical/output
gsvi install-skills --target ~/.claude/skills
```

Python API 的入口是 `gsvi.render.save_figure`：一次调用完成 PNG/PDF 保存、元数据 sidecar 与结构 QA。3D 使用 `gsvi.render.save_pyvista`，动画使用 `gsvi.render.save_animation`。

## 测试与验收

- **138 个 pytest 用例**：颜色空间、色板、preset、字体、引擎、QA 五态、回归、Skills 格式、示例与模板契约、真实数据 roundtrip。
- **全量门禁** `tests/run_all.sh`：单元测试 → 全部合成示例 → 5 个模板 → QA sidecar → 导出尺寸核对 → 与 `baselines/` 的 dHash + SSIM 回归。任一 FAIL / INSUFFICIENT_EVIDENCE / NOT_RUN、尺寸超出 1 mm 或回归 FAIL 即失败。
- **当前门禁结果**：`pytest 138 passed`；35 个 QA（34 PASS + 1 CONDITIONAL_PASS）；62 个导出文件尺寸吻合；examples 回归 29 张、templates 回归 5 张全 PASS。
- **CI**：GitHub Actions 在 Ubuntu + macOS 上运行 138 个单元测试（Linux 安装 Noto CJK 字体）。全量门禁含逐像素回归，基线依赖本机字体，因此在本地运行。

结构 QA 只能证明「没有发现结构性缺陷」，不能证明科学结论正确。所有示例仍需人工在最终印刷尺寸下目检，并检查灰度与 deuteranopia 版本。

## 已知限制

- **环境**：当前机器未安装 R、GMT、QGIS、GRASS、SAGA、ParaView、Blender；`gsvi engines` 会如实报告 `missing`。PyVista 使用无头渲染；3D 示例输出静态 PNG/GIF，不是交互式场景。
- **PDF**：字体嵌入检查依赖 `pypdf`；某些系统字体的子集化行为可能因平台而异。示例默认使用本机可解析的字体链。
- **QA 边界**：文本越界、字号、颜色语义、DPI、字体嵌入等可自动检查；科学正确性、投影适宜性、统计模型合理性必须人工判断。
- **配色版权**：四套 journal 参考色板来自用户截图转录，未声明原始许可；仓库不主张其版权，再分发前请核实。
- **示例数据**：`examples/` 下 28 个合成示例不能用于真实科学推断；`examples/real/` 的 9 幅图使用 Natural Earth、ERA5（Open-Meteo）、NASA GISTEMP 与 NOAA CO₂ 的真实数据，由 `scripts/fetch_real_data.py` 生成缓存，来源与许可见 `data/real/SOURCES.json`。边界为示意性数据，非中国官方标准地图。
- **许可**：代码与文档以 MIT 发布，见 [LICENSE](LICENSE)。

## 文档

- [DESIGN_SYSTEM.md](DESIGN_SYSTEM.md) — 设计原则、色板语义、字体与版式
- [SKILL_INDEX.md](SKILL_INDEX.md) — 9 个 Skills 的路由与 12 步工作流
- [ENGINE_SELECTION.md](ENGINE_SELECTION.md) — 40 个引擎的能力矩阵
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

## License

代码与文档以 [MIT](LICENSE) 发布。四套 journal 参考色板来自用户截图转录，仓库不主张其版权；再分发前请自行核实。
