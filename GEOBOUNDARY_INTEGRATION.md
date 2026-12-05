# GeoBoundary 集成（GeoBoundary Integration）

## 结论

- **接口审计 PASS**：审计对象为 GeoBoundary v0.6.0（commit `317613f`）。
- **适配器 PASS**：`gsvi.geoboundary_adapter`，可选依赖、默认禁网、无数据复制；8 项适配器测试通过。
- **真实 SDK 联调 PASS**：已安装 GeoBoundary 0.6.0，真实 `resolve`、`fetch`、几何/CRS/哈希校验均通过。
- **技术集成判定 PASS；地图发布就绪判定 CONDITIONAL_PASS**：边界非官方来源，官方性与目标地区制图合规仍需人工确认。
- GSVI 仍不依赖 GeoBoundary；未安装时使用自带矢量读取器。

## 安装

GeoBoundary 0.6.0 **不在 PyPI 上**（`pip index versions geoboundary` 无结果），需从源码仓库安装：

```bash
.venv/bin/python -m pip install \
  "git+https://github.com/Neiyako/geoboundary.git@317613f"
```

该安装会带入 MCP/HTTP/pydantic 等依赖，因此没有写入 `pyproject.toml` 的必装依赖。GSVI 本身支持 Python ≥ 3.10；GeoBoundary v0.6.0 要求 Python ≥ 3.12。本机验证环境为 Python 3.13.13。

## 审计到的真实 API（v0.6.0）

```python
from geoboundary import GeoBoundary

sdk = GeoBoundary(dataset_root=...)
regions = sdk.resolve(query, level_hint=None, country_hint=None)   # list[Region]
result = sdk.fetch(
    regions[0],
    source="geoboundaries",
    level="ADM1",
    variant="simplified",
    scale="10m",
    bbox=None,
    output_dir=...,
    osm_ref=None,
)                                                                   # BoundaryDataset
frame = result.load_frame()                  # GeoDataFrame
record = result.boundary                     # BoundaryRecord
provenance = result.provenance               # FetchProvenance
result.dataset_path, result.manifest_path, result.dataset_id, result.warnings
```

审计发现：`docs/api.md` 标注 0.5.0，而 `pyproject.toml` 为 0.6.0；文档版本号不一致。适配器只依赖上述 0.6.0 公开表面，不做版本硬编码。

实测行为补充：`resolve(..., level_hint="ADM1")` 对 Singapore/Bhutan 返回的是国家级候选（`level="country"`），`fetch(region, level="ADM1")` 再按参数获取 ADM1 图层。适配器保留这一行为，不把候选的 `level` 当作已获取层级。

## 适配器接口

```python
from gsvi.geoboundary_adapter import (
    GeoBoundaryAmbiguous,
    GeoBoundaryNotFound,
    GeoBoundaryUnavailable,
    fetch_boundary,
    probe,
    provenance_from_result,
    resolve,
)
```

| 函数 | 行为 |
|---|---|
| `probe()` | 检查包是否可导入；未安装返回 `status="missing"`，不抛异常 |
| `resolve(query, ..., allow_network=False)` | 返回候选列表；不做选择 |
| `fetch_boundary(...)` | 获取边界；0 个候选 → `GeoBoundaryNotFound`，多个 → `GeoBoundaryAmbiguous`；默认 `allow_network=False`，网络关闭时抛 `GeoBoundaryNetworkDisabled` |
| `provenance_from_result(result)` | 把 `fetch_boundary` 返回的字典映射为 GSVI provenance 字典 |

`fetch_boundary` 支持透传 `source`、`level`、`variant`、`scale`、`bbox`、`output_dir`、`dataset_root`、`country_hint`。`bbox` 是**数据源相关**的：真实 `geoboundaries` 源明确拒绝 bbox 裁剪并提示改用 `naturalearth`；需要子区域时请先 fetch，再用 `gsvi.geodata.RasterLayer.clip` / GeoPandas `clip` 处理。适配器不会假装 bbox 对所有源都可用。

`provenance_from_result` 把真实返回的结构化许可对象规范化为：

- `license`：许可名称字符串（如 `Creative Commons Attribution 3.0 License`）。
- `license_details`：完整许可对象（URL、署名、商用、再分发、修改声明）。
- `license_url`、`attribution`、`commercial_use`、`redistribution_allowed`。
- `sha256`、`retrieved_at`、`release`、`snapshot_id`。
- `official: false` 与 `official_reason`：Provider 元数据不等于国家官方边界。

## 真实联调证据（2026-12-05）

| 项目 | 结果 | 证据 |
|---|---|---|
| 安装与导入 | `PASS` | GeoBoundary 0.6.0，Python 3.13.13 |
| 真实 SDK 表面 | `PASS` | `GeoBoundary`、`BoundaryDataset`、`resolve`、`fetch`、context manager |
| `resolve("Singapore", country_hint="SGP")` | `PASS` | 1 个候选 |
| `resolve("Bhutan", country_hint="BTN")` | `PASS` | 1 个候选 |
| 真实 `fetch` Bhutan ADM1 | `PASS` | dataset `geoboundaries-BTN-ADM1-ff3b28edb1b0`，20 个 Polygon |
| `bbox` 透传（geoBoundaries） | `NOT_SUPPORTED`（外部限制） | 真实 SDK 抛 `ValidationInputError`：geoBoundaries 不支持 bbox，提示改用 `naturalearth`；改用 fetch 后裁剪 |
| CRS 与几何 | `PASS` | EPSG:4326；20/20 有效；0 空几何 |
| 本地文件哈希 | `PASS` | SHA-256 与来源 `ff3b28ed…` 一致 |
| GeoBoundary 原生 validate | `PASS` | 14/14 检查通过 |
| GeoBoundary 离线 replay | `PASS` | manifest SHA、lockfile 覆盖、数据集指纹、来源身份 4/4 通过 |
| 许可元数据 | `PASS` | CC BY 3.0，署名与来源 URL 可读 |
| GSVI Scientific QA | `CONDITIONAL_PASS` | 6 pass；`scientific.geo.boundary_provenance` warn（非官方边界） |
| 官方性 / 法律合规 | `NOT_RUN` | 未代表任何官方机构或法律顾问核验 |
| 真实网络 fetch 进入 CI | `NOT_RUN` | 网络与数据下载不进入默认测试 |

边界范围：`[88.7528, 26.6749, 92.1209, 28.3419]`。下载缓存与输出位于 `/tmp/gsvi-geoboundary`，**未提交到仓库**。

## 可复现命令

```bash
.venv/bin/python scripts/verify_geoboundary.py \
  --query Bhutan --iso3 BTN --level ADM1 --allow-network
```

脚本执行 probe → resolve → fetch → SHA-256 比对 → `inspect_geo`，失败返回非零。缓存默认在 `/tmp/gsvi-geoboundary`，不会落入版本库。

## 状态矩阵

| 项目 | 状态 |
|---|---|
| 源码/API 审计 | `PASS` |
| fake SDK 契约 | `PASS` |
| 适配器导入安全（未安装时） | `PASS` |
| 真实 SDK 表面 | `PASS` |
| 真实 resolve/fetch（Bhutan ADM1） | `PASS` |
| 原生 validate + replay | `PASS` |
| CRS/几何/哈希 | `PASS` |
| GSVI 地图科学 QA | `CONDITIONAL_PASS` |
| 官方性与制图合规 | `NOT_RUN` |
| 网络 fetch 纳入 CI | `NOT_RUN` |

## 未完成项

- 未核验目标地区（尤其中国边界）的官方性与制图合规；不得把 GeoBoundaries 结果自动当作官方标准地图。
- 未对全部来源（`gbOpen`/`gbHumanitarian`/`gbAuthoritative`）、variant、scale 与 bbox 组合做矩阵测试；本次只验证 Bhutan ADM1 simplified 10m。`bbox` 在 geoBoundaries 源上不支持，已改用 fetch 后裁剪。
- 未做许可法律审查；只记录了 Provider 返回的许可元数据。
- 未把真实网络测试纳入 CI；CI 只运行 fake SDK 与本地哈希逻辑。
- 未提供离线镜像或数据再分发；缓存不入库。
- 未把 GeoBoundary 注册为 GSVI engine；它是数据 SDK，不是渲染引擎。
