# 图谱与中药识别评价工作包

本目录内的真实抽样已完成。标注表均为空白，待两名具备生物医学背景的标注人独立完成，再由第三人裁决。评分代码的单元测试仅验证算术和数据流。每人仅领取自己的目录；协调员保管 coordinator、另一位标注人的文件及预测。含证据句、摘要或草药词典的文件仅在有相应权利的团队内部流转。

## 1　270 条关系证据

edge_packet 的 annotator_A、annotator_B 各有一份 edges.csv，含同一组 270 条真实记录，九种释放关系各抽 30 条，共 259 个不同 PMID。基本单位是导出文件的一条含证据句的有向记录。相同 PMID 可有多条记录。每个关系层独立按原始行无放回等概率抽样，然后打乱行次和 A/B 展示顺序。两类对称关系忽略端点顺序。样本中有 6 条涉及 herb 标签。

请保留原始 item、PMID、实体名和上下文，按 UTF-8 CSV 保存。先判断两个名字或可靠同义词是否都能在句中落实，再填写 labels 与 note。可用冻结的同义词表辨别缩写；判断证据以给出的句子为准。若只能借助外部知识推断关系、句中否定关系、句中只有疑问/假设、出现共同枚举而没有可解释的关系，填 none，并在 note 分别记 negation、speculation、co-list 或 entity_missing。有关联证据但实体的来源/对象相反时，按句子的实际方向填。只用文本支持的最具体关系；仅有明确无方向统计/语义关联时用 associated_with。必要时在 note 留下多义、否定或上下文不全等说明供裁决。不能判断时独立记录争议，交裁决人结合约定的操作规则给出最终分类。

| 标签 | 需要看到的句内证据 |
| --- | --- |
| treats | A 对已经存在的 B 进行治疗或缓解 |
| prevents | A 预防 B 的发生或复发 |
| causes | A 是 B 的明示病因或直接致因 |
| induces | A 在实验、暴露或干预中诱发 B；相同事实只取更具体的标签 |
| inhibits | A 抑制 B 的活性、表达或过程 |
| targets | A 明确以 B 为靶点，记录句中证据 |
| symptom_of | A 是 B 的症状或临床表现 |
| interacts_with | A 与 B 有明确相互作用 |
| associated_with | A 与 B 有明确关联且句中只支持一般联系 |

方向标签如 treats:AB 表示 A 治疗 B；treats:BA 表示 B 治疗 A。interacts_with:SYM、associated_with:SYM 用于对称关系。可并列不同事实，用竖线连接。明确无符合条件的关系填 none。不要把系统输出作为人工答案。以上为本次严格人工评估规则，作者须在正式标注前与实际本体约定核对并锁定版本。独立标注截止后保存 A、B 原稿，再由裁决人用同一格式填 adjudicated/edges.csv 并在 note 说明分歧。

```bash
cd revision/evaluation
python3 -B score.py edges --key edge_packet/coordinator/edge_key.csv \
  --a edge_packet/annotator_A/edges.csv --b edge_packet/annotator_B/edges.csv \
  --gold edge_packet/adjudicated/edges.csv > edge_scores.json
```

输出含每类的分子、分母、精确率及 Wilson 区间；总体按原图各类型记录占比加权。同时报告宏平均、双评员多标签集合完全一致率及 Cohen κ。加权上下界使用各层经 Bonferroni 调整的 Wilson 区间组合，属近似保守区间。此设计估计已发布关系的正确比例；同一句中的漏提关系与未命中摘要不在此抽样框，因而召回率须另测。置信区间针对固定版本记录，跨 PMID 或时段的外推另当别论。

## 2　60 条草药端点专项盲核

herb_packet 的两份 herbs.csv，各含 60 个已标为 herb 的端点出现记录，来自 48 个 PMID。先排除主包 259 个 PMID，然后从剩余 2,040 个合资格端点记录无放回抽样。一个名称或 PMID 可以入样多次。表中会展示待核名称，但双方看不到对方答案。单元是文献证据中的名称与端点，不代表不同植物的数量。

- grounded 填 1 或 0。若证据确实提及待核实体或可靠同义词，quote 逐字抄录其原文；仅上位词、不同植物、普通词歧义、化合物与来源植物混淆均记明。
- kind 可填 plant、fungus、animal、mineral、compound_extract_product、mixture、generic_or_other、unresolved。先如实标物种/材料类型。单凭被系统标记为 herb 不能断定为中国药用植物；植物名称也不自动证明偏头痛适应证。
- name_supported 表示出现的材料能否支持显示的规范名称和命名粒度，已落实实体时填 1 或 0；grounded=0 时留空。medicinal_context 仅当句中明确有该对象的药用语境时填 1，其余填 0。该字段不代表药效或治疗推荐。若涉及学名、药材名、萃取物或复方混用，在 note 中标识。
- 裁决后以证据记录为分母报告 grounded_fraction；另报已落实实体中的命名正确率、材料种类、具有药用语境的计数及标注一致性。该部分的阳性样本不能估计一般语料中的识别召回率或真阴性分母。

```bash
python3 -B herb_audit.py score --key herb_packet/coordinator/herb_key.csv \
  --a herb_packet/annotator_A/herbs.csv --b herb_packet/annotator_B/herbs.csv \
  --gold herb_packet/adjudicated/herbs.csv > herb_endpoint_scores.json
```

## 3　独立完整摘要的金标准与指标

新检索已经完成。参见 [prospective 评价说明](PROSPECTIVE.md)，内部盲标表在 prospective_2026Q4_private/packets。PubMed 原查到 1,112 条、回读全部后得到 1,077 篇符合条件的摘要。新检索与可见旧图 PMID 交集四条，均为已排除的书籍记录。试标 20 篇、正式评价 100 篇均已冻结；100 篇上新规则基线产生 3,183 个实体候选和 38 条关系候选。尚待人工评估。下段说明旧版原始管线及新数据集都能复用的评分流程。

取回抽取时使用的、可供团队合法评估的完整语料，以及用于规则、词典例外、模板及分类原型调优的 PMID 清单，包含无输出摘要。语料按行提供 JSON，每行包含字符串 pmid 和完整未经改写的 text。文本应与冻结管线预测所用内容完全相同；若含标题，记录连接规则。冻结清单采用 JSON，含 snapshot_id、corpus_sha256、document_count、rights_basis 与 is_complete_source_frame=true；空开发 PMID 清单只有在确已核实开发集为空时才允许，并须写入 no_development_pmids_verified=true。各项由协调员在核对来源、权限、顺序、条数与哈希后填写。现有网站只提供边级上下文和无字符坐标的全局节点，无法据此复原逐摘要的全套抽取预测。按原规则与原模型在冻结文本上重新导出逐提及预测及其字符位置，记录管线版本和参数。

```bash
python3 -B build_packets.py abstracts --corpus FROZEN_CORPUS.jsonl --freeze FREEZE.json \
  --development-pmids DEVELOPMENT_PMIDS.txt --edge-key edge_packet/coordinator/edge_key.csv \
  --herb-key herb_packet/coordinator/herb_key.csv --out abstract_packet_v1
```

程序排除 259 个主包 PMID、48 个专项包 PMID 及开发 PMID。然后从完整 PMID 框无放回简单随机抽取试标 20 篇、正式集 100 篇，二者互斥。试标完成后统一规范、锁定管线和预测快照，再打开正式表；可用试标迭代说明，但不得用正式集选择阈值。保留抽中而没有阳性的文献。两位标注人都需在看见系统预测前穷尽标注九类实体与同句明确表达的九类关系，包括系统漏掉的项。裁决不覆盖独立原稿。抽中的文献、小类支持数和金标准处理时长按真实值报告。低频类的证据太少时报告分母和不确定性。

程序生成每人一套 texts.jsonl 和 labels.jsonl。后者每行一个 PMID，有 text_sha256、complete、entities 和 relations。实体使用 Unicode 字符的零基、左闭右开区间，保留原文空格标点。允许不同边界的嵌套实体。同一位置的重叠类型按试标锁定的本体优先级选一项。标记具体完整提及，缩写及全称出现于不同位置时分别标。类型见 build_packets.py 的 ENTITIES，特别区分 DNA、RNA、gene、cell_line 与 cell_type。herb 记录经锁定词典证实的药材、药用植物或制剂类别，并在统一规则中注明是否包含真菌及矿物。可核实时填写 normalized_id 并固定其命名空间，不能核实留空。关系 endpoints 引用同一文档标注的准确字符区间，方向按上表。predictions 使用完全相同格式；真空集合也需人工或管线确认 complete=true。

示例仅演示格式：文本 “A treats B.” 中实体 A 的区间为 [0,1]，B 的区间为 [9,10]；对应关系为 {"source":[0,1],"target":[9,10],"type":"treats"}。

```bash
python3 -B score.py abstracts --texts abstract_packet_v1/annotator_A/gold_texts.jsonl \
  --a abstract_packet_v1/annotator_A/gold_labels.jsonl --b abstract_packet_v1/annotator_B/gold_labels.jsonl \
  --gold abstract_packet_v1/adjudicated/gold_labels.jsonl --predictions FROZEN_PREDICTIONS.jsonl > gold_scores.json
```

主结果按实体精确边界及类别、关系两端的位置与实体类型、关系标签及方向分别算微平均、宏平均和逐类 P/R/F1。宏平均仅含正式金标准有支持的类别，对没有预测的此类其宏平均精确率贡献记零，并列出纳入的类。列出 TP、FP、FN，按 PMID 重采样 1,000 次给 95% 百分位区间；若有定义的重采样不足 80%，留空区间并输出有效次数。额外报告已匹配边界上的实体类别准确率、已匹配端点对上的关系类别及方向集合准确率，以及草药规范化的金标准可判定数。未匹配的项体现在 P/R/F1。双评员用同样的精确匹配 F1 衡量跨度和关系一致性；报告 A/B 原表的数值。仅系统预测阳性样本得不到总体识别准确率。

若要报告草药 FPR，须先锁定具体备选词表、匹配规则及硬阴性范围，在冻结摘要中先于看预测，机械枚举并固定全部候选位置。两位评员对每个位置判定是否确为目标，裁决后与独立预测匹配。CSV 逐行需有 candidate_id、pmid、start、end、gold_herb、predicted_herb（二元标签 0/1）。运行 `python3 -B score.py herb-candidates --input CANDIDATES.csv`。报告候选框定义、TP、FP、TN、FN 和 FPR=FP/(FP+TN)。同时可报告假发现比例 FP/(TP+FP)，例如阳性专项审查中的错误比例。两个分母不可混用；有意识选取的困难反例只能说明此挑战集，不能推广到任意词。候选记录层 Wilson 区间为描述性区间，同 PMID 多个位置可能相关。

## 4　重现与校验

```bash
python3 -B build_packets.py edges --out edge_packet_rebuilt
python3 -B herb_audit.py build --edge-key edge_packet_rebuilt/coordinator/edge_key.csv --out herb_packet_rebuilt
python3 -B test_scoring.py
```

默认种子 20261203，生成环境 Python 3.10，文件 SHA-256 与分层总体在各 coordinator/ 下。程序拒绝在现有生成目录上写入，并校验缺行、非法标签、字符边界、改动的文本哈希和未完成标注。标签文件是人工工作底稿，应先复制到权限合适的工作区并保留版本；发表前另核定证据文本和数据库衍生内容的分发许可。
