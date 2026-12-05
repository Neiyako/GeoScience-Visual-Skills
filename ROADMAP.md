# Roadmap（V2 状态）

状态只使用五态：`PASS` / `CONDITIONAL_PASS` / `FAIL` / `INSUFFICIENT_EVIDENCE` / `NOT_RUN`。`NOT_RUN ≠ PASS`。

| 阶段 | 内容 | 状态 | 已交付 | 未交付 / 限制 |
|---|---|---|---|---|
| 0 | 仓库审计、架构、测试基线 | `PASS` | [ARCHITECTURE.md](ARCHITECTURE.md)、干净基线 138 passed | 无 |
| 1 | Scientific QA / Visual QA 分离 | `PASS` | 独立模块、独立 sidecar、独立判定、测试 | 科学结论仍需同行评审 |
| 2 | 四套视觉系统 | `CONDITIONAL_PASS` | `design-presets/systems.yaml` 路由、测试、文档 | 每套系统未新增专属示例图；字体/色板复用现有 preset |
| 3 | 统计图扩展 | `CONDITIONAL_PASS` | 15 个高级图表函数、chart spec、渐变扩展、测试 | 未为每个图表补齐专属示例与模板；部分模型评估图仅函数级验证 |
| 4 | 地理数据系统 | `CONDITIONAL_PASS` | 矢量/栅格读取、provenance、对齐、地形算法、水文/基础设施样式辅助 | 官方边界官方性未核验；无 HydroSHEDS/OSM 下载器 |
| 5 | DEM / 3D | `CONDITIONAL_PASS` | 既有 PyVista DEM/等值面/体渲染/动画；2D 优先 | 未新增 Plotly 3D 与 PyGMT 适配器 |
| 6 | GeoBoundary Adapter | `CONDITIONAL_PASS` | API 审计、适配器、真实 resolve/fetch（Bhutan ADM1）、哈希与原生 validate 通过 | 边界官方性与法律合规 `NOT_RUN`；网络测试未进 CI |
| 7 | 引擎状态链 | `PASS` | registered → installed → executable → verified → applicable；真实 probe | 非渲染引擎 probe 为 `NOT_RUN` |
| 8 | Scientific Visualization Agent | `CONDITIONAL_PASS` | `FigurePlan`、智能引擎/预设选择、CLI `plan` | 未实现自动「数据检查 → 渲染 → QA → 修复」执行循环 |
| 9 | 科学数据格式与气候工作流 | `CONDITIONAL_PASS` | NetCDF/GRIB/HDF5/Zarr 读取；CF 诊断、月气候态、距平、趋势、Hovmöller、气压层 | 未执行真实 ERA5 文件；无下载与许可流程 |
| 10 | 文档 / 示例 / CI | `CONDITIONAL_PASS` | 新文档、README/CHANGELOG、Windows CI 配置 | Windows CI 未在本机执行；标准化输出目录未推广到全部示例 |

## 下一优先级

1. 核验目标地区边界的官方性与法律合规；GeoBoundary 技术联调已完成。
2. 自动执行循环：把 `FigurePlan`、数据检查、渲染、分项 QA 与修复建议串成可重复的 runner。
3. 为四套视觉系统与新增统计图补齐专属示例、模板和回归基线。
4. 真实 ERA5/CF 文件验证；补齐 GRIB 依赖说明与样例。
5. 在 CI 上实际运行 Windows job，修复平台差异后把状态从 `NOT_RUN` 升级。

## 不做的事

- 不删除既有 preset、色板、示例或 skill。
- 不为通过门禁修改回归基线。
- 不把未运行的测试、未安装的工具、未获取的数据标成 PASS。
- 不用示例数据成功代替真实科学验证。
