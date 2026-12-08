"""Audit herb-labelled endpoints in context without presuming a plant identity or use."""
import argparse
import csv
import json
import random
from collections import Counter
from pathlib import Path

from build_packets import ROOT, SEED, digest, write_csv
from score import aligned, div, read_csv, wilson

KINDS = {"plant", "fungus", "animal", "mineral", "compound_extract_product", "mixture", "generic_or_other", "unresolved"}


def build(args):
    if args.out.exists() or args.count < 1:
        raise ValueError("Choose a new directory and positive sample count")
    rng = random.Random(args.seed)
    excluded = {r["pmid"] for r in read_csv(args.edge_key, "item").values()}
    with args.nodes.open(encoding="utf-8", newline="") as f:
        herbs = {r["node_id:ID"]:r for r in csv.DictReader(f) if r["type"] == "herb"}
    n = 0
    sample = []
    with args.edges.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            if row["pmid"] in excluded:
                continue
            # One unit per distinct herb-labelled endpoint per edge record, even for a self-loop.
            for identifier in dict.fromkeys((row[":START_ID"],row[":END_ID"])):
                if identifier not in herbs:
                    continue
                n += 1
                pair = (identifier,row["pmid"],row["context"])
                if len(sample) < args.count:
                    sample.append(pair)
                else:
                    i = rng.randrange(n)
                    if i < args.count:
                        sample[i] = pair
    if len(sample) != args.count:
        raise ValueError("Insufficient herb endpoints")
    rng.shuffle(sample)
    forms, key = [], []
    for i,(identifier,pmid,evidence) in enumerate(sample,1):
        item = f"H{i:03d}"
        forms.append(dict(item=item, pmid=pmid, proposed_name=herbs[identifier]["name"], evidence=evidence, quote="",
                          grounded="", kind="", name_supported="", medicinal_context="", note=""))
        key.append(dict(item=item,pmid=pmid,node_id=identifier,population=n))
    for role in ("annotator_A","annotator_B","adjudicated"):
        write_csv(args.out/role/"herbs.csv",forms,forms[0].keys())
    write_csv(args.out/"coordinator"/"herb_key.csv",key,key[0].keys())
    meta = dict(seed=args.seed, sample=len(sample), eligible_endpoint_records=n, pmids=len({p for _,p,_ in sample}),
                unit="herb-labelled endpoint in released evidence record", nodes_sha256=digest(args.nodes),
                edges_sha256=digest(args.edges), primary_edge_key_sha256=digest(args.edge_key))
    (args.out/"coordinator"/"herb_manifest.json").write_text(json.dumps(meta,indent=2)+"\n")


def check(row):
    if row["grounded"] not in {"0","1"} or row["kind"] not in KINDS or row["medicinal_context"] not in {"0","1"}:
        raise ValueError("Unfinished herb record " + row["item"])
    if row["grounded"] == "1":
        if not row["quote"].strip() or row["quote"] not in row["evidence"] or row["name_supported"] not in {"0","1"}:
            raise ValueError("A grounded concept needs a literal quote and a name decision")
    elif row["name_supported"] != "" or row["medicinal_context"] != "0":
        raise ValueError("An ungrounded concept must have empty name_supported and no medicinal context")


def score(args):
    key = read_csv(args.key,"item")
    a,b,g = (read_csv(p,"item") for p in (args.a,args.b,args.gold))
    aligned(key,A=a,B=b,gold=g)
    kinds = Counter()
    agreement = grounded = named = medicinal = 0
    for i in key:
        for table in (a,b,g):
            r = table[i]
            check(r)
            if r["pmid"] != key[i]["pmid"] or any(r[k] != g[i][k] for k in ("proposed_name","evidence")):
                raise ValueError("Changed herb task text or PMID")
        r = g[i]
        agree = a[i]["grounded"] == b[i]["grounded"]
        agreement += agree
        grounded += r["grounded"] == "1"
        named += r["name_supported"] == "1"
        medicinal += r["medicinal_context"] == "1"
        kinds[r["kind"]] += 1
    n = len(key)
    return dict(sampled_endpoints=n,pmids=len({x["pmid"] for x in key.values()}),grounded=grounded,
                grounded_fraction=div(grounded,n),grounded_fraction_wilson_95=wilson(grounded,n),
                name_supported_given_grounded=div(named,grounded),named_supported=named,explicit_medicinal_context=medicinal,
                grounded_A_B_agreement=agreement/n,referent_kinds=dict(kinds))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest="action",required=True)
    p = sub.add_parser("build")
    p.add_argument("--nodes",type=Path,default=ROOT/"nodes.csv")
    p.add_argument("--edges",type=Path,default=ROOT/"relationships.csv")
    p.add_argument("--edge-key",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    p.add_argument("--count",type=int,default=60)
    p.add_argument("--seed",type=int,default=SEED)
    s = sub.add_parser("score")
    for k in ("a","b","gold","key"):
        s.add_argument("--"+k,type=Path,required=True)
    args = parser.parse_args()
    if args.action == "build":
        build(args)
    else:
        print(json.dumps(score(args),indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
