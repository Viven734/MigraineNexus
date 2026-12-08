"""Prepare private reviewer packets from a frozen migraine knowledge graph or abstract corpus."""
import argparse
import csv
import hashlib
import json
import random
from collections import Counter, defaultdict
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
TYPES = ("associated_with", "causes", "induces", "inhibits", "interacts_with", "prevents", "symptom_of", "targets", "treats")
ENTITIES = ("DNA", "RNA", "cell_line", "cell_type", "disease", "drug", "gene", "herb", "species")
SYMMETRIC = {"associated_with", "interacts_with"}
SEED = 20261203


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as f:
        for block in iter(lambda: f.read(1024 * 1024), b""):
            h.update(block)
    return h.hexdigest()


def text_hash(text):
    return hashlib.sha256(text.encode("utf-8")).hexdigest()


def write_csv(path, rows, keys):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8", newline="") as f:
        writer = csv.DictWriter(f, fieldnames=keys)
        writer.writeheader()
        writer.writerows(rows)


def write_jsonl(path, rows):
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", encoding="utf-8") as f:
        for row in rows:
            f.write(json.dumps(row, ensure_ascii=False) + "\n")


def edges(args):
    # Reservoir sampling retains equal inclusion probabilities within each relation stratum.
    rng = random.Random(args.seed)
    by_type, counts = defaultdict(list), Counter()
    with args.edges.open(encoding="utf-8", newline="") as f:
        for row in csv.DictReader(f):
            kind = row["type:TYPE"]
            if kind not in TYPES or not row["context"].strip() or not row["pmid"].isdigit():
                raise ValueError("Unexpected edge type, empty evidence, or invalid PMID")
            counts[kind] += 1
            selected = by_type[kind]
            if len(selected) < args.per_type:
                selected.append(row)
            else:
                i = rng.randrange(counts[kind])
                if i < args.per_type:
                    selected[i] = row
    if any(counts[t] < args.per_type for t in TYPES):
        raise ValueError("Insufficient edges in a stratum")
    rows = [r for kind in TYPES for r in by_type[kind]]
    rng.shuffle(rows)
    wanted = {r[k] for r in rows for k in (":START_ID", ":END_ID")}
    with args.nodes.open(encoding="utf-8", newline="") as f:
        nodes = {r["node_id:ID"]: r for r in csv.DictReader(f) if r["node_id:ID"] in wanted}
    labels, key = [], []
    for i, row in enumerate(rows, 1):
        first, second = row[":START_ID"], row[":END_ID"]
        a, b = (first, second) if rng.randrange(2) else (second, first)
        kind = row["type:TYPE"]
        direction = "SYM" if kind in SYMMETRIC else "AB" if a == first else "BA"
        item = f"E{i:03d}"
        labels.append(dict(item=item, pmid=row["pmid"], entity_A=nodes[a]["name"], entity_B=nodes[b]["name"],
                           evidence=row["context"], labels="", note=""))
        key.append(dict(item=item, pmid=row["pmid"], entity_A_id=a, entity_B_id=b, relation=kind,
                        prediction=kind + ":" + direction, population=counts[kind]))
    for role in ("annotator_A", "annotator_B", "adjudicated"):
        write_csv(args.out / role / "edges.csv", labels, labels[0].keys())
    write_csv(args.out / "coordinator" / "edge_key.csv", key, key[0].keys())
    meta = dict(seed=args.seed, unit="released CSV evidence record", per_type=args.per_type,
                population=counts, pmids=len({r["pmid"] for r in rows}), python=__import__("platform").python_version(),
                nodes_sha256=digest(args.nodes), edges_sha256=digest(args.edges))
    (args.out / "coordinator" / "edge_manifest.json").write_text(json.dumps(meta, indent=2) + "\n")


def abstracts(args):
    manifest = json.loads(args.freeze.read_text(encoding="utf-8"))
    sha = digest(args.corpus)
    if sha != manifest["corpus_sha256"] or not manifest.get("snapshot_id") or not manifest.get("rights_basis", "").strip():
        raise ValueError("A matching frozen file hash, snapshot ID, and verified internal-use basis are required")
    if manifest.get("is_complete_source_frame") is not True:
        raise ValueError("Abstracts must come from the complete source frame, including PMIDs with no exported edges")
    excluded = set()
    for packet_key in (args.edge_key, args.herb_key):
        with packet_key.open(encoding="utf-8", newline="") as f:
            excluded.update(r["pmid"] for r in csv.DictReader(f))
    seed_pmids = {line.strip() for line in args.development_pmids.read_text().splitlines() if line.strip()}
    if any(not x.isdigit() for x in seed_pmids):
        raise ValueError("Development PMID file must contain one numeric PMID per line")
    # Exclude any documents used to choose rules or prototypes and all edge-audit PMIDs.
    # An empty development file requires affirmative coordinator evidence of an empty set.
    if not seed_pmids and not manifest.get("no_development_pmids_verified"):
        raise ValueError("Empty development set must be verified against the extraction pipeline")
    excluded.update(seed_pmids)
    rng = random.Random(args.seed)
    sample, seen_pmids = [], set()
    eligible = 0
    count = args.pilot + args.gold
    with args.corpus.open(encoding="utf-8") as f:
        for line in f:
            row = json.loads(line)
            pmid, abstract = str(row["pmid"]), row["text"]
            if not pmid.isdigit() or pmid in seen_pmids or not isinstance(abstract, str) or not abstract.strip():
                raise ValueError("Duplicate/invalid PMID or missing original full abstract text")
            seen_pmids.add(pmid)
            if pmid in excluded:
                continue
            eligible += 1
            if len(sample) < count:
                sample.append((pmid, abstract))
            else:
                i = rng.randrange(eligible)
                if i < count:
                    sample[i] = (pmid, abstract)
    if len(seen_pmids) != manifest["document_count"] or len(sample) != count:
        raise ValueError("Corpus count or sample size mismatch")
    rng.shuffle(sample)
    for split, selected in (("pilot", sample[:args.pilot]), ("gold", sample[args.pilot:])):
        docs = [dict(pmid=p, text=t, text_sha256=text_hash(t)) for p, t in selected]
        forms = [dict(pmid=d["pmid"], text_sha256=d["text_sha256"], complete=False,
                      entities=[], relations=[]) for d in docs]
        for role in ("annotator_A", "annotator_B", "adjudicated"):
            write_jsonl(args.out / role / (split + "_texts.jsonl"), docs)
            write_jsonl(args.out / role / (split + "_labels.jsonl"), forms)
    meta = dict(seed=args.seed, corpus_sha256=sha, snapshot_id=manifest["snapshot_id"],
                document_count=len(seen_pmids), eligible=eligible, development_file_sha256=digest(args.development_pmids),
                edge_key_sha256=digest(args.edge_key), herb_key_sha256=digest(args.herb_key), pilot=args.pilot, gold=args.gold)
    path = args.out / "coordinator" / "abstract_manifest.json"
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text(json.dumps(meta, indent=2) + "\n")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    sub = cli.add_subparsers(dest="command", required=True)
    e = sub.add_parser("edges")
    e.add_argument("--nodes", type=Path, default=ROOT / "nodes.csv")
    e.add_argument("--edges", type=Path, default=ROOT / "relationships.csv")
    e.add_argument("--per-type", type=int, default=30)
    a = sub.add_parser("abstracts")
    a.add_argument("--corpus", type=Path, required=True)
    a.add_argument("--freeze", type=Path, required=True)
    a.add_argument("--development-pmids", type=Path, required=True)
    a.add_argument("--edge-key", type=Path, required=True)
    a.add_argument("--herb-key", type=Path, required=True)
    a.add_argument("--pilot", type=int, default=20)
    a.add_argument("--gold", type=int, default=100)
    for parser in (e, a):
        parser.add_argument("--out", type=Path, required=True, help="A new output directory; existing packets are protected")
        parser.add_argument("--seed", type=int, default=SEED)
    args = cli.parse_args()
    if args.out.exists():
        cli.error("Output directory already exists. Choose a new versioned directory.")
    if min(getattr(args, k, 1) for k in ("per_type", "pilot", "gold")) < 1:
        cli.error("All sample sizes must be positive")
    (edges if args.command == "edges" else abstracts)(args)


if __name__ == "__main__":
    main()
