"""A frozen exact-name and lexical-trigger reference baseline for the new PubMed frame."""
import argparse
import csv
import json
import re
from collections import Counter
from pathlib import Path

from build_packets import ENTITIES, ROOT, SYMMETRIC, digest, text_hash, write_jsonl

VERSION = "prospective-exact-names-triggers-v1"
TOKEN = re.compile(r"[^\W_]+|[^\s\w]|_", re.UNICODE)
SENTENCE_BREAK = re.compile(r"[.!?](?:\s|$)|\n")
NEGATED = re.compile(r"\b(?:not|no|never|without|may|might|could|unclear|unknown|hypothes\w*)\b",re.I)
STOP = {"the","and","for","this","that","were","are","who","one","two","all","can","may","with",
        "case","study","group","test","type","data","use","age","was","has","had","but","from",
        "other","also","normal","control","controls","patient","patients"}
# Only unambiguous dictionary spans with a unique class can be labelled. Longest overlap wins.
# Short capitalized abbreviations require case match to the source, avoiding ordinary lowercase words.
REVERSE_RULES = (
    ("treats",r"\b(?:treated|relieved|alleviated) (?:by|with)\b"),
    ("prevents",r"\bprevented by\b"), ("inhibits",r"\b(?:inhibited|suppressed|blocked) by\b"),
    ("induces",r"\b(?:induced|elicited) by\b"), ("causes",r"\bcaused by\b"),
    ("targets",r"\btargeted by\b"),
)
FORWARD_RULES = (
    ("symptom_of",r"\b(?:a |the )?(?:symptom|manifestation) of\b"),
    ("treats",r"\b(?:treats?|treated|alleviates?|relieves?)\b"),
    ("prevents",r"\b(?:prevents?|prevented)\b"), ("inhibits",r"\b(?:inhibit(?:s|ed)?|suppress(?:es|ed)?|blocks?)\b"),
    ("induces",r"\b(?:induce(?:s|d)?|elicits?|elicited)\b"),
    ("causes",r"\b(?:causes?|caused|leads? to)\b"), ("targets",r"\b(?:targets?|targeted)\b"),
    ("interacts_with",r"\b(?:interacts? with|interaction with|binds? to)\b"),
    ("associated_with",r"\b(?:associated with|correlated with|linked to)\b"),
)
PATTERNS=tuple((k,re.compile(rx,re.I),reverse) for reverse,rules in ((True,REVERSE_RULES),(False,FORWARD_RULES)) for k,rx in rules)


def lexicon(path):
    trie={}
    with path.open(encoding="utf-8",newline="") as f:
        for row in csv.DictReader(f):
            name=row["name"].strip()
            if (row["type"] not in ENTITIES or name.casefold() in STOP or sum(ch.isalpha() for ch in name)<3 or
                    len(name)>150 or not name[:1].isalnum() or not name[-1:].isalnum()):
                continue
            forms=tuple(t.group().casefold() for t in TOKEN.finditer(name))
            if not forms or len(forms)>16:
                continue
            node=trie
            for tok in forms:
                node=node.setdefault(tok,{})
            required_case=(name if len(forms)==1 and len(name)<=5 and any(ch.isupper() for ch in name) else "")
            val=(row["type"],row["normalized_id"].strip(),required_case)
            node.setdefault(None,set()).add(val)
    return trie


def mentions(text,trie):
    toks=list(TOKEN.finditer(text))
    out=[]
    i=0
    while i<len(toks):
        node=trie
        best=None
        j=i
        while j<len(toks) and toks[j].group().casefold() in node:
            if j>i and "\n" in text[toks[j-1].end():toks[j].start()]:
                break
            node=node[toks[j].group().casefold()]
            j+=1
            if None not in node:
                continue
            start,end=toks[i].start(),toks[j-1].end()
            original=text[start:end]
            allowed=[(t,code) for t,code,case in node[None] if not case or case==original]
            classes={t for t,_ in allowed}
            if len(classes)==1:
                codes={code for _,code in allowed if code}
                best=(j,dict(start=start,end=end,type=next(iter(classes)),
                             normalized_id=next(iter(codes)) if len(codes)==1 else ""))
        if best:
            i,entity=best;out.append(entity)
        else:
            i+=1
    return out


def relations(text,entities):
    out=[]
    for left,right in zip(entities,entities[1:]):
        gap=text[left["end"]:right["start"]]
        if len(gap)>140 or SENTENCE_BREAK.search(gap):
            continue
        prefix=re.split(SENTENCE_BREAK,text[max(0,left["start"]-40):left["start"]])[-1]
        if NEGATED.search(prefix+" "+gap):
            continue
        for label,rx,reverse in PATTERNS:
            if not rx.search(gap):
                continue
            a,b=(right,left) if reverse else (left,right)
            if label in {"treats","prevents"} and not (a["type"] in {"herb","drug"} and b["type"]=="disease"):
                continue
            if label in SYMMETRIC:
                a,b=left,right
            out.append(dict(source=[a["start"],a["end"]],target=[b["start"],b["end"]],type=label))
            break
    return out


def predict(nodes,packets,output):
    if output.exists():
        raise ValueError("Predictions directory already exists")
    trie=lexicon(nodes)
    runs={}
    calculated={}
    for split in ("pilot","gold"):
        path=packets/"annotator_A"/(split+"_texts.jsonl")
        preds=[];ec=Counter();rc=Counter()
        for line in path.read_text().splitlines():
            doc=json.loads(line);body=doc["text"]
            if text_hash(body)!=doc["text_sha256"]:
                raise ValueError("Changed packet text")
            ents=mentions(body,trie);rels=relations(body,ents)
            preds.append(dict(pmid=doc["pmid"],text_sha256=doc["text_sha256"],complete=True,entities=ents,relations=rels))
            ec.update(x["type"] for x in ents);rc.update(x["type"] for x in rels)
        calculated[split]=preds
        runs[split]=dict(documents=len(preds),entities=dict(sorted(ec.items())),relations=dict(sorted(rc.items())),
                         empty_entity_documents=sum(not p["entities"] for p in preds),
                         empty_relation_documents=sum(not p["relations"] for p in preds),texts_sha256=digest(path))
    for split,preds in calculated.items():
        out=output/(split+"_predictions.jsonl")
        write_jsonl(out,preds)
        runs[split]["predictions_sha256"]=digest(out)
    manifest=dict(version=VERSION,script_sha256=digest(Path(__file__)),node_dictionary_sha256=digest(nodes),splits=runs,
                  status="Prediction counts only. No adjudicated biological performance metrics.")
    (output/"baseline_manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    return manifest


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument("--nodes",type=Path,default=ROOT/"nodes.csv")
    p.add_argument("--packets",type=Path,required=True)
    p.add_argument("--out",type=Path,required=True)
    a=p.parse_args()
    print(json.dumps(predict(a.nodes,a.packets,a.out),indent=2))


if __name__=="__main__":
    main()
