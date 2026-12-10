# 华南树种气候适宜性与空间外推风险

**状态：研究原型；石栎通过训练区探索门槛，但未通过预留空间块门槛。不能据此宣称真实迁移、气候适应或野外预测成功。** 正式赛题、评分细则和预开发规则仍待核实。

我们使用种子植物出现记录和气候栅格，研究：在已定义的研究范围和抽样方案下，物种出现网格相对于背景网格的排序，在未参与拟合的空间块里是否稳定？未来气候是否超出训练环境范围？背景是抽样位置，不是确认缺失；相对分数不是物种真实出现概率。

## 重要发现

根据预先写好的方案，使用 GBIF 的四种候选：木荷、石栎、甜槠和青冈；每种在同一清洗与模型设定下执行训练区空间五折。为了避免用全部数据选种后直接宣称成功，先按固定哈希保留空间块，只用训练区选物种，最后对入选物种评估保留块。

| 种子植物 | 原始接口记录数 | 气候有效出现网格 | 训练区森林 AUC 均值 | 训练区探索门 |
|---|---:|---:|---:|---|
| 木荷 *Schima superba* | 1,264 | 80 | 0.673 | 未通过 |
| 石栎 *Lithocarpus glaber* | 1,388 | 54 | **0.714** | **通过** |
| 甜槠 *Castanopsis eyrei* | 2,218 | 59 | 0.659 | 未通过 |
| 青冈 *Quercus glauca* | 3,915 | 94 | 0.658 | 未通过 |

训练区原门槛是5折有效、每折至少5个出现网格、森林 AUC 均值≥0.70且各折≥0.50。按预先规则选择石栎后，在预留空间块的 AUC 为 **0.644**（14个出现网格、482个背景网格），低于预设0.70，所以**综合门未通过**。它是候选研究物种，不是已验证的气候适应模型。四物种来源和样本环境不同，不可把上表当作真实生态预测能力排名。

模型使用1980–2024的 GBIF 搜索 API 记录，以及1970–2000的WorldClim气候基准，存在时间不匹配。搜索接口无本批 DOI，数据可能变化；未核实野生状态的记录被保留并计数。研究窗口只是华南周边矩形，不是省界或专家定义的物种可达区域。2°空间块无缓冲、相邻块可跨组；保留块与训练集来自同一数据库，并非独立现场样地。未来只运行一个 GCM、一个 SSP。单变量范围外标记不是 MESS。结果因此只用于探索和程序验证。

- [研究方案与 Nature / Science 论文对照](docs/Nature_Science调研与研究设计.md)
- [四物种计算前写入 Git 的固定方案](docs/候选物种与预先方案.md)
- [四物种完整结果与复现](docs/四物种实测结果.md)
- [项目提交可直接使用的单段文字](docs/参赛说明模板.md)
- [数据卡与许可](docs/数据卡与引用.md) · [操作与截图](docs/操作与提交手册.md)

## 已实现的流程

1. GBIF 物种匹配和搜索 API 快照、过滤及每气候像元去重；为每个物种输出清洗统计。
2. 当前气候 BIO1、BIO6、BIO12、BIO14；固定采样2,000个有效背景网格，2°空间块；训练区五折比较标准化逻辑回归和随机森林。
3. 随机森林按预先规则筛选物种，再一次性评估保留块；公开所有候选的各折结果，不隐藏失败。
4. BCC-CSM2-MR SSP2-4.5 2041–2060 相对分数及单变量范围外诊断；即使门槛失败也能生成带明显警告的管线演示。
5. 本地HTML、JSON、诊断图及GeoTIFF；单元测试和合成端到端测试。无GPU要求。

此前木荷双变量试点保留在 `src/southclimate/cli.py` 和 `assets/pilot_results.json`，其五折与新实验的训练区五折不同，**不能直接当作变量改进的对照实验**。CSTD 种子质量实验尚未加入本项目，也不证明石栎传播或迁移。

## 从零运行（需要联网，个人电脑）

需要 Python 3.11–3.13 和数 GB 空间。当前四物种流程已在 Linux / Python 3.13 测试；新版本尚未手动测试 Windows 和 macOS。命令在仓库根目录执行。安装前先阅读 [WorldClim条款](https://worldclim.org/about.html)、[GBIF引用说明](https://www.gbif.org/citation-guidelines)：GBIF 各数据集许可不同；WorldClim 数据的再分发及商业用途需要许可。`--accept-worldclim-terms` 表示你已经自行阅读并确认使用条件。

**Windows PowerShell**

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-tested.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pytest -q --disable-warnings
.\.venv\Scripts\python.exe tools/get_climate.py --accept-worldclim-terms
.\.venv\Scripts\python.exe -m southclimate.screening fetch
.\.venv\Scripts\python.exe -m southclimate.screening run
```

**macOS / Linux**

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-tested.txt
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/python -m pytest -q --disable-warnings
.venv/bin/python tools/get_climate.py --accept-worldclim-terms
.venv/bin/python -m southclimate.screening fetch
.venv/bin/python -m southclimate.screening run
```

打开 `outputs/screening/index.html`。`screening_results.json` 有每折 AUC、样本量、过滤统计与输入哈希；`assets/四物种筛选结果.json` 是本次实测的非原始数据摘要。API 快照可能改变，重新运行数字不一定一致。严格复现需依法私下保存原始记录、气候数据和完整环境；哈希本身无法还原数据。

下载器从官方源获取当前19变量和未来19变量的ZIP，但只保留必要栅格；格网/CRS不一致时程序拒绝运行，不会自动重采样。`data/raw/`、`data/climate/` 和 `outputs/` 默认不进 Git。禁止把未经许可的 GBIF 坐标、WorldClim 栅格、模型结果地图、私人材料或 token 上传公开仓库。软件 MIT 许可不覆盖第三方数据。

## 文件结构

```text
src/southclimate/     当前/未来栅格、GBIF、模型、筛选与报告
assets/               本次实测汇总 JSON（不含原始坐标或气候栅格）
docs/                 文献、预先方案、结果、实测截图和提交说明
tools/get_climate.py  从官方获取本地气候数据
tests/                代码单测与合成端到端测试
.github/workflows/    GitHub Actions 自动测试
data/ outputs/        本地生成；默认不提交
```

**正式发表或参赛前**，应使用合法正式下载并列真实GBIF DOI及发布方、核对物种名与野生状态、定义可达区域、评估观测偏差、做带缓冲空间切分、加入独立样地和多模式情景；不足时继续弃判。不要根据一条气候分数推算种子传播、实际迁移或遗传适应。
