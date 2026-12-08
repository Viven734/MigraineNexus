"""Download official public inputs before using freeze_public_inputs.py; never read project data."""
import argparse
import csv
import subprocess
import time
from pathlib import Path

from freeze_public_inputs import HERE, HET_COMMIT, PROJECTS
from external_cohort import archive_manifest


def get(url, out, payload=None):
    tmp=out.with_name(out.name+'.part')
    args=['curl','-L','--fail','--silent','--show-error','--max-time','600','--retry','2','--output',str(tmp)]
    if payload:
        import json
        args.extend(['-H','Content-Type: application/json','--data',json.dumps(payload)])
    subprocess.run(args+[url],check=True)
    tmp.replace(out)


def download(d, external):
    d.mkdir(parents=True,exist_ok=True)
    if external:
        soft=d/'migraine_external_family.soft.gz'
        get('https://ftp.ncbi.nlm.nih.gov/geo/series/GSE269nnn/GSE269117/soft/GSE269117_family.soft.gz',soft)
        for r in archive_manifest(soft).to_dict('records'):
            name=r['source_url'].split('/')[-1]
            get('https://www.ncbi.nlm.nih.gov/geo/download/?acc='+r['gsm']+'&format=file&file='+name,
                d/('migraine_external_'+name))
        return
    get('https://storage.googleapis.com/public-download-files/hgnc/tsv/tsv/hgnc_complete_set.txt',d/'migraine_hgnc_full.tsv')
    get('https://raw.githubusercontent.com/dhimmel/integrate/'+HET_COMMIT+'/compile/DaG-association.tsv',d/'migraine_hetnet_dag.tsv')
    get('https://api.platform.opentargets.org/api/v4/graphql',d/'migraine_ot_full.json',{'query':
        '{meta{dataVersion{year month iteration}} disease(efoId:"MONDO_0005277"){id name associatedTargets(enableIndirect:false,page:{index:0,size:3000}){count rows{target{id approvedSymbol} score}}}}'})
    for p in PROJECTS:
        get('https://www.ebi.ac.uk/ena/portal/api/filereport?accession='+p+
            '&result=read_run&fields=study_accession,sample_accession,sample_alias,experiment_title,run_accession&format=tsv&limit=0',
            d/('migraine_runs_'+p+'.tsv'))
    with (HERE/'hetionet_migraine.tsv').open() as f:
        genes=[r['entrez_id'] for r in csv.DictReader(f,delimiter='\t')]
    for start in range(0,len(genes),16):
        get('https://eutils.ncbi.nlm.nih.gov/entrez/eutils/elink.fcgi?dbfrom=gene&db=pubmed&linkname=gene_pubmed&retmode=json&'+
            '&'.join('id='+x for x in genes[start:start+16]),d/f'migraine_pubpop_{start//16}.json')
        time.sleep(.35)

if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('raw_folder',type=Path)
    parser.add_argument('--external',action='store_true',help='download the eleven GSE269117 donor matrices instead')
    opts=parser.parse_args()
    download(opts.raw_folder,opts.external)
