# 华南鸟类分布模型空间可靠性：比较设计

## 研究问题

相同物种记录、气候变量和随机森林模型在随机划分与空间分块划分下产生的出现—背景 AUC 是否不同？空间分块得分与仅依靠到训练出现记录距离的零模型相比如何？两种划分对应不同预测任务，差异不能直接解释为随机验证的普遍高估。地理距离零模型以最近训练出现记录的球面距离为变量，检验空间排序效应，不是生境模型，也不构成完整的偏差校正（Hijmans, 2012）。Baker 等（2024）指出，内部评价不能保证采样偏差校正改善真实预测。

## 候选及数据

固定十种在广东及周边有资料记录的鸟类：*Pycnonotus aurigaster*, *Copsychus saularis*, *Orthotomus sutorius*, *Spilopelia chinensis*, *Acridotheres cristatellus*, *Prinia inornata*, *Dendrocitta formosae*, *Parus minor*, *Zosterops simplex*, *Egretta garzetta*。Guangzhou Avibase 名录和香港生物多样性资讯站提供区域背景，地区或季节的留鸟状态不自动推广至整个研究范围。GBIF Backbone Taxonomy 的分类和查询量随时间变化。

研究范围、时间、变量、背景和清洗规则与 README 相同。为减少此前按全国查询后在本地过滤产生的严重截断，本轮 API 在查询阶段即限定中国国家代码 CN、空间矩形及 1980–2024 年，按服务器默认顺序获取每种最多 5,000 条记录。国家代码 CN 不自动覆盖单独标记为 HK、MO 或 TW 的记录；矩形不是行政区或生态可达区。查询量超过 5,000 的物种仍被截断，非随机样本。返回量、总量、截断状态、查询条件及快照哈希应记录；没有正式 GBIF 下载 DOI。所有样本、不足样本及错误均纳入结果。

## 统计分析

每种以 `sha256("holdout-v1:" + block_id)` 的前 8 字节大端整数模 5 等于 0 定义同源空间保留块；其余为训练区。样本同为出现网格加最多 2,000 个随机背景网格，种子 2026。训练区分别用 5 折随机分层划分（StratifiedKFold，shuffle=True，seed=2026）和固定 2° 空间分块（GroupKFold）评估相同森林。两个平均 AUC 及差值为描述性统计，折之间不认为是独立重复试验。距离零模型以测试网格到训练出现网格的最短大圆距离的负数为预测分数，逐折计算 AUC。先前未评估的这十种统一进入分析；不根据最终保留集分数选择物种。

沿用初始探索阈值：五个空间折均有效，各折出现网格至少 5 个，森林各折 AUC ≥0.50、平均 ≥0.70。从通过者中依次按平均 AUC、训练出现网格数及学名字母顺序选一物种；若无通过者则选平均 AUC 最高者作失败分析。仅对选中物种计算一次空间保留集森林及距离零模型 AUC；保留集至少 5 个出现网格且森林 AUC ≥0.70 为附加内部指标。最终 AUC 不是独立外场指标；本分析是已有两轮筛选之后的探索性追加实验，任何选择效应应予以说明。

## 参考资料

- Hijmans RJ (2012). Cross-validation of species distribution models: removing spatial sorting bias and calibration with a null model. *Ecology*. https://doi.org/10.1890/11-0826.1
- Baker et al. (2024). Effective strategies for correcting spatial sampling bias in species distribution models without independent test data. *Diversity and Distributions*. https://doi.org/10.1111/ddi.13802
- Guangzhou avian checklist. https://avibase.bsc-eoc.org/checklist.jsp?region=CNgdgu
- Hong Kong Biodiversity Information Hub. https://bih.gov.hk/en/hong-kong-species/birds/index.html
- Jiang et al. (2025). Bird functional traits along a Guangzhou urbanization gradient. *Global Ecology and Conservation*. https://doi.org/10.1016/j.gecco.2025.e03873

## 后续年份比较

十种鸟类的训练区和选中物种的空间保留集结果揭示后，追加后续年份评价。使用已选物种 *Orthotomus sutorius*，在相同国家代码与空间范围内查询 2025 年记录，接口上限仍为 5,000。模型使用 1980–2024 年既有快照全部样本拟合，不使用 2025 年记录拟合。2025 年出现网格只纳入未出现在既有训练样本（包括其背景网格）中的有效气候网格；同时从有效气候网格中排除既有训练样本和全部 2025 年出现网格，种子 2026 随机抽取最多 2,000 个背景网格，分别计算森林和最近既有出现网格距离零模型的 AUC。若未见新出现网格或背景为空，则无法计算；少于 5 个新出现网格仅作描述。此分析以新的网格和年份为评价对象，数据发布来源仍可能重叠，同源机会性记录不等同独立样地、缺失调查或完整的生态验证。因研究对象在其他结果已知后选定，后续年份结果同样不能消除多轮物种筛选偏差。

训练区和空间保留集背景抽样是在排除全部已知出现网格后进行，后者包含保留集出现网格；因而空间保留集评价并非严格标签盲法。2025 年记录不用于形成历史训练背景，后续年份分析的背景仍不能代表真实缺失。
