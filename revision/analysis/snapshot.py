"""Summarize a local MigraineNexus snapshot without importing its SQL database."""
import csv
import hashlib
import re
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

import numpy as np
import pandas as pd

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
OUT = ROOT / 'revision/results/analysis'
CORE_DISEASE = 'mesh:D008881'


def write(name, records):
    frame = records if isinstance(records, pd.DataFrame) else pd.DataFrame(records)
    frame.to_csv(OUT/name, index=False, sep='\t', float_format='%.7g', na_rep='NA',
                 compression={'method':'gzip','mtime':0} if name.endswith('.gz') else None)


def digest(stream):
    h = hashlib.sha256()
    for buf in iter(lambda:stream.read(1024 * 1024), b''):
        h.update(buf)
    return h.hexdigest()


def graph():
    with (ROOT/'nodes.csv').open(newline='') as f:
        rows = csv.DictReader(f)
        nodes, classes = {}, Counter()
        for r in rows:
            i = r['node_id:ID']
            if i in nodes:
                raise ValueError('Duplicate node id ' + i)
            nodes[i] = r['type']
            classes[r['type']] += 1
    herbs = {i for i,t in nodes.items() if t == 'herb'}
    rels, pmids, gene_degree = Counter(), set(), Counter()
    supports, direct = defaultdict(set), defaultdict(list)
    connected_herbs, triples = set(), set()
    missing_endpoint = missing_pmid = missing_context = herb_edges = 0
    with (ROOT/'relationships.csv').open(newline='') as f:
        for r in csv.DictReader(f):
            a,b,t,p,context = (r[k] for k in (':START_ID', ':END_ID', 'type:TYPE', 'pmid', 'context'))
            rels[t] += 1
            triples.add((a,b,t))
            if p:
                pmids.add(p)
            else:
                missing_pmid += 1
            missing_endpoint += (a not in nodes or b not in nodes)
            missing_context += not context.strip()
            if a in herbs or b in herbs:
                herb_edges += 1
                connected_herbs.update(i for i in (a,b) if i in herbs)
            for i in {a,b}:
                if nodes.get(i) == 'gene' and i.startswith('NCBIGene:'):
                    gene = i.partition(':')[2]
                    gene_degree[gene] += 1
                    if p:
                        supports[gene].add(p)
                    if CORE_DISEASE in (a,b):
                        direct[gene].append((p,t,a,b))
    summary = dict(nodes=len(nodes), edges=sum(rels.values()), unique_directed_typed_triples=len(triples),
                   unique_edge_pmids=len(pmids), edges_with_missing_endpoints=missing_endpoint,
                   edges_without_pmid=missing_pmid, edges_without_context=missing_context,
                   herbs_with_edges=len(connected_herbs), herb_edges=herb_edges,
                   entrez_gene_endpoints=len(supports), root_migraine_gene_neighbors=len(direct))
    write('graph_types.tsv', [{'unit':unit,'type':k,'count':v} for unit,c in [('node',classes),('edge',rels)] for k,v in c.most_common()])
    write('graph_integrity.tsv', [{'metric':k,'value':v} for k,v in summary.items()])
    stats = [{'entrez_id':i,'incident_edges':gene_degree[i], 'distinct_retained_pmids':len(supports[i]),
              'root_migraine_edge':i in direct} for i in sorted(supports,key=int)]
    write('gene_publication_support.tsv.gz', stats)
    return direct, supports, classes, rels, summary


SQL_TOKEN = re.compile(r"'(?:\\.|''|[^'\\])*'|NULL|\d+")


def strip_token(token):
    return '' if token == 'NULL' else token.strip("'").replace("\\'", "'").replace("''", "'")


def tcm():
    genes = {}
    herbs = defaultdict(list)
    herb_count = no_cids = malformed = 0
    joined_rows = set()
    with (ROOT/'migraine.sql').open() as f:
        for line in f:
            gene_row = line.startswith('INSERT INTO `gene_cid` VALUES (')
            herb_row = line.startswith('INSERT INTO `herb_cid` VALUES (')
            if not gene_row and not herb_row:
                continue
            payload = line.split('VALUES (',1)[1].rstrip().removesuffix(');')
            fields = [strip_token(x[0]) for x in SQL_TOKEN.finditer(payload)]
            if len(fields) != (2 if gene_row else 6):
                raise ValueError('Unexpected allowlisted SQL row format')
            tokens = [i.strip() for i in fields[-1].split('|') if i.strip()]
            cids = {i for i in tokens if i.isdigit()}
            malformed += len([i for i in tokens if not i.isdigit()])
            if gene_row:
                if fields[0] in genes:
                    raise ValueError('Duplicate gene mapping')
                genes[fields[0]] = cids
            else:
                herb_count += 1
                no_cids += not cids
                for cid in cids:
                    herbs[cid].append((fields[0],fields[1],fields[2],fields[4]))
    gcids = set().union(*genes.values())
    hcids = set(herbs)
    for cid in gcids & hcids:
        joined_rows.update(row[0] for row in herbs[cid])
    summary = dict(herb_source_rows=herb_count,herb_rows_without_numeric_cid=no_cids,
                   gene_source_rows=len(genes),gene_distinct_cids=len(gcids),herb_distinct_cids=len(hcids),
                   shared_cids=len(gcids & hcids),gene_only_cids=len(gcids-hcids),herb_only_cids=len(hcids-gcids),
                   herbs_with_gene_linkable_cid=len(joined_rows),non_numeric_tokens=malformed)
    write('cid_audit.tsv', [{'metric':k,'value':v} for k,v in summary.items()])
    return genes, herbs, summary


def inventory():
    archive_dir = ROOT/'proj/migraine'
    groups = {'Diff':'processed differential-expression table','Expression':'processed expression matrix',
              'Node':'literature-derived graph node export','Relationship':'literature-derived graph edge export'}
    items, project_set, n_samples = [], set(), 0
    for basename, kind in groups.items():
        with zipfile.ZipFile(archive_dir/(basename+'.zip')) as z:
            for member in sorted(x for x in z.namelist() if not x.endswith('/')):
                p = ROOT/member if basename in ('Node','Relationship') else archive_dir/member
                with z.open(member) as inp, p.open('rb') as local:
                    checksum = digest(inp)
                    matched = digest(local) == checksum
                if not matched:
                    raise ValueError('Archive divergence '+member)
                project = samples = None
                if basename in ('Diff','Expression'):
                    project = Path(member).name.split('_')[0]
                    project_set.add(project)
                if basename == 'Expression':
                    with p.open() as f:
                        fields = next(csv.reader(f,delimiter='\t'))
                    if fields[0] or fields[-1].strip().lower() != 'gene symbol':
                        raise ValueError('Unexpected expression header '+member)
                    samples = len(fields) - 2
                    n_samples += samples
                items.append(dict(archive=basename+'.zip',member=member,unit=kind,project=project,
                                  sample_columns=samples,sha256=checksum,unpacked_file_identical=matched))
    write('inventory.tsv',items)
    return len(project_set), n_samples, items
