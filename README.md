# 华南物种气候分布模型的空间可靠性评估

## 摘要

物种分布模型通常根据出现记录与环境变量的关系估计空间分布。观测记录的不均匀分布和空间自相关可能使随机划分的数据集高估模型的泛化能力。本研究以华南及周边地区的鸟类、蕨类和树种为例，使用 GBIF 出现记录与 WorldClim 气候数据，构建逻辑回归和随机森林模型，并以空间分块交叉验证及空间保留集评估模型排序性能。第二轮七种候选中，白鹇（*Lophura nycthemera*）的随机森林训练区五折 AUC 为 0.782、0.732、0.816、0.670 和 0.693，均值为 0.739；空间保留集 AUC 为 0.651。保留集由相同数据源的空间块构成，结果反映本研究抽样框架下出现点相对于背景点的排序能力，不代表独立野外验证结果或物种真实出现概率。

## 研究区域和数据

研究区域为 103–123°E、17–30°N 的矩形，与华南行政边界和各物种可达区域均不等同。使用中国范围内、具有坐标且未被 GBIF 标记为地理问题的记录；时间范围为 1980–2024 年。每个物种从搜索接口按服务器返回顺序获取至多 5,000 条记录。该方法不是随机抽样，大样本物种的结果受接口截断和返回顺序影响。样本状态、坐标精度及数据发布者许可并不完全一致；代码排除已标记管理、栽培或引入的记录，对状态或精度未知的记录计数后纳入。

当前环境变量采用 WorldClim 2.1 的年平均温度（BIO1）、最冷月最低温度（BIO6）、年降水量（BIO12）和最干月降水量（BIO14），基准期为 1970–2000 年。未来情景采用 BCC-CSM2-MR、SSP2-4.5、2041–2060 年。出现记录时间与气候基准期不完全一致。原始 GBIF 记录及气候栅格不随代码仓库分发。

## 方法

1. 将记录映射到气候像元，同一像元去重；排除明显不符合时间、位置、记录状态和坐标不确定度条件的记录。每个物种至少需要 20 个气候有效出现网格。
2. 从区域内有效像元随机抽取 2,000 个背景网格，背景不等同于已确认不存在。随机种子为 2026。
3. 将样本按 2° 经纬度网格分组。对于块标识 `group`，计算 `sha256("holdout-v1:" + group)`，取前 8 字节的无符号大端整数，模 5 等于 0 的块作为空间保留集。其他空间块使用 `GroupKFold` 进行五折交叉验证，分别计算逻辑回归和随机森林的 AUC 与平均精度。
4. 随机森林使用 200 棵树、每叶最少 5 个样本和全部特征。以训练区五折有效、每折至少 5 个出现网格、平均 AUC ≥ 0.70 且各折 AUC ≥ 0.50 作为探索性筛选规则。从满足规则的候选中选择平均 AUC 最高者；并列时依次按训练出现网格数和学名排序。之后对该物种的空间保留集计算 AUC，与 0.70 的参考阈值比较。
5. 对筛选物种在全部样本上重新拟合模型，生成当前及未来情景下的相对排序分数，并标记未来环境变量是否超出训练样本的单变量范围。该标记不是多变量环境新颖性检验，也不是置信区间。

第二轮方案在计算七种候选之前确定。此前已查看第一轮四种树及石栎的保留集结果，因此整体分析属于多轮探索，而非全程盲法验证。空间块没有缓冲区，相邻块可能分属不同数据集；保留集和训练集来自同一来源。AUC 同时受研究范围、背景抽样和物种观测过程影响，不宜用作物种间预测能力的直接排名。

## 结果

| 物种 | 查询获取记录 | 气候有效出现网格 | 森林五折 AUC | 均值 |
|---|---:|---:|---|---:|
| 中华竹鹧鸪 *Bambusicola thoracicus* | 5,000 | 273 | 0.622 / 0.728 / 0.662 / 0.612 / 0.674 | 0.660 |
| 红耳鹎 *Pycnonotus jocosus* | 5,000 | 少于 20 | — | — |
| *Pycnonotus xanthorrhous* | 5,000 | 58 | 0.826 / 0.745 / 0.685 / 无法计算 / 0.631 | — |
| 白头鹎 *Pycnonotus sinensis* | 5,000 | 少于 20 | — | — |
| 白鹇 *Lophura nycthemera* | 4,186 | 282 | 0.782 / 0.732 / 0.816 / 0.670 / 0.693 | 0.739 |
| 东方乌毛蕨 *Blechnopsis orientalis* | 758 | 94 | 0.319 / 0.621 / 0.475 / 0.436 / 0.767 | 0.524 |
| 密蒙花 *Buddleja officinalis* | 642 | 少于 20 | — | — |

表中“少于 20”表示获取并清洗后气候有效网格数不足以拟合，不表示当地物种稀少。*P. xanthorrhous* 的第四折没有出现样本，无法计算该折 AUC。白鹇训练区五折出现网格数依次为 46、38、57、41、59；空间保留集包含 41 个出现网格和 503 个背景网格，AUC 为 0.650851、平均精度为 0.186106，AUC 低于 0.70 的参考阈值。未来情景中，有效网格的 1.945% 至少有一个变量超出训练样本相应变量的取值范围。未来分数不直接描述扩散、定殖、遗传适应或保护成效。

第一轮四种树的森林训练区 AUC 均值依次为木荷 0.673、石栎 0.714、甜槠 0.659 和青冈 0.658。石栎保留集 AUC 为 0.644。各物种逐折数值、清洗计数与输入哈希见 [`assets/七物种跨类群筛选结果.json`](assets/七物种跨类群筛选结果.json) 和 [`assets/四物种筛选结果.json`](assets/四物种筛选结果.json)。搜索 API 结果可能随时间改变，哈希仅能核验已有数据，不能恢复原始快照。

## 环境配置与运行

代码在 Linux、Python 3.13.18 环境运行。Windows 和 macOS 以下命令提供安装路径，运行环境可能存在差异。项目支持 Python 3.11–3.13，不需要 GPU。使用前请阅读 [GBIF 引用指南](https://www.gbif.org/citation-guidelines)及 [WorldClim 使用条款](https://worldclim.org/about.html)：各 GBIF 数据集许可不同，WorldClim 再分发与商业用途受到限制；代码的 MIT 许可证不覆盖第三方数据。

macOS / Linux：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-tested.txt
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/python -m pytest -q --disable-warnings
.venv/bin/python tools/get_climate.py --accept-worldclim-terms
.venv/bin/python -m southclimate.broad fetch
.venv/bin/python -m southclimate.broad run
```

Windows PowerShell：

```powershell
py -3 -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements-tested.txt
.\.venv\Scripts\python.exe -m pip install --no-deps -e .
.\.venv\Scripts\python.exe -m pytest -q --disable-warnings
.\.venv\Scripts\python.exe tools/get_climate.py --accept-worldclim-terms
.\.venv\Scripts\python.exe -m southclimate.broad fetch
.\.venv\Scripts\python.exe -m southclimate.broad run
```

`--accept-worldclim-terms` 表示使用者已阅读并确认适用条款。脚本从官方来源获取栅格；输入网格和坐标系不一致时中止，不自动重采样。记录快照位于 `data/raw/broad/`，本地报告及栅格结果位于 `outputs/broad/`；这些目录不纳入版本跟踪。第一轮运行命令为 `python -m southclimate.screening fetch` 和 `python -m southclimate.screening run`。正式引用 GBIF 数据应使用合规下载的 DOI 并核对数据集许可；搜索 API 快照没有正式下载 DOI。

## 局限与研究方向

模型没有显式校正空间调查强度，未知野生状态和位置误差可影响结果。部分物种记录的服务器截断可能改变区域代表性。空间分块验证与保留集不能替代独立样地、独立数据来源或时间外推验证。环境模型未纳入土地利用、物种相互作用及扩散过程，单一气候情景不能代表情景不确定性。进一步研究可引入明确的物种可达区、观测过程建模、带缓冲空间分块、多气候模式和独立样地数据。白鹇已有分布建模研究，本项目不主张该物种分布模型的首创性。

## 参考文献

1. GBIF. [Citation guidelines](https://www.gbif.org/citation-guidelines).
2. WorldClim. [About WorldClim and terms of use](https://worldclim.org/about.html).
3. Hijmans RJ. Cross-validation of species distribution models: removing spatial sorting bias and calibration with a null model. *Ecology* (2012). [doi:10.1890/11-0826.1](https://doi.org/10.1890/11-0826.1).
4. Lobo JM, Jiménez-Valverde A, Real R. AUC: a misleading measure of the performance of predictive distribution models. *Global Ecology and Biogeography* (2008). [doi:10.1111/j.1466-8238.2007.00358.x](https://doi.org/10.1111/j.1466-8238.2007.00358.x).
5. Roberts DR et al. Cross-validation strategies for data with temporal, spatial, hierarchical, or phylogenetic structure. *Ecography* (2017). [全文](https://www.wsl.ch/lud/biodiversity_events/papers/Roberts_et_al-2017-Ecography.pdf).
6. 白鹇分布模型研究. *Diversity* 17(12), 836 (2025). [论文](https://www.mdpi.com/1424-2818/17/12/836).
