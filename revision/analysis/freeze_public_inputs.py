"""Normalize official downloads into small, immutable analysis inputs. See README."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
PROJECTS = ['PRJEB40032', 'PRJEB67312', 'PRJNA1163973']
HET_COMMIT = 'e6347ad91f58c841232759e2274dceaff7a9cb03'


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def gz_tsv(filename, header, rows):
    with filename.open('wb') as raw, gzip.GzipFile(filename='', fileobj=raw, mode='wb', mtime=0) as gz, io.TextIOWrapper(gz, encoding='utf-8', newline='') as text:
        w = csv.writer(text, delimiter='\t', lineterminator='\n')
        w.writerow(header)
        w.writerows(rows)


def normalize(folder, output):
    inputs = []
    hgnc = folder / 'migraine_hgnc_full.tsv'
    inputs.append(hgnc)
    with hgnc.open() as f:
        records = csv.DictReader(f, delimiter='\t')
        subset = sorted((r['ensembl_gene_id'], r['entrez_id'], r['symbol']) for r in records
                        if r['status'] == 'Approved' and r['entrez_id'].isdigit() and r['ensembl_gene_id'].startswith('ENSG'))
    gz_tsv(output/'hgnc_approved.tsv.gz', ['ensembl_id', 'entrez_id', 'symbol'], subset)
    filename = folder / 'migraine_ot_full.json'
    inputs.append(filename)
    data = json.loads(filename.read_text())['data']
    if data['meta']['dataVersion'] != {'year': '26', 'month': '09', 'iteration': None}:
        raise ValueError('release changed; version the new input separately')
    disease = data['disease']
    if disease['id'] != 'MONDO_0005277':
        raise ValueError('incorrect disease returned')
    block = disease['associatedTargets']
    ot = [(r['target']['id'], r['target']['approvedSymbol'], r['score']) for r in block['rows']]
    if len(ot) != block['count'] or len({r[0] for r in ot}) != block['count']:
        raise ValueError('incomplete or duplicated Open Targets response')
    gz_tsv(output/'opentargets_26_09_migraine.tsv.gz', ['ensembl_id', 'symbol', 'direct_score'], sorted(ot))
    het = folder / 'migraine_hetnet_dag.tsv'
    inputs.append(het)
    with het.open() as f, (output / 'hetionet_migraine.tsv').open('w') as out:
        writer = csv.writer(out, delimiter='\t', lineterminator='\n')
        writer.writerow(['entrez_id', 'symbol', 'sources', 'row_license'])
        for r in csv.DictReader(f, delimiter='\t'):
            if r['doid_id'] == 'DOID:6364':
                writer.writerow([r['entrez_gene_id'], r['gene_symbol'], r['sources'], r['license'] or 'unspecified'])
    runs = []
    for project in PROJECTS:
        p = folder / f'migraine_runs_{project}.tsv'
        inputs.append(p)
        with p.open() as f:
            for r in csv.DictReader(f, delimiter='\t'):
                runs.append([project,r['sample_alias'],r['sample_accession'],r['run_accession'],r['experiment_title']])
    gz_tsv(output/'ena_blood_runs.tsv.gz', ['project','archive_alias','sample_accession','run_accession','experiment_title'], sorted(runs))
    publications = {}
    for i in range(3):
        path = folder / f'migraine_pubpop_{i}.json'
        inputs.append(path)
        for result in json.loads(path.read_text())['linksets']:
            gene, = result['ids']
            links = [link for block in result.get('linksetdbs', []) if block['linkname']=='gene_pubmed' for link in block['links']]
            publications[gene] = len(set(links))
    if len(publications) != 46:
        raise ValueError('Incomplete external publication coverage')
    gz_tsv(output/'ncbi_gene_pmid_counts.tsv.gz', ['entrez_id','ncbi_linked_pmids'], sorted(publications.items()))
    (output / 'public_input_hashes.json').write_text(json.dumps({p.name:sha(p) for p in inputs}, indent=2, sort_keys=True)+'\n')


if __name__ == '__main__':
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument('folder', type=Path)
    raw = p.parse_args().folder
    with tempfile.TemporaryDirectory(dir=HERE) as tmp:
        staging = Path(tmp)
        normalize(raw,staging)
        # Finish validating the entire download before replacing any frozen input.
        for file in sorted(staging.iterdir()):
            file.replace(HERE/file.name)
