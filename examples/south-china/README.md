# 华南地理科研图表（真实数据 · 暖色系）

用 GSVI V2 的地理/气候基础设施，基于真实数据生成 7 张华南（广东、广西、海南、福建）科研图。所有图输出 PNG + PDF，并附 `.meta.json`、`.visual-qa.json` 与 `.qa.json`。

## 图表清单

| # | 文件 | 内容 | 方法 |
|---|---|---|---|
| 1 | `01_south_china_temperature_map.py` | 2025 年 10 城年均气温地图 + 城市排序柱状图 | Albers 等积、Natural Earth 省界/水系、范围 104.6–120.2°E / 17.9–27.2°N |
| 2 | `02_south_china_climate_panel.py` | 降水气泡地图、月均温曲线、广州日序列与滑动平均、1→7 月哑铃图 | 2×2 面板 |
| 3 | `03_south_china_terrain_2p5d.py` | 华南地形 2.5D 暖色分层设色 | Terrarium DEM ~1.1 km，VE ×30 |
| 4 | `04_south_china_hillshade_slope.py` | 多方向光照、坡度、坡向、分层设色四面板 | 坡度按真实像元间距计算 |
| 5 | `05_south_china_terrain_3d.py` | PyVista 3D 地表 | VE ×60，暖色地形色阶 |
| 6 | `06_south_china_gradient_stats.py` | 降水渐变柱、月温渐变曲线、纬度–气温回归、城市×日热图 | 渐变编码、95% 均值响应带 |
| 7 | `07_south_china_terrain_profile.py` | 定位图 + A–A′（24.8°N）与 B–B′（110.5°E）地形剖面 | 双线性采样、Haversine 距离 |

## 数据（真实、本地缓存）

| 数据集 | 来源 | 许可 | 说明 |
|---|---|---|---|
| 城市日气候 | Open-Meteo Historical Weather API, `models=era5` | CC BY 4.0（ERA5/C3S） | 2025-01-01–2025-12-31，10 个城市查询坐标；约 9 km 网格再分析，不是气象站观测 |
| 省界/国界/水系 | Natural Earth 1:10m | Public domain | 示意性省界，非中国官方标准地图 |
| 地形 | Terrarium elevation tiles（Mapzen，AWS Open Data） | 见数据源登记 | zoom 7，约 1.1 km，负值为海底，无垂直基准改正 |

城市：广州、深圳、南宁、海口、福州、厦门、桂林、汕头、湛江、三亚。香港、澳门按城市点处理，未绘制同级行政界。

来源登记：[`data/real/south-china/SOURCES.json`](../../data/real/south-china/SOURCES.json)。

## 复现

```bash
.venv/bin/python scripts/fetch_south_china.py   # 联网抓取并缓存真实数据
cd examples/south-china
for f in 0*.py; do ../../.venv/bin/python "$f"; done
```

图表输出到 `examples/south-china/output/`。绘图脚本只读本地缓存，不联网。

## 质量判定

- 结构/视觉 QA：第 5、6 图为 `PASS`，其余 5 图为 `CONDITIONAL_PASS`，警告集中在字号层级、留白与 CVD 分离，无 `FAIL`。
- Scientific QA：未提供科学检查输入，结果为 `NOT_RUN`；不能把结构/视觉 QA 当作科学正确性结论。
- 回归分析（图 6）只描述这 10 个城市查询点，城市点不是随机样本，斜率不作区域推断。

## 配色

暖色系使用 5 套已注册色板（`palettes/catalog.yaml`）：

- `gsvi-sunrise`：奶油黄 → 杏橙 → 珊瑚 → 深绛，用于气温。
- `gsvi-amber`：象牙 → 琥珀 → 焦糖 → 深褐，用于降水。
- `gsvi-terracotta`：奶油 → 陶土 → 赭褐，用于备选暖色顺序编码。
- `gsvi-ember`：浅金 → 橙红 → 朱砂 → 深红，用于坡度与高对比热力。
- `gsvi-warm-terrain`：沙金 → 赭石 → 深棕 → 雪顶奶油，用于 DEM 分层设色。

省域填充使用四种明度拉开的暖色；水体保留低饱和青灰，使暖色陆地更跳。
