# 新检索窗口的独立评价

本次检索使用投稿稿件的主题词、英文及期刊文章限制，按 PubMed 建库日期 CRDT 冻结 2026 年 9 月 1 日至 10 月 31 日的记录。该窗口晚于旧修改说明。检索命中清单、每批 EFETCH 响应的 SHA-256、抽样种子、排除理由及分组保存在 prospective_metadata。完整题录、摘要、标注工作簿和未解盲预测保存在仅供团队内部使用的 prospective_2026Q4_private 中。公开包只收录无原文的元数据和代码。机构团队可通过 PubMed 文献标识符按来源供应方条款访问材料；出版商对第三方文本的权利仍适用。[PubMed 内容说明](https://pubmed.ncbi.nlm.nih.gov/disclaimer/)

本次已回读 1,112 条题录。7 条为书籍记录，28 条期刊题录没有主摘要，合格 1,077 篇。检索结果与旧图的 64,865 个唯一 PMID 有 4 个重叠，均属已排除的书籍记录。正式和试标均与旧图可见 PMID 零重叠。固定基线在 20 篇试标输出 787 个实体提及、10 条关系候选；100 篇正式集输出 3,183 个实体提及、38 条关系候选，68 篇没有关系预测。正式集中仅一个被预测为 herb 的提及。各类型分布见发布清单，人工评价完成后才能报告准确率等质量指标。

## 标注

每位评员仅领取 prospective_2026Q4_private/packets/annotator_A 或 annotator_B 内的相应文件。先只开放 pilot.xlsx，完成 20 篇试标并锁定定义，再开放 gold.xlsx 的 100 篇。协调员在两位独立评员提交完毕前单独保管 coordinator、adjudicated 及 predictions。每个 Excel 文件有三张表。

- documents 列出 PMID 和完整英文摘要。标完该文全部实体和同句关系后将 complete 从 0 改为 1；一篇确无目标也需标 1。
- entities 每个提及单占一行，填写 PMID、文章内唯一的 entity_id（例如 E1）、从摘要逐字复制的 exact_mention、该字符串自摘要开头第几次出现（从 1 起算）、实体类型和可查证的 normalized_id。拿不准的归一化 ID 留空。用 occurrence_1based 区分同一名称的不同出现位置。
- relations 每个有证据的关系单占一行，填 PMID、已登记的 source_entity_id、target_entity_id 及关系类型。草药审查、方向、否定、推测与低信息共现的约定见本目录 README.md。不要改变表头、已有摘要或 PMID，不要填写公式。
- 维持两位评员原稿，裁决人另存独立工作簿。在干净的输出路径执行转换。转换器在保存前检查覆盖全集、未标完成、匹配不到的原文、重复提及及失配的关系端点。导入错误要修订工作簿。

```bash
cd revision/evaluation
private=prospective_2026Q4_private
python3 -B annotation_workbook.py import --texts "$private/packets/annotator_A/gold_texts.jsonl" \
  --workbook REVIEWER_A_COMPLETED.xlsx --out reviewer_A_done.jsonl
# B 及裁决表按同样方式转换为 reviewer_B_done.jsonl 和 adjudicated_done.jsonl。
python3 -B score.py abstracts --texts "$private/packets/annotator_A/gold_texts.jsonl" \
  --a reviewer_A_done.jsonl --b reviewer_B_done.jsonl --gold adjudicated_done.jsonl \
  --predictions "$private/predictions/gold_predictions.jsonl" > new_baseline_scores.json
```

## 重建

从原始冻结 XML 重建可得到相同文档与预测。向 PubMed 重新发送相同检索式时文献或摘要可能因后续索引、更正而更新，请对照检索清单和各批哈希。源数据保留主英文摘要的段落内容，去除首尾空白并用换行连接，保留正文次序；不拼入标题、版权声明、翻译或段落标签。回读题录类型为书籍章节、期刊记录没有可用主摘要、与旧图任一已发布边 PMID 重合的记录，均在抽样前剔除。此举可检验已发布边的可见重叠，旧管线输入的完整清单仍待恢复。

```bash
cd revision/evaluation
newdir=prospective_rebuild_private
mkdir -p "$newdir"
python3 -B prospective_corpus.py fetch --source "$newdir/source"
python3 -B prospective_corpus.py assemble --source "$newdir/source" --out "$newdir/frozen"
python3 -B build_packets.py abstracts --corpus "$newdir/frozen/corpus.jsonl" \
  --freeze "$newdir/frozen/freeze.json" --development-pmids "$newdir/frozen/development_pmids.txt" \
  --edge-key edge_packet/coordinator/edge_key.csv --herb-key herb_packet/coordinator/herb_key.csv --out "$newdir/packets"
python3 -B prospective_baseline.py --packets "$newdir/packets" --out "$newdir/predictions"
for role in annotator_A annotator_B adjudicated; do
  for split in pilot gold; do
    python3 -B annotation_workbook.py build --texts "$newdir/packets/$role/${split}_texts.jsonl" \
      --out "$newdir/packets/$role/${split}.xlsx"
  done
done
python3 -B prospective_metadata.py --frame "$newdir/frozen" --packets "$newdir/packets" \
  --predictions "$newdir/predictions" --out "$newdir/public_metadata"
python3 -B test_prospective.py
```

确定性基线 prospective-exact-names-triggers-v1 使用旧节点表中 9 类的规范显示名。扫描最长的不歧义名称，按短缩写大小写规则匹配。通过同句相邻候选之间的显式触发词识别关系，处理部分被动态、否定及推测，一对候选最多保留一个关系。规则及词典哈希一并冻结。它没有训练集，未使用新评价文献调参，不含 BERN2、BioBERT 原型或旧管线的消歧逻辑。计数只描述新基线的输出。旧管线若能恢复，需在锁定文本上独立导出并评分；新基线的分数不能作为旧版知识图谱的准确率。

Prospective gold 是正式集的分组名。空白工作表仍待人工标注和裁决。
