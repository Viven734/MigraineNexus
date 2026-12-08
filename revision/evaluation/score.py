"""Score completed gold evaluations. Emit JSON to stdout. Templates are always rejected."""
import argparse
import csv
import json
import math
import random
from collections import Counter
from pathlib import Path
from statistics import NormalDist

from build_packets import ENTITIES, SEED, SYMMETRIC, TYPES, text_hash


def div(x, y):
    return x / y if y else None


def wilson(yes, n, level=0.95):
    if not n:
        return [None, None]
    z = NormalDist().inv_cdf((1 + level) / 2)
    p, d = yes / n, 1 + z*z/n
    centre = (p + z*z/(2*n)) / d
    half = z * math.sqrt(p * (1-p)/n + z*z/(4*n*n)) / d
    return [max(0.0, centre-half), min(1.0, centre+half)]


def aligned(base, **inputs):
    for name, rows in inputs.items():
        if rows.keys() != base.keys():
            raise ValueError(f"{name}: missing/unexpected evaluation IDs")


def indexed(rows, key):
    out = {}
    for row in rows:
        val = row[key]
        if not val or val in out:
            raise ValueError("Blank or duplicate key " + str(val))
        out[val] = row
    if not out:
        raise ValueError("No evaluation items")
    return out


def read_csv(path, key):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return indexed(csv.DictReader(f), key)


def read_jsonl(path):
    with path.open(encoding="utf-8") as f:
        return indexed((json.loads(line) for line in f), "pmid")


def edge_labels(value):
    parts = [s.strip() for s in value.split("|")]
    if parts == ["none"]:
        return frozenset()
    valid = {k + ":" + d for k in TYPES for d in (("SYM",) if k in SYMMETRIC else ("AB", "BA"))}
    if not all(s in valid for s in parts) or len(set(parts)) != len(parts):
        raise ValueError("Incomplete or invalid edge label " + repr(value))
    return frozenset(parts)


def score_edges(args):
    keys = read_csv(args.key, "item")
    a, b, g = (read_csv(p, "item") for p in (args.a, args.b, args.gold))
    aligned(keys, A=a, B=b, gold=g)
    left, right, correct, n = Counter(), Counter(), Counter(), Counter()
    agree = 0
    population = {}
    for i, key in keys.items():
        if any(r[i]["pmid"] != key["pmid"] for r in (a, b, g)):
            raise ValueError("PMID mismatch for " + i)
        if any(tuple(r[i][k] for k in ("entity_A", "entity_B", "evidence")) !=
               tuple(g[i][k] for k in ("entity_A", "entity_B", "evidence")) for r in (a, b)):
            raise ValueError("Modified edge packet text for " + i)
        x, y, adjud = (edge_labels(r[i]["labels"]) for r in (a, b, g))
        left[x] += 1
        right[y] += 1
        agree += (x == y)
        t = key["relation"]
        pred = edge_labels(key["prediction"])
        if len(pred) != 1 or not next(iter(pred)).startswith(t + ":"):
            raise ValueError("Invalid coordinator prediction")
        correct[t] += pred.issubset(adjud)
        n[t] += 1
        pop = int(key["population"])
        if t in population and pop != population[t]:
            raise ValueError("Inconsistent stratum size")
        population[t] = pop
    if any(population[t] < n[t] for t in n):
        raise ValueError("Stratum cannot be smaller than its sample")
    total = sum(n.values())
    po = agree / total
    pe = sum(v*right[k] for k, v in left.items()) / (total*total)
    strata = {t: dict(correct=correct[t], sampled=n[t], records=population[t],
                      precision=correct[t]/n[t], ci95=wilson(correct[t], n[t])) for t in sorted(n)}
    den = sum(population.values())
    weighted = sum(v["records"]*v["precision"] for v in strata.values()) / den
    intervals = {t: wilson(correct[t], n[t], 1-0.05/len(n)) for t in n}
    ci = [sum(population[t]*intervals[t][i] for t in n)/den for i in (0, 1)]
    return dict(strata=strata, record_weighted_precision=weighted, weighted_simultaneous_wilson_bounds=ci,
                macro_precision=sum(v["precision"] for v in strata.values())/len(n),
                agreement_exact=po, agreement_items=total, agreement_cohens_kappa=div(po-pe, 1-pe))


def span(value, text):
    if not isinstance(value, (list, tuple)) or len(value) != 2:
        raise ValueError("Expected a [start,end] span")
    start, end = value
    if not all(type(n) is int for n in (start, end)) or not 0 <= start < end <= len(text):
        raise ValueError("Invalid Unicode span")
    return start, end


def parse_record(row, doc):
    text = doc["text"]
    if row["complete"] is not True or row["text_sha256"] != text_hash(text) or doc["text_sha256"] != row["text_sha256"]:
        raise ValueError("Unfinished annotation or changed source text for PMID " + doc["pmid"])
    entities, relations = {}, set()
    for ent in row["entities"]:
        s = span((ent["start"], ent["end"]), text)
        if ent["type"] not in ENTITIES or s in entities:
            raise ValueError("Invalid entity class or repeated span")
        norm = ent.get("normalized_id", "")
        if not isinstance(norm, str):
            raise ValueError("Normalized ID must be a string")
        entities[s] = (ent["type"], norm.strip())
    for rel in row["relations"]:
        u, v, t = span(rel["source"], text), span(rel["target"], text), rel["type"]
        if u not in entities or v not in entities or u == v or t not in TYPES:
            raise ValueError("Invalid relation endpoint/type")
        if t in SYMMETRIC:
            u, v = sorted((u, v))
        triple = (u, v, t)
        if triple in relations:
            raise ValueError("Duplicate relation")
        relations.add(triple)
    return entities, relations


def counts(gold, pred):
    return len(gold & pred), len(pred-gold), len(gold-pred)


def prf(tp, fp, fn):
    return dict(tp=tp, fp=fp, fn=fn, precision=div(tp,tp+fp), recall=div(tp,tp+fn),
                f1=div(2*tp,2*tp+fp+fn))


def relation_groups(relations):
    groups = {}
    for u, v, t in relations:
        pair = tuple(sorted((u, v)))
        groups.setdefault(pair, set()).add((u, v, t))
    return groups


def doc_counts(g, p):
    ge, gr = g
    pe, pr = p
    gs, ps = ({(s, v[0]) for s,v in ent.items()} for ent in (ge, pe))
    # End-to-end relation matching includes the assigned classes of both entity mentions.
    typed_gold = {(u, ge[u][0], v, ge[v][0], t) for u,v,t in gr}
    typed_pred = {(u, pe[u][0], v, pe[v][0], t) for u,v,t in pr}
    result = {}
    for label, kinds, gold, pred in (("entity", ENTITIES, gs, ps), ("relation", TYPES, typed_gold, typed_pred)):
        result[label] = counts(gold, pred)
        for kind in kinds:
            result[label + "/" + kind] = counts({x for x in gold if x[-1] == kind}, {x for x in pred if x[-1] == kind})
    shared = set(ge) & set(pe)
    result["acc_entity_type_given_exact_span"] = (sum(ge[s][0] == pe[s][0] for s in shared), len(shared))
    gpair, ppair = relation_groups(gr), relation_groups(pr)
    matched = gpair.keys() & ppair.keys()
    result["acc_relation_labels_direction_given_exact_pair"] = (sum(gpair[s] == ppair[s] for s in matched), len(matched))
    herbs = [s for s,e in ge.items() if e[0] == "herb" and e[1]]
    result["acc_herb_normalization_given_gold_id"] = (sum(ge[s] == pe.get(s) for s in herbs), len(herbs))
    return result


def percentile(data, fraction):
    index = (len(data)-1)*fraction
    low = math.floor(index)
    return data[low] + (data[math.ceil(index)] - data[low])*(index-low)


def summarize(docs, iterations, seed):
    # Same resampled documents for every measure. Multiplicity tracks within-PMID dependence.
    ids = list(docs)
    boot = [Counter(random.Random(seed+i).choices(ids, k=len(ids))) for i in range(iterations)]
    out = {}
    for key, example in docs[ids[0]].items():
        values = {i: docs[i][key] for i in ids}
        base = tuple(map(sum, zip(*values.values())))
        def measure(total):
            if len(example) == 2:
                return dict(accuracy=div(*total))
            return {k:v for k,v in prf(*total).items() if k not in {"tp","fp","fn"}}
        result = measure(base)
        metric_names = tuple(result)
        if len(base) == 2:
            result.update(correct=base[0], denominator=base[1])
        else:
            result.update(tp=base[0], fp=base[1], fn=base[2])
        draws = {name: [] for name in metric_names}
        for sample in boot:
            total = [sum(values[i][j]*multiplicity for i,multiplicity in sample.items()) for j in range(len(base))]
            for k,v in measure(total).items():
                if v is not None:
                    draws[k].append(v)
        result["pmid_bootstrap_95"] = {k: {"interval": [percentile(sorted(v),q) for q in (.025,.975)] if len(v)>=iterations*.8 else None,
                                           "defined": len(v), "draws": iterations} for k,v in draws.items()}
        out[key] = result
    # Frozen gold-supported classes define each macro denominator throughout the bootstrap.
    # For such classes with no predictions, precision is explicitly scored as zero here.
    for family, kinds in (("entity", ENTITIES), ("relation", TYPES)):
        active = [k for k in kinds if out[family+"/"+k]["tp"] + out[family+"/"+k]["fn"]]
        def macro(totals):
            if not totals or any(tp+fn == 0 for tp, fp, fn in totals):
                return dict(precision=None, recall=None, f1=None)
            scores = [prf(*x) for x in totals]
            return {k:sum((s[k] or 0) for s in scores)/len(scores) for k in ("precision","recall","f1")}
        full = [(out[family+"/"+k]["tp"], out[family+"/"+k]["fp"], out[family+"/"+k]["fn"]) for k in active]
        report = macro(full)
        draws = {k:[] for k in report}
        for sample in boot:
            totals = []
            for k in active:
                vectors = [(docs[i][family+"/"+k],multiplicity) for i,multiplicity in sample.items()]
                totals.append(tuple(sum(v[j]*n for v,n in vectors) for j in range(3)))
            for name,value in macro(totals).items():
                if value is not None:
                    draws[name].append(value)
        report["gold_supported_types"] = active
        report["pmid_bootstrap_95"] = {k:{"interval":[percentile(sorted(v),q) for q in (.025,.975)] if len(v)>=iterations*.8 else None,
                                         "defined":len(v),"draws":iterations} for k,v in draws.items()}
        out[family+"_macro"] = report
    return out


def score_abstracts(args):
    docs = read_jsonl(args.texts)
    files = {k:read_jsonl(getattr(args,k)) for k in ("a", "b", "gold", "predictions")}
    aligned(docs, **files)
    model_counts, agreement_counts = {}, {}
    for pmid, doc in docs.items():
        a,b,g,p = (parse_record(rows[pmid],doc) for rows in files.values())
        model_counts[pmid] = doc_counts(g,p)
        agreement_counts[pmid] = doc_counts(a,b)
    return dict(documents=len(docs), model_vs_gold=summarize(model_counts,args.bootstrap,args.seed),
                B_vs_A_before_adjudication=summarize(agreement_counts,args.bootstrap,args.seed))


def score_herb_candidates(args):
    # Only a predefined finite set of candidate spans gives a meaningful TN denominator.
    data = read_csv(args.input, "candidate_id")
    tp = fp = tn = fn = 0
    spans = set()
    for row in data.values():
        truth, pred = row["gold_herb"], row["predicted_herb"]
        unit = (row["pmid"], int(row["start"]), int(row["end"]))
        if (not unit[0].isdigit() or not 0 <= unit[1] < unit[2] or unit in spans or
                truth not in {"0","1"} or pred not in {"0","1"}):
            raise ValueError("Invalid, duplicate, or unfinished herb candidate")
        spans.add(unit)
        tp += truth == pred == "1"
        tn += truth == pred == "0"
        fp += truth == "0" and pred == "1"
        fn += truth == "1" and pred == "0"
    return dict(tp=tp,fp=fp,tn=tn,fn=fn,units=len(data),candidate_fpr=div(fp,fp+tn),
                candidate_fpr_wilson_95=wilson(fp,fp+tn),false_discovery_fraction=div(fp,fp+tp))


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    e = sub.add_parser("edges")
    e.add_argument("--key", type=Path, required=True)
    a = sub.add_parser("abstracts")
    a.add_argument("--texts",type=Path,required=True)
    a.add_argument("--predictions",type=Path,required=True)
    a.add_argument("--bootstrap",type=int,default=1000)
    a.add_argument("--seed",type=int,default=SEED)
    for parser in (e, a):
        for name in ("a","b","gold"):
            parser.add_argument("--"+name, type=Path, required=True)
    c = sub.add_parser("herb-candidates")
    c.add_argument("--input",type=Path,required=True)
    args = cli.parse_args()
    if getattr(args, "bootstrap", 1) < 1:
        cli.error("Bootstrap iterations must be positive")
    funcs = {"edges":score_edges,"abstracts":score_abstracts,"herb-candidates":score_herb_candidates}
    print(json.dumps(funcs[args.command](args),ensure_ascii=False,indent=2,allow_nan=False))


if __name__ == "__main__":
    main()
