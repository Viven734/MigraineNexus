"""Freeze a distinct PubMed frame, preserving its citation list and private input texts."""
import argparse
import csv
import datetime
import json
import subprocess
import time
from pathlib import Path
from urllib.parse import urlencode
from xml.etree import ElementTree as ET

from build_packets import ROOT, digest, write_csv, write_jsonl

QUERY = ('(("migraine"[Title/Abstract] OR "migraine disorders"[MeSH Terms] OR "headache"[Title/Abstract] '
         'OR "cephalalgia"[Title/Abstract] OR "migraine headache"[Title/Abstract] OR "migraines"[Title/Abstract]) '
         'AND "Journal Article"[ptyp] AND "English"[lang]) AND ("2026/09/01"[CRDT] : "2026/10/31"[CRDT])')
IDENTIFIER = "prospective-pubmed-crdt-20260901-20261031-v1"
EUTILS = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils/"
BATCH = 100


def download(endpoint, query, target):
    url = EUTILS + endpoint + "?" + urlencode(query)
    subprocess.run(["curl","-L","--fail","--silent","--show-error","--retry","3",
                    "--max-time","60",url,"-o",str(target)],check=True)
    time.sleep(.4)


def ids_from(search):
    result=json.loads(search.read_text())["esearchresult"]
    ids=result["idlist"]
    if len(ids) != int(result["count"]) or not ids or len(set(ids)) != len(ids) or any(not p.isdigit() for p in ids):
        raise ValueError("Incomplete or nonunique PubMed source frame")
    return ids,result["querytranslation"]


def fetch(directory):
    directory.mkdir(parents=True,exist_ok=False)
    q=dict(db="pubmed",retmode="json",retmax=9999,term=QUERY)
    download("esearch.fcgi",q,directory/"esearch.json")
    ids,_=ids_from(directory/"esearch.json")
    fetch_citations(directory,ids)


def fetch_citations(directory,ids):
    for start in range(0,len(ids),BATCH):
        q=dict(db="pubmed",retmode="xml",tool="MigraineNexusRevision",id=",".join(ids[start:start+BATCH]))
        download("efetch.fcgi",q,directory/f"batch_{start//BATCH:02d}.xml")


def assemble(directory,out,edges):
    if out.exists():
        raise ValueError("Use a fresh output directory")
    ids,translation=ids_from(directory/"esearch.json")
    with edges.open(encoding="utf-8",newline="") as inp:
        historic={r["pmid"] for r in csv.DictReader(inp)}
    records,xml_hashes={},{}
    books=set()
    for path in sorted(directory.glob("batch_*.xml")):
        xml_hashes[path.name]=digest(path)
        root=ET.parse(path).getroot()
        if root.tag != "PubmedArticleSet" or root.find("ERROR") is not None:
            raise ValueError(path.name+": unexpected EFetch XML")
        for book in root.findall("PubmedBookArticle"):
            pmid=book.findtext("BookDocument/PMID")
            if not pmid or pmid in records:
                raise ValueError("Duplicate or missing PMID in book record")
            books.add(pmid)
            records[pmid]=""
        for article in root.findall("PubmedArticle"):
            pmid=article.findtext("MedlineCitation/PMID")
            if pmid in records:
                raise ValueError("Duplicate EFetch PMID "+str(pmid))
            # Preserve the publisher-supplied abstract paragraphs in their original sequence.
            # Exclude titles, section-label attributes, translations, and copyright notices.
            sections=article.findall("MedlineCitation/Article/Abstract/AbstractText")
            body="\n".join("".join(section.itertext()).strip() for section in sections).strip()
            records[pmid]=body
    if set(records) != set(ids):
        raise ValueError(f"EFetch/Search mismatch, missing={len(set(ids)-set(records))} extra={len(set(records)-set(ids))}")
    notes=[]
    eligible=[]
    for pmid in sorted(ids,key=int):
        body=records[pmid]
        state="non_journal_record" if pmid in books else "missing_abstract" if not body else "historic_graph_pmid" if pmid in historic else "eligible"
        notes.append(dict(pmid=pmid,status=state,historical_graph=int(pmid in historic)))
        if state=="eligible":
            eligible.append(dict(pmid=pmid,text=body))
    if len(eligible) < 120:
        raise ValueError("Insufficient eligible articles")
    write_jsonl(out/"corpus.jsonl",eligible)
    write_csv(out/"frame.csv",notes,("pmid","status","historical_graph"))
    freeze=dict(snapshot_id=IDENTIFIER, query=QUERY, pubmed_query_translation=translation,
                search_sha256=digest(directory/"esearch.json"), xml_sha256=xml_hashes,
                assembled_utc=datetime.datetime.now(datetime.timezone.utc).isoformat(),
                date_window="PubMed record creation (CRDT), 2026-09-01 through 2026-10-31 inclusive",
                historic_graph_sha256=digest(edges),unique_search_pmids=len(ids),fetched_citations=len(records),
                non_journal_records=len(books),missing_abstract=sum(r["status"]=="missing_abstract" for r in notes),
                historic_unique_pmids=len(historic), overlapping_historic_graph=sum(r["historical_graph"] for r in notes),
                overlapping_with_abstract=sum(r["status"]=="historic_graph_pmid" for r in notes),
                document_count=len(eligible),corpus_sha256=digest(out/"corpus.jsonl"),frame_sha256=digest(out/"frame.csv"),
                is_complete_source_frame=True, text_content="Original primary abstract paragraphs in order, stripped at edges and joined by a newline. No titles.",
                rights_basis="Locally retained NLM E-utilities records for internal scholarly annotation; no redistribution of publisher abstracts or text-bearing packets. For public outputs use PMIDs, algorithms and counts; any third-party right requires separate review.",
                rights_notice="https://pubmed.ncbi.nlm.nih.gov/disclaimer/",
                no_development_pmids_verified=True,development_note="New deterministic baseline defined without development documents, corpus example mining or model fitting. Legacy graph supplies the names. All historical edge PMIDs excluded before sampling.")
    (out/"freeze.json").write_text(json.dumps(freeze,ensure_ascii=False,indent=2)+"\n")
    (out/"development_pmids.txt").write_text("")
    return freeze


def main():
    cli=argparse.ArgumentParser(description=__doc__)
    sub=cli.add_subparsers(dest="action",required=True)
    f=sub.add_parser("fetch");f.add_argument("--source",type=Path,required=True)
    a=sub.add_parser("assemble");a.add_argument("--source",type=Path,required=True)
    a.add_argument("--edges",type=Path,default=ROOT/"relationships.csv")
    a.add_argument("--out",type=Path,required=True)
    args=cli.parse_args()
    if args.action=="fetch":
        fetch(args.source)
    else:
        result=assemble(args.source,args.out,args.edges)
        print(json.dumps({k:result[k] for k in ("snapshot_id","unique_search_pmids","fetched_citations","non_journal_records","missing_abstract","overlapping_historic_graph","document_count","corpus_sha256")},indent=2))


if __name__ == "__main__":
    main()
