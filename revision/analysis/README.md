# MigraineNexus 返修分析

本次本地核查及公有库检索日期为 2026-12-03。结果位于 `../results/analysis/`。HTML 教程或回信引用的数字应对应冻结数据版本。图表有两张独立 PDF，标题、颜色和坐标均可直接从脚本重建。

## 重跑

从项目根目录运行。Python 3.10.14、pandas 2.2.3、NumPy 2.1.3、SciPy 1.15.2、Matplotlib 3.10.8。外部单细胞部分另需 h5py。核心分析使用本目录内冻结的公共数据，读取原项目的节点、边、下载包、表达表，以及 SQL 中的两个来源映射表。

```bash
OPENBLAS_NUM_THREADS=1 python revision/analysis/analyze.py
OPENBLAS_NUM_THREADS=1 python revision/analysis/extra_checks.py
```

需要核对上游输入时，可运行下面两条命令。第二条会重建本目录的小型冻结文件，应在复核副本中运行。上游 URL 指向滚动数据的项目可能返回更新结果。Open Targets 检查版本 26.09、查询返回总数与唯一基因数，任一不同会要求另开版本。批次分页会在同分项中重复/漏取，采用单响应并交叉核对总数。原始输入文件的 SHA-256 在 `public_input_hashes.json`。

```bash
python revision/analysis/fetch_public_inputs.py /tmp/migraine-public
python revision/analysis/freeze_public_inputs.py /tmp/migraine-public
```

## 来源和完整性

| 数据来源 | 冻结单位 | 可验证的贡献 |
| --- | --- | --- |
| ENA 原研究 | 项目、run、样本记录 | 公共研究产生的样本；本地保存和统一查询其处理后表达及差异结果 |
| PubMed | 输入摘要；导出中至少有一条边的 PMID | 文献由原研究提供，三元组是本平台抽取结果。去重归一后不能用实体条数代替提及次数，也无法从保留的边复算全部支持文献 |
| BATMAN-TCM | 草药行、基因行、PubChem CID | 来源映射表为外部数据；按相同 CID 连接草药和基因是数据库整合步骤。映射无已知/预测标签或证据分数 |
| 其他三个平台 | 疾病直接邻居/注释 | 以外部对照进入本次评估；没有发现从三者直接导入原项目的记录。导入历史仍需作者和历史流程确认 |

`inventory.tsv` 逐个解压四个原分发 ZIP，校验成员与对应本地文件的 SHA-256。26 个表达文件共 244 个样本列。初稿“299”需从论文样本、原研究入组、下载样本和实际处理清单追溯解释。文件名中的“PBMC”不能覆盖经原研究核对的标本类型。96,115 个输入摘要来自项目修改说明，64,865 个 PMID 可直接从边表得到；本地 438,205 行的三元组完全唯一，每个三元组只保留一条 PMID。

- PRJEB40032 原研究为 PBMC，含发作期与间歇期。12 个对照列和 30 个病例列完全匹配公共 run 表样本别名。招募数、样本列、重复访问要分开。 [ENA/NCBI 项目](https://www.ncbi.nlm.nih.gov/bioproject/PRJEB40032) · [原研究](https://pubmed.ncbi.nlm.nih.gov/34615455/)
- PRJEB67312 原研究采集全血，同一组 30 名对照与 22 名间歇期偏头痛患者各两次采样。网站压缩包 60/44 列，归档有 104 个 run。简化列名与归档别名不直接相同，无法从名称独立证明逐样本身份与模型是否处理重复测量。 [原研究](https://link.springer.com/article/10.1186/s10194-025-02033-z) · [BioProject](https://www.ncbi.nlm.nih.gov/bioproject/1160560)
- PRJNA1163973 源实验名称为 WBC，归档 23 个 run。网站纳入 6 个 HC、6 个 MOV、6 个 VM 样本，18 个别名完全匹配；其余 5 个 MD 未纳入此对比。MOV1 的 BioSample 明示无眩晕症状偏头痛和白细胞标本。 [MOV1 元数据](https://www.ebi.ac.uk/ena/browser/view/SAMN43881300) · [ENA 项目](https://www.ebi.ac.uk/ena/browser/view/PRJNA1163973)

## 数据库对照与来源版本

`resource_overlap.tsv` 比较的是稳定 ID 命中覆盖；各来源的证据设计和发表时间不同，该表不能估计预测准确率或生物学新发现。图谱仅取 MeSH D008881 与 NCBIGene 直接相连的任意关系、任意方向；不并入子型或泛化头痛。874 个端点中，836 个能一对一映射人类 HGNC Entrez/Ensembl ID。三方疾病 ID 以 MedGen 和 Disease Ontology 对照。 [MedGen](https://www.ncbi.nlm.nih.gov/medgen/57451) · [Disease Ontology](https://www.informatics.jax.org/disease/DOID%3A6364)

| 平台 | 实际取数与比较口径 |
| --- | --- |
| Hetionet | 构建 v1.0 的 DaG 表，以 DOID:6364 过滤，46 个基因。冻结摘录保留原来源与逐行许可字段；原表未指定的行标成 unspecified。[固定提交原表](https://raw.githubusercontent.com/dhimmel/integrate/e6347ad91f58c841232759e2274dceaff7a9cb03/compile/DaG-association.tsv) |
| DisGeNET | 当前官方 GDA 对 C0149931 请求返回 HTTP 401；没有当前全库计数。可复核的替代是 Hetionet 上游表中打 DisGeNET 标签的 17 个历史基因，与 Hetionet 存在来源依赖。[当前官方资源](https://disgenet.com/) |
| Open Targets | 官方 GraphQL 26.09，MONDO_0005277，enableIndirect=false，2,272 个唯一 Ensembl ID，2,261 个映射入一对一 HGNC 表。不经页面排名截断。[官方接口文档](https://platform-docs.opentargets.org/data-access/graphql-api) |
| BATMAN-TCM | 本地 gene_cid/herb_cid 来源摘录，回答“可追溯到成分/草药”而非疾病基因关联。当前官方页面及 API 文档可访问；按文档对 OLR1 和 S100B 分别请求 queryTcm、score=20 时返回 HTTP 500。当前服务的命中、来源分型和性能仍待核查。原研究说明其区分已知与预测相互作用。[界面与接口文档](http://bionet.ncpsb.org.cn/batman-tcm/#/Api) · [原始研究](https://doi.org/10.1093/nar/gkad926) |

映射仅保留 HGNC Approved，排除重复 Ensembl 或 Entrez 键，保存字段为 ID 与标准符号。 [HGNC 原始表](https://storage.googleapis.com/public-download-files/hgnc/tsv/tsv/hgnc_complete_set.txt)

## 秩稳定性与案例

`gene_rank_sensitivity.tsv.gz` 在 16,154 个共同 Ensembl 稳定 ID 上比较三组既有 log2FC。每队列给 log2FC 排名（并列取平均），线性缩放至 [-1,1]，再等权平均。按平均值绝对值排序，并列时按稳定 ID 排序。每次删去一个队列后，在同一基因全集重新计算。按前 39 和 100 个报告交集、Jaccard、完整与部分排名相关，以及真正留出队列与其余两队列排名相关。该描述性重排独立于稿件原39基因筛选。原版39名单、筛选程序、设计矩阵与标准误未在原有文件中找到，因此不报告原版精确重现结果、逆方差汇总或 I²。

`integrated_candidates.tsv` 保留具有可映射 HGNC ID、三队列同向、根病种直接图边和可联 CID 的全部 51 个候选。先按表达排序，再按原始证据句从首位开始核对，直到出现第一个有支持的候选。被排除者及判断见 `case_source_checks.tsv`。这是作者复查用的案例审阅，不能代替盲法金标准。表中另列独立的图谱热度秩（874 个根邻居，按所有 incident edges 中保留 PMID 的不同数目）、Open Targets 直接分数秩（2,272 个基因）；两种秩并列取最小值。首位 OLR1 的证据实际上是氧化 LDL 和 PON1；第二位 S100B 的两个 PMID 中，一条确指 S100β，另一条 S100 是药物试验臂简称。S100B 血清蛋白、人体队列表达和药材成分映射分别展示。可检验的问题是个体血液表达与急性期血清 S100β 是否一致，需设计匹配的采样、组织和时间。 [OLR1 错配原研究](https://pubmed.ncbi.nlm.nih.gov/21755523/) · [S100B 儿科研究](https://pubmed.ncbi.nlm.nih.gov/16324163/) · [药物试验](https://pubmed.ncbi.nlm.nih.gov/14748774/)

`herb_ingredient_examples.tsv` 给出天麻素、阿魏酸、隐丹参酮各自的植物、CID 和来源行。偏头痛模型大鼠的天舒制剂药代研究测了前两种成分，不据此得出人体临床疗效。S100B 与丹参的推断经本地源表通过隐丹参酮 CID 160254 连接，两条来源映射不提供实验靶点验证。 [模型研究](https://pubmed.ncbi.nlm.nih.gov/28841268/) · [PubChem](https://pubchem.ncbi.nlm.nih.gov/compound/160254)

## 文献数量偏倚

全图 5,997 个有 PMID 的规范 Entrez 基因端点中，3,005 个仅关联一篇。独立的比较口径固定为 Hetionet 46 个疾病基因；以 NCBI Gene 链接到 PubMed 的**全疾病**文献数为热度指标，以本地每个基因的 incident edges 为图谱覆盖度。相关不解释为因果，NCBI 收录本身也有偏倚。95% 区间以基因为单位、有放回重采样 2,000 次，种子固定。原 96,115 个摘要的完整抽取前清单未提供，无法重建以该特定语料全量提及为分母的热度。 [NCBI ELink](https://www.ncbi.nlm.nih.gov/books/NBK25499/#chapter4.ELink)

## 图表替代文本

- `source_counts.pdf` 左图按不同单位列出研究项目、差异对比、外部映射行和成分 ID。右图列出抽取得到的节点、三元组、保留 PMID、草药节点和边；计数用对数横轴，不同单位不宜相加为原创占比。
- `cohort_robustness.pdf` 左图显示三对 log2FC 秩相关接近零。右图显示按新的绝对秩分数选择 39 个基因，每次忽略一个队列可保留 9 至 12 个。

公开发布时请逐项核对原始许可与稿件版本。Hetionet 来源表和 BATMAN-TCM 映射包含外部来源信息。本分析不将医院 SQL、全文摘要或患者信息发送到外部服务。

## 旧显著性标签审计

`legacy_significance_audit.tsv` 遍历 15 个差异表的 365,547 行。旧列的 7,002 个 Yes 全部对应正向效应。以调整 P < 0.05 且 |log2FC| ≥ 1 重新判定，有 4,965 行满足，包括 2,434 行此前标 No 的负向变化；另有 4,471 行原 Yes 未达到该规则。必须把匹配行的基因、原始 log2FC、P 和调整 P 保留给读者。三队列的 9 条案例数值保存在 `case_cohort_statistics.tsv`。S100B 的三组调整 P 分别为 0.7481、0.1261、0.06817，同向性结果仅支持外部复核。这次审计没有推断旧公式，以免将不完整历史当成作者真实方法。

## 独立队列

GSE269117 为西班牙研究，比对对象是 5 位 MI 患者和 6 位 HC 对照。原研究另有 VM 和 MD，这两个组不进入比较。GEO 的研究编号、地点、研究者及技术与所分析的三组 bulk 数据不同。公开去标识信息无法跨队列核实个体身份。用源作者提交的 11 个 Cell Ranger 过滤矩阵，逐个排除 ATAC peaks，仅处理 Gene Expression 特征。每细胞至少检测 200 基因、线粒体占比 ≤20%；每位供者至少保留 50 个细胞。HC20 无细胞通过，最终 5 例对 5 例。以供者为单位汇总每基因 UMI；在至少 5 名供者 CPM ≥1 的基因上，计算病例组与对照组平均 log2(CPM+1) 的差。每个人等权；差值和发现集 log2FC 估计方式不同，只比较方向与排序。没有单独处理细胞组成或协变量，小样本结果应作探索性解释。 [NCBI 项目](https://www.ncbi.nlm.nih.gov/bioproject/1120340) · [GEO 样本与矩阵](https://www.ncbi.nlm.nih.gov/geo/query/acc.cgi?acc=GSE269117)

下面第一条命令可直接从本次保存的供者聚合计数和 QC 表重算，后两条是从公开原始矩阵重建的替代路径。下载原件写入指定临时目录，完整 H5 不储存在本项目。各样本原始 URL、SHA-256、细胞数和排除原因在 `external_donor_qc.tsv`。GEO 原始 family SOFT 压缩文件 SHA-256 为 `8aea0c360ca8d3984b1f2bfd3183309f66b5d0cb3f7c14dd5060f635c89536f3`。

```bash
OPENBLAS_NUM_THREADS=1 python revision/analysis/external_cohort.py
python revision/analysis/fetch_public_inputs.py /tmp/migraine-public --external
OPENBLAS_NUM_THREADS=1 python revision/analysis/external_cohort.py --matrix-dir /tmp/migraine-public
```

结果表 `external_summary.tsv`、`external_anchor_genes.tsv` 区分参考集匹配和表达过滤通过。候选的 P 值通过 10 个供者 252 种组标签分配的双侧精确置换获得。候选表同时报告在可测的展示基因组内 BH 校正的 q 值。39 指本分析重新排序绝对值前 39 的集合，待追回作者实际投稿版清单后再对原版运行对应分析。

## 仅用公开发布包重跑血液队列分析

将 source ZIP 解压、安装上述 Python 依赖，data ZIP 保持原样。运行下面的命令。若程序与数据包不在同目录，将路径换成对应位置。入口仅解压三个人血对比和六个表达文件以核对样本列，使用随源码分发的 ENA 元数据，不需要 SQL、PMID 证据句或原始服务器。

```bash
python revision/analysis/public_cohort.py --data MigraineNexus-2026.12-rc1-data.zip --out public-cohort-results
```

实测结果为 16,154 个共同基因、4,365 个三队列同向基因，依次忽略 PRJEB40032、PRJEB67312、PRJNA1163973 时，新的前39保留12、11、9个。输出的压缩逐基因秩表与私有工作目录全流程输出逐字节相同。

## 公开 SQL 的独立还原检查

`verify_public_sql.py` 对照私有快照中的科学表逐条检查公开包，只接受预期 DDL、15 个对比表的原始插入语句和三种物种符号插入。实际检查在临时目录运行 MariaDB 10.3.39 的 `--bootstrap --skip-networking`，还原完整数据，并回查 20 张表的行数及 3 个物种精确符号。Docker 编排的整套启动属于另外一项检查。表格 `public_sql_restore.tsv` 提供 DDL 一致性、逐表语句计数和经规范化行尾的 INSERT SHA-256，以及实际还原结果。

```bash
python revision/analysis/verify_public_sql.py --data MigraineNexus-2026.12-rc1-data.zip --mysqld /path/to/mysqld --lc-messages-dir /path/to/share/mysql
```

去掉 `--mysqld` 和 `--lc-messages-dir` 可只做静态检查；不使用已有数据库或连接配置。
