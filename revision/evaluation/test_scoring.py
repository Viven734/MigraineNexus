"""Synthetic tests of arithmetic and split integrity; these are not biological validation."""
import csv
import json
import random
import tempfile
import unittest
from pathlib import Path
from types import SimpleNamespace as NS

from build_packets import abstracts, digest, text_hash, write_csv, write_jsonl
from score import doc_counts, edge_labels, parse_record, score_abstracts, score_edges, score_herb_candidates
from herb_audit import check


class ScoringTest(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.base = Path(self.temp.name)

    def csv(self, name, rows):
        p = self.base/name
        write_csv(p, rows, rows[0].keys())
        return p

    def test_edge_weighting_agreement_missing_and_direction(self):
        key = self.csv("k.csv", [
            dict(item="E1",pmid="1",relation="treats",prediction="treats:BA",population=80),
            dict(item="E2",pmid="2",relation="interacts_with",prediction="interacts_with:SYM",population=20)])
        def form(name, labels):
            return self.csv(name,[dict(item=f"E{i}",pmid=str(i),entity_A="A",entity_B="B",evidence="A ... B",labels=l)
                                  for i,l in enumerate(labels,1)])
        a = form("a.csv",["treats:AB","none"])
        g = form("g.csv",["treats:AB","interacts_with:SYM"])
        report = score_edges(NS(key=key,a=a,b=g,gold=g))
        self.assertEqual(report["record_weighted_precision"],.2)
        self.assertEqual(report["agreement_exact"],.5)
        self.assertEqual(report["macro_precision"],.5)
        with self.assertRaises(ValueError):
            score_edges(NS(key=key,a=a,b=g,gold=form("missing.csv",["","none"])))
        with self.assertRaises(ValueError):
            edge_labels("interacts_with:BA")

    def test_abstract_spans_empty_and_direction(self):
        text = "Drug G Gene."
        doc = dict(pmid="41",text=text,text_sha256=text_hash(text))
        key = dict(pmid="41",text_sha256=doc["text_sha256"],complete=True)
        ents = [dict(start=0,end=4,type="drug"),dict(start=7,end=11,type="gene")]
        gold = dict(**key,entities=ents,relations=[dict(source=[0,4],target=[7,11],type="targets")])
        rev = dict(**key,entities=ents,relations=[dict(source=[7,11],target=[0,4],type="targets")])
        d = doc_counts(parse_record(gold,doc),parse_record(rev,doc))
        self.assertEqual(d["relation/targets"],(0,1,1))
        self.assertEqual(d["entity"],(2,0,0))
        self.assertEqual(d["acc_relation_labels_direction_given_exact_pair"],(0,1))
        with self.assertRaises(ValueError):
            parse_record(dict(gold,complete=False),doc)
        with self.assertRaises(ValueError):
            parse_record(dict(gold,entities=[dict(start=0,end=90,type="drug")]),doc)
        g = self.base/"gold.jsonl"
        t = self.base/"text.jsonl"
        p = self.base/"pred.jsonl"
        write_jsonl(g,[gold]); write_jsonl(t,[doc]); write_jsonl(p,[rev])
        r = score_abstracts(NS(texts=t,a=g,b=g,gold=g,predictions=p,bootstrap=5,seed=1))
        self.assertEqual(r["model_vs_gold"]["relation"]["f1"],0)
        self.assertEqual(r["B_vs_A_before_adjudication"]["relation"]["f1"],1)
        self.assertEqual(r["model_vs_gold"]["entity_macro"]["gold_supported_types"], ["drug","gene"])
        badtype=dict(gold, entities=[dict(start=0,end=4,type="species"),ents[1]])
        self.assertEqual(doc_counts(parse_record(gold,doc),parse_record(badtype,doc))["relation"],(0,1,1))
        self.assertIsNone(r["model_vs_gold"]["entity/herb"]["precision"])
        self.assertEqual(r["model_vs_gold"]["entity"]["pmid_bootstrap_95"]["f1"]["interval"],[1.,1.])
        for row in (gold,rev):
            row["relations"][0]["type"]="interacts_with"
        self.assertEqual(doc_counts(parse_record(gold,doc),parse_record(rev,doc))["relation"],(1,0,0))

    def test_herb_fpr_has_distinct_denominator(self):
        arr=[dict(candidate_id=str(i),pmid="1",start=str(i),end=str(i+1),gold_herb=g,predicted_herb=p)
             for i,(g,p) in enumerate([("1","1"),("0","1"),("0","0"),("0","0")])]
        r=score_herb_candidates(NS(input=self.csv("herb.csv",arr)))
        self.assertEqual(r["candidate_fpr"],1/3)
        self.assertEqual(r["false_discovery_fraction"],.5)
        with self.assertRaises(ValueError):
            check(dict(item="X",grounded="1",kind="plant",medicinal_context="0",
                       evidence="one",quote="two",name_supported="1"))

    def test_abstract_split_excludes_all_exposed_pmids_and_requires_source(self):
        source=self.base/"source.jsonl"
        rng=random.Random(7)
        order=list(range(10));rng.shuffle(order)
        write_jsonl(source,[dict(pmid=str(i),text="abstract "+str(i)) for i in order])
        freeze=self.base/"freeze.json"
        manifest=dict(corpus_sha256=digest(source),snapshot_id="test",rights_basis="synthetic test",
                      is_complete_source_frame=True,document_count=len(order))
        freeze.write_text(json.dumps(manifest))
        dev=self.base/"dev.txt"; dev.write_text("3\n")
        args=NS(seed=1,corpus=source,freeze=freeze,development_pmids=dev,
                edge_key=self.csv("edge.csv",[dict(pmid="1")]),herb_key=self.csv("special.csv",[dict(pmid="2")]),
                pilot=2,gold=3,out=self.base/"split")
        abstracts(args)
        def pmids(split):
            return {json.loads(line)["pmid"] for line in (args.out/"annotator_A"/(split+"_texts.jsonl")).read_text().splitlines()}
        a,b=pmids("pilot"),pmids("gold")
        self.assertEqual((len(a),len(b)),(2,3))
        self.assertFalse(a & b or ((a|b)&{"1","2","3"}))
        manifest["corpus_sha256"]="mismatch"; freeze.write_text(json.dumps(manifest))
        with self.assertRaises(ValueError):
            abstracts(args)


if __name__ == "__main__":
    unittest.main()
