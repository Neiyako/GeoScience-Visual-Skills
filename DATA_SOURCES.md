# 数据源与来源登记（Data Sources）

`data/data-sources.yaml` 是数据源的**登记表**，不是下载器。GSVI 默认不自动下载任何外部数据：网络请求、许可确认与缓存管理由使用者或上层 agent 显式发起。

## 已登记数据源（10 个）

| ID | 类别 | 用途 | URL 状态 | 许可核验 |
|---|---|---|---|---|
| `natural-earth` | 底图 | 国界、海岸线、河流、湖泊 | `NOT_RUN` | 否 |
| `geoboundaries` | 行政边界 | 官方边界候选 | `NOT_RUN` | 否 || `hydrosheds` | 水文 | 河网与流域 | `NOT_RUN` | 否 |
| `openstreetmap` | 基础设施 | 道路、建成区 | `NOT_RUN` | 否 |
| `copernicus-dem` | 地形 | 30 m DEM | `NOT_RUN` | 否 |
| `srtm` | 地形 | 30 m DEM | `NOT_RUN` | 否 |
| `era5` | 气候 | 再分析气温、降水、气压层 | `NOT_RUN` | 否 |
| `nasa-earthdata` | 观测 | GISTEMP 等 | `NOT_RUN` | 否 |
| `noaa` | 观测 | CO₂、气候序列 | `NOT_RUN` | 否 |
| `user-provided` | 本地 | 用户自有数据 | `NOT_RUN` | 不适用 |

每个条目记录 `access`（获取方式）、`formats`、`provenance` 字段、`verification`、`license` 与 `license_verified`。`verification: NOT_RUN` 表示**尚未实际访问或验证该 URL**，不是可用性证明。

### GeoBoundaries 实测记录

2026-12-05 通过 GeoBoundary 0.6.0 对 Bhutan ADM1 做了一次真实获取：20 个 Polygon、EPSG:4326、本地文件 SHA-256 与来源一致，GeoBoundary 原生 validate 14/14、离线 replay 4/4 通过；Provider 返回的许可为 CC BY 3.0（含署名与来源 URL）。这只验证了一个国家、一个层级、一个 variant/scale 组合；不改变登记表的全局 `verification: NOT_RUN`，也不构成官方边界或法律许可结论。详见 [GEOBOUNDARY_INTEGRATION.md](GEOBOUNDARY_INTEGRATION.md)。

## 为什么默认不下载

- 科学数据有许可、署名、版本与地域限制，自动下载会把许可风险转嫁给使用者。
- 边界数据涉及官方性与政治敏感性，尤其不能默认抓取或替换。
- 大型栅格与再分析数据体积大，静默下载会破坏可复现性与磁盘预算。
- 现有 `examples/real/` 使用已提交的本地缓存，门禁完全离线运行。

## 校验与健康检查

```python
from gsvi.datasources import (
    check_local_file,
    get_source,
    health_check,
    list_sources,
    load_registry,
    validate_registry,
)

registry = load_registry()
issues = validate_registry()          # 结构、必填字段、重复 ID
rows = health_check()                 # 本地缓存存在性；URL 状态恒为 NOT_RUN
source = get_source("era5")
```

```bash
gsvi sources                 # 列出登记表
gsvi sources --health        # 本地文件检查 + URL NOT_RUN
gsvi sources --json
```

`health_check()` 只检查本地路径和可选的 `--root` 缓存目录；它**不会**发起 HTTP 请求。

## 数据进入图表的推荐路径

1. 从登记表选择来源，确认许可与版本。
2. 由使用者或上层 agent 获取数据到本地缓存。
3. 用 `gsvi.geodata.read_vector` / `read_raster` 读取，自动得到 SHA-256、CRS、范围与分辨率 provenance。
4. 把来源、版本、许可、获取时间写入 `.meta.json` 或 `scientific_context`。
5. 运行 Scientific QA 的边界来源检查；缺失元数据时结果为 `NOT_RUN` / `INSUFFICIENT_EVIDENCE`。

## 边界

- 表中 `license` 字段是待核验记录，不构成法律意见。
- 中国行政边界：仓库内示例为示意性数据，**不是中国官方标准地图**，不得作为行政边界依据。
- GeoBoundaries 的真实获取与许可核验未在本机执行；见 [GEOBoundary_INTEGRATION.md](GEOBoundary_INTEGRATION.md)。
- 没有为 HydroSHEDS、OSM、Copernicus DEM、ERA5 编写专用下载器；这是有意的最小依赖策略，不代表这些数据不可用。
