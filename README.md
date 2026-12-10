# 华南鸟类分布模型的空间可靠性评估

## 摘要

机会性物种记录的观测强度在空间上并不均匀。仅使用随机划分评价物种分布模型，可能混淆环境关系与空间邻近效应。本研究基于华南及周边十种鸟类的 GBIF 记录与 WorldClim 气候变量，对比随机森林的随机交叉验证、空间分块交叉验证及最近训练出现网格距离零模型。按训练区空间交叉验证规则选择的长尾缝叶莺（*Orthotomus sutorius*），五折 AUC 为 0.749、0.784、0.777、0.813、0.726，均值为 0.770；同源空间保留集 AUC 为 0.869。使用 2025 年未参与训练的出现网格作后续年份比较，森林 AUC 为 0.857，距离零模型为 0.857。两者的接近表明，在该测试设计中，仅凭距离训练出现网格的远近即可获得相近的排序分数，环境变量的独立贡献不能从 AUC 高低直接确定。

这些评价使用出现—背景样本，而非经系统调查确认的出现—缺失样本；空间保留集与 2025 年样本均来自 GBIF，同源性、抽样偏差及多轮筛选限制了结果的解释。项目提供可运行的比较流程及完整结果，不将其作为独立野外验证或保护决策依据。

![基于实测汇总数据生成的报告截图](figures/validation-report.png)

## 研究设计

### 研究区域与数据

研究区域为 103–123°E、17–30°N 的矩形，既不等同于华南行政边界，也不等同于各物种的可达区域。查询限定 GBIF 国家代码 CN、有坐标、无地理问题、1980–2024 年及研究矩形；标记为其他国家或地区代码的记录不会自动纳入。每种按服务器返回顺序获取至多 5,000 条记录。十种候选中有八种达到该上限，结果受接口截断和返回顺序影响，不能视为随机样本。搜索 API 快照没有正式下载 DOI。

气候变量为 WorldClim 2.1 的 BIO1、BIO6、BIO12、BIO14，基准期为 1970–2000 年；其时间范围与观测年份不完全相同。未知野生状态与坐标不确定度的记录计数后纳入：长尾缝叶莺历史快照中，5,000 条记录均缺失 `establishmentMeans`，其中 4,802 条缺失坐标不确定度。程序排除显式标记的栽培、管理或引入记录、过大坐标误差和其他不符合条件的记录，并将出现点按气候像元去重。原始记录和气候数据不在仓库分发。

### 模型与比较

每种最多抽取 2,000 个有效背景网格，随机种子为 2026。背景网格不是确认不存在。随机森林使用 200 棵树、每叶至少 5 个样本；同时计算逻辑回归结果。研究比较：

1. **随机五折**：对训练区样本使用 `StratifiedKFold` 分层随机划分。
2. **空间五折**：按 2° 经纬度网格划分空间组，使用 `GroupKFold`；相邻空间组之间没有缓冲区。
3. **距离零模型**：以测试网格到训练出现网格的最近大圆距离的负数为分数，反映空间邻近效应，不包含气候变量。距离零模型不是完整的空间偏差校正。
4. **同源空间保留集**：在建模前按空间块标识的固定 SHA-256 哈希保留约五分之一空间块。背景是在排除全部已知出现网格后抽样，包括保留块的出现网格，因此该保留集并非严格标签盲法。
5. **后续年份比较**：选择物种和观察空间保留集后，以 1980–2024 年样本拟合模型，使用 2025 年相同来源记录中未出现在训练样本网格内的出现网格进行评价；背景不与训练样本或 2025 年出现网格重叠。选择对象及测试方案的先后关系见 [PROTOCOL.md](PROTOCOL.md)。

随机与空间验证针对不同的预测任务，折与折之间不能视为独立重复试验，AUC 差异不构成显著性检验。记录采样强度、空间范围及背景设计都会影响 AUC，不能据此对物种的生态预测难度进行简单排名。

### 物种筛选

空间五折均有效、每折出现网格至少 5 个、森林平均 AUC ≥0.70 且各折 AUC ≥0.50 为探索性筛选规则。在符合规则的物种中，按空间 AUC 均值、训练区出现网格数及学名字母顺序选择一个物种，之后计算其空间保留集森林及零模型 AUC。保留集出现网格至少 5 个且森林 AUC ≥0.70 作为额外内部指标。规则及十种候选在该批计算之前写入本地 Git；此前已进行两轮物种探索并查看其部分保留集结果，整体属于多轮探索。提交顺序可核对分析流程，但不能替代第三方时间戳或完整盲法预注册。

## 结果

| 物种 | 出现网格 | 随机五折森林 AUC | 空间五折森林 AUC | 空间五折距离零模型 AUC |
|---|---:|---:|---:|---:|
| *Pycnonotus aurigaster* | 494 | 0.823 | 0.704 | 0.716 |
| *Copsychus saularis* | 588 | 0.749 | 0.600 | 0.684 |
| *Orthotomus sutorius* | 399 | 0.852 | **0.770** | 0.797 |
| *Spilopelia chinensis* | 650 | 0.774 | 0.614 | 0.724 |
| *Acridotheres cristatellus* | 610 | 0.793 | 0.668 | 0.734 |
| *Prinia inornata* | 665 | 0.752 | 0.600 | 0.693 |
| *Dendrocitta formosae* | 357 | 0.766 | 0.664 | 0.713 |
| *Parus minor* | 27 | 0.632 | 无法计算 | 无法计算 |
| *Zosterops simplex* | 563 | 0.741 | 0.636 | 0.715 |
| *Egretta garzetta* | 686 | 0.776 | 0.654 | 0.713 |

表中各列为相应五折 AUC 均值。*Parus minor* 有一空间折不含出现网格，因此不计算完整空间五折均值。其余九种在本次随机划分的均值均高于空间划分，且空间距离零模型均值均高于空间森林均值；这是对当前样本和划分方案的描述，不表示两类验证针对相同部署情境，也不构成统计显著性结论。

长尾缝叶莺的训练区五折出现网格数依次为 77、43、44、61、37。该物种同源空间保留集包括 137 个出现网格、460 个背景网格，森林 AUC 为 0.868732、距离零模型 AUC 为 0.841582。2025 年查询返回 3,199 条记录，去重与气候有效性处理后，从不属于训练样本网格的出现网格中得到 61 个，并抽取 2,000 个不重叠的背景网格；森林 AUC 为 0.857037、平均精度为 0.141658，距离零模型 AUC 为 0.857373。2025 年背景并非真实缺失，平均精度也受出现与背景的采样比例影响。

逐折结果、清洗计数、查询条件、数据哈希与其他候选见 [十物种空间评估](assets/十物种空间评估.json) 和 [后续年份评估](assets/后续年份评估.json)。两轮较早研究的结果见 [四树种评估](assets/四物种筛选结果.json) 和 [七物种评估](assets/七物种跨类群筛选结果.json)。运行环境系统时钟与会话日期不一致；汇总中 `queried_utc` 是未经校准的环境时钟读数，不作为权威采集时间。

## 可复现运行

代码在 Linux、Python 3.13.18 上运行，支持 Python 3.11–3.13，不需要 GPU。Windows 与 macOS 可使用下述安装路径，实际运行环境可能存在差异。使用前应阅读 [GBIF 引用指南](https://www.gbif.org/citation-guidelines)及 [WorldClim 使用条款](https://worldclim.org/about.html)。各 GBIF 数据集许可不同；WorldClim 再分发及商业用途受到限制。代码的 MIT 许可证不覆盖第三方数据。`--accept-worldclim-terms` 表示使用者已阅读并确认适用条款。

macOS / Linux：

```bash
python3 -m venv .venv
.venv/bin/python -m pip install -r requirements-tested.txt
.venv/bin/python -m pip install --no-deps -e .
.venv/bin/python -m pytest -q --disable-warnings
.venv/bin/python tools/get_climate.py --accept-worldclim-terms
.venv/bin/python -m southclimate.regional fetch
.venv/bin/python -m southclimate.regional run
.venv/bin/python -m southclimate.temporal fetch
.venv/bin/python -m southclimate.temporal run
.venv/bin/python -m southclimate.report --regional outputs/regional/regional_results.json --temporal outputs/temporal/temporal_results.json
```

Windows PowerShell 中使用 `py -3 -m venv .venv` 创建虚拟环境，并将以上 `.venv/bin/python` 替换为 `.\.venv\Scripts\python.exe`。报告位于 `outputs/regional/report.html`；记录与气候数据位于 `data/`，不纳入版本跟踪。为对照仓库提供的汇总直接生成报告，可以只运行 `python -m southclimate.report`。后续年份脚本固定检验本次选出的长尾缝叶莺；若重新查询导致新一批选中其他物种，报告程序会拒绝合并不同物种的结果。GBIF 搜索数据会变化，重新查询不保证得到相同结果；输入哈希仅能核验合法保存的原始快照。

## 局限

查询截断和观测努力不均可能影响结果；所有物种均需要核查记录来源、野生状态、分类、季节与数据许可。研究区域不是物种可达区，空间块无缓冲，两个评价集来自同一数据聚合平台。随机背景无法表示真实缺失，模型输出也不能解释为出现概率。测试物种从多轮探索中选出，2025 年评价不能消除筛选偏差或证明模型优于地理距离零模型。后续研究可通过带缓冲的空间分块、物种可达区、采样努力模型、同地点系统出现—缺失调查及独立数据来源进一步检验。白鹇和广州多鸟种分布均已有研究，本研究不主张物种分布建模首创性。

## 参考文献

1. Hijmans RJ. Cross-validation of species distribution models: removing spatial sorting bias and calibration with a null model. *Ecology* (2012). [doi:10.1890/11-0826.1](https://doi.org/10.1890/11-0826.1).
2. Baker et al. Effective strategies for correcting spatial sampling bias in species distribution models without independent test data. *Diversity and Distributions* (2024). [doi:10.1111/ddi.13802](https://doi.org/10.1111/ddi.13802).
3. Jiang H et al. Evidence of niche packing among bird species from analyses of functional trait patterns along an urbanization gradient in South China. *Global Ecology and Conservation* (2025). [doi:10.1016/j.gecco.2025.e03873](https://doi.org/10.1016/j.gecco.2025.e03873).
4. Lobo JM, Jiménez-Valverde A, Real R. AUC: a misleading measure of the performance of predictive distribution models. *Global Ecology and Biogeography* (2008). [doi:10.1111/j.1466-8238.2007.00358.x](https://doi.org/10.1111/j.1466-8238.2007.00358.x).
5. Hong Kong Biodiversity Information Hub. [Birds](https://bih.gov.hk/en/hong-kong-species/birds/index.html); Avibase. [Guangzhou checklist](https://avibase.bsc-eoc.org/checklist.jsp?region=CNgdgu).
6. GBIF. [Citation guidelines](https://www.gbif.org/citation-guidelines); WorldClim. [About and terms of use](https://worldclim.org/about.html).
