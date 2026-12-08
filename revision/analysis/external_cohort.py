"""Direction-only external check using GEO-filtered 10x matrices (one donor per file)."""
import argparse
import gzip
import re
from itertools import combinations
from pathlib import Path

import h5py
import numpy as np
import pandas as pd
from scipy.sparse import csc_matrix
from scipy.stats import spearmanr, false_discovery_control
from snapshot import HERE, OUT, digest, write


def archive_manifest(family):
    selected = []
    with gzip.open(family,'rt') as handle:
        for record in handle.read().split('^SAMPLE = ')[1:]:
            sample = record.splitlines()[0].strip()
            title = re.search(r'!Sample_title = ((?:MI|HC)\d+), scRNAseq',record)
            if not title:
                continue
            donor = title.group(1)
            source = re.search(r'^!Sample_supplementary_file_1 = (\S+)',record,re.M).group(1).replace('ftp://','https://')
            selected.append(dict(gsm=sample,donor=donor,group='migraine' if donor.startswith('MI') else 'control',
                                 source_url=source))
    manifest = pd.DataFrame(selected)
    if manifest.group.value_counts().to_dict() != {'control':6,'migraine':5} or not manifest.donor.is_unique:
        raise ValueError('Incomplete or ambiguous series metadata')
    return manifest


def aggregate(folder, meta):
    counts, rows = [], []
    for row in meta.to_dict('records'):
        path = folder/('migraine_external_'+row['source_url'].split('/')[-1])
        with h5py.File(path) as h:
            m = h['matrix']
            ids = m['features/id'].asstr()[:]
            names = m['features/name'].asstr()[:]
            gene = m['features/feature_type'].asstr()[:] == 'Gene Expression'
            mat = csc_matrix((m['data'][:],m['indices'][:],m['indptr'][:]),shape=m['shape'][:])[gene,:].tocsc()
            ids = ids[gene]
            if len(set(ids)) != len(ids):
                raise ValueError('Duplicate gene identifiers in '+path.name)
            total = np.asarray(mat.sum(axis=0)).ravel()
            mito = np.asarray(mat[np.char.startswith(names[gene].astype(str),'MT-'),:].sum(axis=0)).ravel()
            keep = (np.diff(mat.indptr)>=200) & (mito<=0.20*np.maximum(total,1))
            row.update(source_barcodes=mat.shape[1],retained_cells=int(keep.sum()),
                       retained_gene_umis=int(total[keep].sum()),donor_qc_pass=bool(keep.sum()>=50))
            with path.open('rb') as f:
                row['matrix_sha256']=digest(f)
            rows.append(row)
            if row['donor_qc_pass']:
                s=pd.Series(np.asarray(mat[:,keep].sum(axis=1)).ravel().astype('int64'), index=ids,name=row['donor'])
                counts.append(s)
    qc=pd.DataFrame(rows)
    write('external_donor_qc.tsv',qc)
    y=pd.concat(counts,axis=1)
    if y.isna().any().any():
        raise ValueError('Feature sets differ by matrix; harmonization required')
    y.index.name='ensembl_id'
    # Store compact donor summaries, sufficient for completely offline analysis.
    write('external_pseudobulk.tsv.gz',y.reset_index())
    return y,qc


def evaluate(y,qc):
    fc=pd.read_csv(OUT/'gene_rank_sensitivity.tsv.gz',sep='\t').set_index('ensembl_id')
    groups=qc.set_index('donor').loc[y.columns,'group'].eq('migraine').to_numpy()
    if min(groups.sum(),(~groups).sum())<2:
        raise ValueError('Insufficient independent donors')
    cpm=y.div(y.sum(axis=0),axis=1)*1e6
    cpm=cpm[(cpm>=1).sum(axis=1)>=min(groups.sum(),(~groups).sum())]
    logs=np.log2(cpm+1)
    effect=logs.loc[:,groups].mean(axis=1)-logs.loc[:,~groups].mean(axis=1)
    merged=fc.join(effect.rename('external_delta_mean_log2cpm'),how='inner')
    merged['direction_match']=np.sign(merged.mean_signed_rank)==np.sign(merged.external_delta_mean_log2cpm)
    locked=fc.nsmallest(39,'absolute_score_rank')
    examples=pd.read_csv(HERE/'case_source_checks.tsv',sep='\t',dtype=str)
    hgnc=pd.read_csv(HERE/'hgnc_approved.tsv.gz',sep='\t')
    selected=locked.index.union(hgnc.loc[hgnc.symbol.isin(set(examples.symbol)|{'TNF'}),'ensembl_id'])
    table=fc.reindex(selected).join(effect.rename('external_delta_mean_log2cpm'))
    table['symbol']=table.index.map(hgnc.drop_duplicates('ensembl_id').set_index('ensembl_id').symbol)
    table['top39_exploratory']=table.index.isin(locked.index)
    table['in_external_feature_reference']=table.index.isin(y.index)
    table['expression_filter_pass']=table.index.isin(merged.index)
    # Exact, unadjusted donor-label permutation for descriptive sensitivity.
    retained=table.index.intersection(logs.index)
    X=logs.loc[retained].to_numpy()
    permuted=[]
    for ix in combinations(range(X.shape[1]),int(groups.sum())):
        mask=np.zeros(X.shape[1],dtype=bool);mask[list(ix)]=True
        permuted.append(X[:,mask].mean(axis=1)-X[:,~mask].mean(axis=1))
    p=(np.abs(np.array(permuted))>=np.abs(effect.loc[retained].to_numpy())-1e-12).mean(axis=0)
    table.loc[retained,'exact_unadjusted_p']=p
    tested=table.exact_unadjusted_p.dropna()
    table.loc[tested.index,'bh_q_over_tested_anchor_genes']=false_discovery_control(tested.to_numpy())
    write('external_anchor_genes.tsv',table.reset_index(names='ensembl_id'))
    common=merged.loc[merged.index.intersection(locked.index)]
    rows=[{'comparison':'all common expressed','mapped':len(merged),'discovery_genes':len(fc),'in_external_reference':int(fc.index.isin(y.index).sum()),'concordant':int(merged.direction_match.sum()),
           'rank_spearman':spearmanr(merged.mean_signed_rank,merged.external_delta_mean_log2cpm).statistic},
          {'comparison':'descriptive top39','mapped':len(common),'discovery_genes':len(locked),'in_external_reference':int(locked.index.isin(y.index).sum()),'concordant':int(common.direction_match.sum()),
           'rank_spearman':spearmanr(common.mean_signed_rank,common.external_delta_mean_log2cpm).statistic}]
    write('external_summary.tsv',rows)


if __name__=='__main__':
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--matrix-dir',type=Path,help='directory containing GEO files prefixed migraine_external_ and the family SOFT file')
    args=p.parse_args()
    if args.matrix_dir:
        meta=archive_manifest(args.matrix_dir/'migraine_external_family.soft.gz')
        y,qc=aggregate(args.matrix_dir,meta)
    else:
        y=pd.read_csv(OUT/'external_pseudobulk.tsv.gz',sep='\t').set_index('ensembl_id')
        qc=pd.read_csv(OUT/'external_donor_qc.tsv',sep='\t')
    evaluate(y,qc)
