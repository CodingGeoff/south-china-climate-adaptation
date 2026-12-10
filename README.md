# 华南物种气候适宜性与外推风险

> **状态：可运行研究原型，不是已验证的适应或迁移预测。** 实测木荷案例的空间验证未通过项目预设的探索门槛；未来图只能作为程序演示，不能用于保护决策。正式赛题、评分与预开发规则需向组委会核实。

本项目研究的问题是：**给定物种出现记录与气候背景，模型能否在未参与训练的空间块中区分出现网格与背景网格？在一个未来气候情景中，有哪些环境变量超出训练范围？** 我们不声称解决了物种适应、生存、定殖或实际迁移。

木荷 *Schima superba* 是本次种子植物试点，并非由种子性状自动推算传播。项目支持用其他植物做 GBIF API 查询，但必须重做分类、可达区、敏感性和数据质量审查；`run` 中的气候窗口及情景预设仍需人工适配，不能直接宣称所有物种适用。尚未加入 CSTD 种子数据；此前 CSTD 的种子质量探索是独立实验，不构成此模型的验证。

## 当前真实结果

本次 GBIF API 快照返回 1,264 条木荷记录；在 103–123°E、17–30°N 的**教学矩形**、1980–2024、坐标和年份过滤及每气候像元去重后，最终获得 **80 个有气候值的出现网格**，另抽 2,000 个背景网格。矩形并非华南行政界线或经生态学论证的物种可达区；背景不代表确定缺失。采样存在系统偏差。

| 模型 | 5 折空间 AUC（逐折） |
|---|---|
| 标准化逻辑回归 | 0.544、0.633、0.538、0.480、0.634 |
| 随机森林 | 0.442、0.695、0.543、0.546、0.617 |

空间验证不是独立现场验证，随机森林模型**未通过预设管理门槛**（5折有效、每折至少5个出现网格、均值≥0.70且每折≥0.50；这不是统计定律）。不得挑最佳折宣称模型有效。结果 JSON 在 [`assets/pilot_results.json`](assets/pilot_results.json)，原始数据因许可和敏感性不随仓库发布。**搜索 API 不提供本批数据的正式下载 DOI**，后续论文级研究应走 GBIF 正式下载并逐数据集引用。API 数据会变化，本次输入哈希不能使今后 API 查询自动得到同一快照。

## 功能和输出

- 查询 GBIF 物种匹配及坐标记录（API 上限内顺序截取），自动日志与来源元数据；不得当作完整正式下载。
- 年份、范围、明确非野生状态、坐标不确定度、网格去重等基础检查；缺失的野生状态和坐标不确定度**保留但计数**，绝不视作已核验。多数详细质量检查仍需人工复核。
- 从 WorldClim 2.1 当前 BIO1/BIO12 建立出现—背景样本；固定2°网格 GroupKFold、5折、逻辑回归和随机森林，报告逐折 AUC 与平均精度。
- 读取 BCC-CSM2-MR SSP2-4.5 2041–2060 未来气候，输出当前及未来相对分数、超出训练数据变量范围的二值图。该范围检查不是 MESS，也不捕捉多变量组合新颖性。
- 产出自包含 HTML 报告、机器可读 JSON、诊断图与本地 GeoTIFF。模型未达门槛时，HTML 明确提示无法用于预测结论，但仍输出标为诊断的未来图以便测试代码。
- 单元测试、合成端到端测试、GitHub Actions 配置；不需要 GPU。

**所有分数只是给定背景和模型设定下的相对排序，不是物种真实出现概率。** 只有一个未来气候模式和一个 SSP，不提供情景不确定性；当前气候为1970–2000，记录跨1980–2024，存在时间不匹配。未建土地利用、土壤、传粉、种群遗传、传播障碍，也未开展现场外部验证。

## 快速开始（个人电脑，需联网下载原数据）

推荐 Python 3.11–3.13，至少几 GB 空间；本机实测 Linux/Python 3.13，其他系统需自行测试。下面的 `<...>` 不需要替换；所有命令从项目根目录运行。科学数据下载和使用前请先阅读 [WorldClim 使用条款](https://worldclim.org/about.html) 与 [GBIF 引用说明](https://www.gbif.org/citation-guidelines)。WorldClim 通常允许学术和非商业使用，未经许可不可再分发或商业使用；实际以原网站当时条款为准。

Windows PowerShell：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-tested.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pytest -q
.\.venv\Scripts\python.exe tools/get_climate.py --accept-worldclim-terms
.\.venv\Scripts\python.exe -m southclimate.cli fetch-gbif --species "Schima superba" --limit 1500
.\.venv\Scripts\python.exe -m southclimate.cli run
```

macOS/Linux：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-tested.txt
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/python -m pytest -q
.venv/bin/python tools/get_climate.py --accept-worldclim-terms
.venv/bin/python -m southclimate.cli fetch-gbif --species 'Schima superba' --limit 1500
.venv/bin/python -m southclimate.cli run
```

气候下载脚本从 WorldClim 官方站下载两个 ZIP，只提取必要的当前两张单波段 TIF 与未来 19 波段栅格；文件可能较大。生成 `outputs/run/index.html`，双击可离线查看；`results.json` 包含配置、清洗计数、逐折评价和文件 SHA-256。Git 默认忽略 `data/raw/`、`data/climate/` 和 `outputs/`；严禁直接把未经许可的栅格或原始记录推到公开仓库。

如果下载超时，先检查网络并重新运行；不要从未知镜像下载冒充官方数据。如果网格 CRS、尺寸、分辨率、起点不一致或含非平凡 scale/offset，程序会拒绝运行，不会悄悄重采样。若更改物种/情景/范围，不得只替换文件而保留旧报告文字，须同步检查代码及文档中硬编码的范围、时间和情景。

## 仓库结构

```text
src/southclimate/  GBIF、清洗、空间模型、栅格和报告
assets/            非原始数据的实测汇总 JSON
 tests/            单元测试和合成端到端测试
 tools/            官方气候数据下载工具
 docs/             科学方案、数据卡、提交材料与操作手册
 .github/workflows/ 自动化测试配置
 data/ outputs/    本地运行生成，默认忽略，不提交
```

## 如何使用真实结果

先看 `outputs/run/index.html` 顶部状态；再看各折正例与背景数量、AUC，以及模型对未来气候的超范围标记。出现单类别折或出现点不足，指标不能计算，门槛失败。空间块同折分组避免同一块泄漏，但相邻块仍可能跨折且没有缓冲；2° 分组只是粗略检验，不能证明空间独立。平均精度依赖背景抽样比例，不可跨不同样本比例简单比较。

建议先阅读 [`docs/科学设计与验证.md`](docs/科学设计与验证.md)、[`docs/数据卡与引用.md`](docs/数据卡与引用.md)、[`docs/操作与提交手册.md`](docs/操作与提交手册.md) 和 [`docs/参赛说明模板.md`](docs/参赛说明模板.md)。正式提交前要通过文档列出的数据、生态与赛规验收，不能把试点失败结果改写成项目成功。

## 开源与引用

代码以 MIT 许可发布；**许可不覆盖 GBIF 数据、WorldClim 数据、第三方图片或其他外部材料**。贡献者名称和许可由实际团队在公开发布前确认。引用本仓库请更新 `CITATION.cff`，并分别按 GBIF 和 WorldClim 要求引用原始数据、底层发布机构及论文。不得在公开仓库上传受保护物种的精确坐标或令牌；见 [SECURITY.md](SECURITY.md)。
