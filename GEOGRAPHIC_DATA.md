# 地理数据系统（Geographic Data）

`gsvi.geodata` 提供矢量、栅格读取与对齐检查；`gsvi.geofeatures` 提供水文与基础设施样式辅助；地图家具复用 `gsvi.cartography`。目标是把「数据进入图表前必须成立的假设」显式化，而不是隐藏在一个绘图函数里。

## 矢量 Provider

| 格式 | 扩展名 | 读取后端 |
|---|---|---|
| ESRI Shapefile | `.shp` | GeoPandas / pyogrio |
| GeoJSON | `.geojson`, `.json` | GeoPandas |
| GeoPackage | `.gpkg` | GeoPandas（可指定 `layer`） |
| GeoParquet | `.parquet` | GeoPandas |
| FlatGeobuf | `.fgb` | GeoPandas / GDAL |

```python
from gsvi.geodata import read_vector, write_vector

layer = read_vector(
    "data/boundary.gpkg",
    layer="ADM1",
    target_crs="EPSG:4326",
    bbox=(115, 20, 125, 35),
    repair=True,
)
frame = layer.frame          # GeoDataFrame
layer.provenance             # path, sha256, crs, bounds, format, issues
```

读取时执行：

- 缺失 CRS → provenance 中 `crs-undefined`（`fail`），重投影会直接报错，不猜测 CRS。
- `target_crs` 显式重投影。
- `bbox` 裁剪并记录。
- 无效几何：`repair=True` 时用 `make_valid` 修复并记录修复数量；否则保留无效几何供 Scientific QA 报告。
- 空几何默认丢弃并记录。
- 栅格/矢量格式不支持时列出支持列表。

`write_vector` 根据后缀选择驱动，写盘前保留 CRS。

## 栅格 / DEM Provider

| 格式 | 扩展名 | 后端 |
|---|---|---|
| GeoTIFF（含 COG） | `.tif`, `.tiff` | rasterio |
| VRT | `.vrt` | rasterio |
| ERDAS IMG | `.img` | rasterio |
| NetCDF | `.nc`, `.nc4` | xarray + rioxarray |
| GRIB | `.grib`, `.grib2`, `.grb` | xarray + cfgrib（可选） |
| HDF5 | `.h5`, `.hdf5` | xarray + rioxarray |
| Zarr | `.zarr` | xarray + rioxarray |

```python
from gsvi.geodata import read_raster

dem = read_raster("data/dem.tif")
dem.values, dem.transform, dem.crs, dem.nodata
dem.provenance["sha256"], dem.provenance["resolution"]
```

COG 没有独立扩展名，按 GeoTIFF 路径读取；是否真正为 Cloud-Optimized 由文件内部结构决定，读取器不做虚假承诺。

`RasterLayer` 提供：

- `to_crs(crs)`：重投影。
- `clip(bbox)`：按地理范围裁剪。
- `resample_to(transform, shape, resampling="bilinear")`：重采样到指定网格。
- `hillshade(...)`、`slope_aspect(...)`：调用 `gsvi.terrain`。

没有 CRS/transform 的栅格仍然可读，但科学 QA 会把这些检查标为 `not_run`，不会假设它已地理配准。

## 对齐检查

```python
from gsvi.qa.scientific import inspect_alignment, inspect_grid_alignment

checks = inspect_alignment(vector_layer.frame, raster_layer)
checks += inspect_grid_alignment(
    transform_a, shape_a=(1200, 1500),
    transform_b, shape_b=(1200, 1500),
    tolerance_px=0.5,
)
```

检查 CRS 一致性、矢量是否落在栅格范围内、形状/分辨率一致性以及原点偏移。偏移超过容差给 `warn`，不会静默重采样。

## 地形产品

`gsvi.terrain` 已提供并测试：

- `hillshade`：ESRI 光照模型，支持多方向。
- `slope_aspect`：坡度（度）与坡向（罗盘度）。
- `terrain_ruggedness`：Riley TRI。
- `topographic_position_index`：TPI。
- `contour_interval`：等值线间隔。
- `terrain_profile`：剖面与 Haversine 距离。
- `hypsometric_curve`：面积–高程曲线与积分。
- `hypsometric_tint` / `blend_hillshade`：分层设色与晕渲混合。

垂直夸张必须由调用方显式传入；`hillshade` 的地理网格应使用 `grid_spacing_m(extent, shape)`，否则 z-factor 会掩盖纬度畸变。

## 水文与基础设施

`gsvi.geofeatures` 只处理**已加载的权威图层**：

- `classify_hydrography`：按 `kind` 属性或几何类型汇总。
- `river_width_by_order`：Strahler 等级映射线宽（上限 4 pt）。
- `filter_min_order`：按等级过滤。
- `coastline_from_land`：从陆地面派生的海岸线，明确标注「非官方海岸线产品」。
- `road_widths` / `select_roads`：道路等级映射与过滤，未知等级写入 `unknown_classes`。

这些函数不下载 HydroSHEDS/OSM 数据，也不发明河流或道路。数据获取见 [DATA_SOURCES.md](DATA_SOURCES.md)。

## 地图家具

比例尺、指北针、经纬网、locator inset、图例与信息框继续由 `gsvi.cartography` 与 `scientific-cartography` skill 负责，未重复实现。新增数据 provider 不改变既有地图版式契约。

## 已知限制

- GRIB 需要额外安装 `cfgrib`；未安装时抛 `DependencyUnavailable`。
- FlatGeobuf 依赖 GDAL 驱动；不同平台的 GeoPandas 后端可能不同。
- 矢量重投影使用 GeoPandas；没有内置 CRS 猜测。
- 真实 DEM/气候数据的下载与许可核验不在本模块内。
- 水文/基础设施 provider 目前是「属性辅助 + 读取器」，不是带缓存与下载策略的完整 provider。
