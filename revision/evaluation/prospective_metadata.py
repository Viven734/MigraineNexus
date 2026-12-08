"""Export a text-free release manifest and PMID list for the distinct prospective evaluation."""
import argparse
import csv
import json
from pathlib import Path
from build_packets import digest, write_csv

def export(frame, packets, predictions, out):
    if out.exists():
        raise ValueError("Use a fresh public metadata directory")
    freeze=json.loads((frame/"freeze.json").read_text())
    splits={}
    for split in ("pilot","gold"):
        for line in (packets/"annotator_A"/(split+"_texts.jsonl")).read_text().splitlines():
            row=json.loads(line)
            if row["pmid"] in splits:
                raise ValueError("Overlapping pilot and test items")
            splits[row["pmid"]]=split
    rows=[]
    with (frame/"frame.csv").open(newline="") as inp:
        for row in csv.DictReader(inp):
            rows.append(dict(pmid=row["pmid"],frame_status=row["status"],in_historical_graph=row["historical_graph"],
                             split=splits.get(row["pmid"],"")))
    write_csv(out/"pmid_frame.csv", rows, ("pmid","frame_status","in_historical_graph","split"))
    sample=json.loads((packets/"coordinator"/"abstract_manifest.json").read_text())
    model=json.loads((predictions/"baseline_manifest.json").read_text())
    allowed=("snapshot_id","query","pubmed_query_translation","date_window","assembled_utc","unique_search_pmids",
             "fetched_citations","non_journal_records","missing_abstract","historic_unique_pmids","overlapping_historic_graph","overlapping_with_abstract",
             "document_count","search_sha256","historic_graph_sha256","corpus_sha256","xml_sha256","text_content","rights_notice")
    manifest={k:freeze[k] for k in allowed}
    manifest.update(assignment_file_sha256=digest(out/"pmid_frame.csv"),
                    random_seed=sample["seed"],pilot=sample["pilot"],gold=sample["gold"],eligible_for_sampling=sample["eligible"],
                    baseline=model,status="Human annotation and scoring pending. Predictions belong to the new reference baseline only.")
    (out/"release_manifest.json").write_text(json.dumps(manifest,indent=2,ensure_ascii=False)+"\n")
    return manifest


if __name__=="__main__":
    arg=argparse.ArgumentParser(description=__doc__)
    for field in ("frame","packets","predictions","out"):
        arg.add_argument("--"+field,type=Path,required=True)
    export(**vars(arg.parse_args()))
