"""Quantify publication concentration on a fixed public panel and verify TCM paths."""
import json
import numpy as np
import pandas as pd
from scipy.stats import spearmanr
from snapshot import HERE,OUT,ROOT,tcm,write

def main():
    hetionet=pd.read_csv(HERE/'hetionet_migraine.tsv',sep='\t',dtype=str)
    independent=pd.read_csv(HERE/'ncbi_gene_pmid_counts.tsv.gz',sep='\t',dtype={'entrez_id':str})
    local=pd.read_csv(OUT/'gene_publication_support.tsv.gz',sep='\t',dtype={'entrez_id':str})
    ht=hetionet[['entrez_id','symbol']].merge(independent,validate='one_to_one')
    ht=ht.merge(local,how='left',validate='one_to_one')
    # These are actual absent incident edges in an enumerated local graph, not unknown external measurements.
    ht['incident_edges']=ht.incident_edges.fillna(0).astype(int)
    ht['distinct_retained_pmids']=ht.distinct_retained_pmids.fillna(0).astype(int)
    ht['root_migraine_edge']=ht.root_migraine_edge.eq(True)
    ht=ht.sort_values(['ncbi_linked_pmids','entrez_id'])
    ht['external_popularity_half']=['lower']*(len(ht)//2)+['upper']*(len(ht)-len(ht)//2)
    write('external_publication_bias_panel.tsv',ht)
    rho=spearmanr(ht.ncbi_linked_pmids,ht.incident_edges).statistic
    rhos=spearmanr(ht.ncbi_linked_pmids,ht.distinct_retained_pmids).statistic
    rng=np.random.default_rng(20261203)
    vals=[]
    for i in range(2000):
        idx=rng.integers(0,len(ht),size=len(ht))
        vals.append(spearmanr(ht.ncbi_linked_pmids.to_numpy()[idx],ht.incident_edges.to_numpy()[idx]).statistic)
    lower,upper=np.quantile(vals,[.025,.975])
    split=ht.groupby('external_popularity_half',sort=True)
    (OUT/'publication_bias.json').write_text(json.dumps({
        'fixed_hetio_panel':len(ht),'external_counts_source':'NCBI Entrez Gene -> linked PubMed records; all diseases',
        'rho_gene_publications_vs_local_incident_edges':rho,'bootstrap_95_percentile_lower':lower,
        'bootstrap_95_percentile_upper':upper,'seed':20261203,'gene_bootstrap_draws':2000,
        'rho_gene_publications_vs_local_retained_pmids':rhos,
        'halves':{key:{'n':len(x),'root_neighbors':int(x.root_migraine_edge.sum()),'median_incident_edges':float(x.incident_edges.median())} for key,x in split}
    },indent=2)+'\n')
    flags,anchors=[],[]
    for p in sorted((ROOT/'proj/migraine/diff').glob('*.txt')):
        table=pd.read_csv(p,sep='\t')
        yes=table['Significance'].eq('Yes')
        effect=pd.to_numeric(table['Log2FoldChange'],errors='coerce')
        q=pd.to_numeric(table['P.adj'],errors='coerce')
        assessable=effect.notna() & q.notna()
        new=(q<.05) & (effect.abs()>=1)
        flags.append(dict(file=p.name,rows=len(table),numeric_testable=int(assessable.sum()),legacy_yes=int(yes.sum()),
                    positive_legacy_yes=int((yes & (effect>0)).sum()),negative_legacy_yes=int((yes & (effect<0)).sum()),
                    two_sided_q_005_abs_log2fc_ge1=int(new.sum()),legacy_yes_fails_rule=int((yes & assessable & ~new).sum()),
                    legacy_no_passes_rule=int((~yes & new).sum()),negative_passes_rule=int((new & (effect<0)).sum())))
        if '_homo_PBMC_' in p.name:
            columns=['Project','ENSG','GeneSymbol','Log2FoldChange','Pvalue','P.adj','Significance']
            anchors.extend(table.loc[table.GeneSymbol.isin(['S100B','OLR1','TNF']),columns].to_dict('records'))
    write('legacy_significance_audit.tsv',flags)
    write('case_cohort_statistics.tsv',anchors)
    genes,herbs,_=tcm()
    checks=[('5717','TIAN MA','115067','Gastrodin','28841268'),('4916','CHUAN XIONG','445858','Ferulic Acid','28841268'),
            ('6264','DAN SHEN','160254','Cryptotanshinone','')]
    rows=[]
    for source_row,pinyin,cid,title,pmid in checks:
        herb,= [r for r in herbs[cid] if r[0]==source_row and r[1]==pinyin]
        rows.append(dict(source_row=source_row,herb=pinyin,chinese=herb[2],latin=herb[3],pubchem_cid=cid,
                         pubchem_title=title,measured_compound_reference_pmid=pmid,
                         s100b_mapping_in_local_gene_cid=cid in genes['S100B']))
    write('herb_ingredient_examples.tsv',rows)

if __name__=='__main__':
    main()
