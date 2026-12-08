"""Run descriptive analyses against frozen data. Usage is in README.md."""
import argparse
import json
import os
import re
import tempfile
from itertools import combinations

os.environ.setdefault('MPLCONFIGDIR', tempfile.gettempdir()+'/migraine-figure-cache')
import matplotlib
matplotlib.use('Agg')
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy.stats import spearmanr

from snapshot import CORE_DISEASE, HERE, OUT, ROOT, graph, inventory, tcm, write

PROJECTS = ['PRJEB40032', 'PRJEB67312', 'PRJNA1163973']


def cohort(project_dir=None):
    project_dir = project_dir or ROOT/'proj/migraine'
    tables = []
    rows = []
    meta = pd.read_csv(HERE/'ena_blood_runs.tsv.gz', sep='\t')
    for project in PROJECTS:
        file, = (project_dir/'diff').glob(project+'_*PBMC*')
        table = pd.read_csv(file, sep='\t')
        ids = table['ENSG'].str.replace(r'\.\d+$','',regex=True)
        if not ids.is_unique:
            raise ValueError('Duplicate stable IDs '+project)
        row = {'project':project, 'archive_runs':int((meta.project==project).sum()), 'de_rows':len(table)}
        aliases = set(meta.loc[meta.project==project,'archive_alias'])
        for group in ('Health','Migraine'):
            file, = (project_dir/'human').glob(project+'_*PBMC_'+group+'.txt')
            with file.open() as f:
                names = f.readline().rstrip('\r\n').split('\t')[1:-1]
            row[group.lower()+'_sample_columns'] = len(names)
            row[group.lower()+'_exact_archive_alias_matches'] = len(set(names) & aliases)
        rows.append(row)
        tables.append(pd.DataFrame({project:table.Log2FoldChange.to_numpy()},index=ids))
    write('cohort_inventory.tsv',rows)
    fc = pd.concat(tables,axis=1,join='inner').replace([np.inf,-np.inf],np.nan).dropna().sort_index()
    signs = np.sign(fc)
    # Ranks are calculated on the same universe for every cohort.
    ranks = fc.rank(method='average').sub((len(fc)+1)/2).div((len(fc)-1)/2)
    score = ranks.mean(axis=1)
    order = score.abs().sort_values(ascending=False,kind='stable')
    correlations = []
    for a,b in combinations(PROJECTS,2):
        nonzero = (signs[a]!=0)&(signs[b]!=0)
        correlations.append(dict(cohort_a=a,cohort_b=b,universe=len(fc),spearman_rho=spearmanr(fc[a],fc[b]).statistic,
                                 signed_pairs=int(nonzero.sum()),same_sign=int(((signs[a]==signs[b]) & nonzero).sum())))
    write('cohort_pairwise.tsv',correlations)
    loco = []
    per_drop = {}
    for p in PROJECTS:
        partial = ranks.drop(columns=p).mean(axis=1)
        per_drop[p] = partial.abs().sort_values(ascending=False,kind='stable')
        for k in (39,100):
            a,b = set(order.index[:k]),set(per_drop[p].index[:k])
            loco.append(dict(omitted=p,top_k=k,overlap=len(a&b),jaccard=len(a&b)/len(a|b),
                             rho_full_vs_subset=spearmanr(score,partial).statistic,
                             rho_heldout_vs_other_two=spearmanr(fc[p],partial).statistic))
    write('exploratory_leave_one_out.tsv',loco)
    flags = ((signs==1).all(axis=1) | (signs==-1).all(axis=1))
    result = fc.copy()
    result['all_three_same_direction'] = flags
    result['mean_signed_rank'] = score
    result['absolute_score_rank'] = pd.Series(range(1,len(order)+1),index=order.index)
    for p, ranking in per_drop.items():
        result['rank_without_'+p] = pd.Series(range(1,len(ranking)+1),index=ranking.index)
    result.index.name = 'ensembl_id'
    write('gene_rank_sensitivity.tsv.gz',result.reset_index())
    return result, pd.DataFrame(correlations), pd.DataFrame(loco)


def compare(df, direct, support, genes, herbs):
    hgnc = pd.read_csv(HERE/'hgnc_approved.tsv.gz',sep='\t',dtype=str)
    # Reject all ambiguous keys instead of choosing a transcript or organism using a name.
    hgnc = hgnc.loc[~hgnc.ensembl_id.duplicated(keep=False) & ~hgnc.entrez_id.duplicated(keep=False)].set_index('ensembl_id')
    ot = pd.read_csv(HERE/'opentargets_26_09_migraine.tsv.gz',sep='\t').set_index('ensembl_id')
    het = pd.read_csv(HERE/'hetionet_migraine.tsv',sep='\t',dtype=str)
    historical = set(het.loc[het.sources.str.contains('DisGeNET',regex=False),'entrez_id'])
    panel = df.join(hgnc,how='inner')
    panel['graph_root_link'] = panel.entrez_id.isin(direct)
    panel['retained_pmids'] = panel.entrez_id.map(lambda i:len(support.get(i,())))
    panel['hetionet'] = panel.entrez_id.isin(het.entrez_id)
    panel['disgenet_via_hetionet'] = panel.entrez_id.isin(historical)
    panel['open_targets_direct_score'] = ot.direct_score.reindex(panel.index)
    root_publication_counts = pd.Series({i:len(support.get(i,())) for i in direct})
    root_ranks = root_publication_counts.rank(method='min',ascending=False)
    panel['root_neighbor_publication_rank'] = panel.entrez_id.map(root_ranks)
    panel['opentargets_score_rank'] = ot.direct_score.rank(method='min',ascending=False).reindex(panel.index)
    panel['linkable_cids'] = panel.symbol.map(lambda s:len(genes.get(s,set()) & herbs.keys()))
    selection = panel[panel.all_three_same_direction & panel.graph_root_link & (panel.linkable_cids>0)].sort_values('absolute_score_rank')
    steps = [('Three finite cohort effects',len(df)),('One-to-one HGNC IDs',len(panel)),
             ('All three effects have the same sign',int(panel.all_three_same_direction.sum())),
             ('Plus a direct root-migraine graph edge',int((panel.all_three_same_direction & panel.graph_root_link).sum())),
             ('Plus an ingredient with a herb mapping',len(selection))]
    write('case_filter_counts.tsv',[dict(stage=s,genes=n) for s,n in steps])
    write('integrated_candidates.tsv',selection.reset_index())
    finite_sets = {
        'Hetionet v1.0 DaG':set(het.entrez_id),
        'Historical DisGeNET-labelled subset in Hetionet':historical,
        'Open Targets 26.09 direct associations':set(hgnc.reindex(ot.index).entrez_id.dropna()),
        'Local BATMAN-derived gene-to-CID export':set(hgnc[hgnc.symbol.isin(genes)].entrez_id)}
    counts = [len(het),len(historical),len(ot),len(genes)]
    mapped_local = set(direct) & set(hgnc.entrez_id)
    comparable = []
    for n,(resource,ids) in zip(counts,finite_sets.items()):
        overlap = ids & mapped_local
        comparable.append({'resource':resource,'source_records':n,'comparable_entrez':len(ids),
            'local_root_hgnc_entrez':len(mapped_local),'overlap_entrez':len(overlap),
            'source_only_entrez':len(ids-mapped_local),'local_only_entrez':len(mapped_local-ids),
            'jaccard':len(overlap)/len(mapped_local|ids)})
    write('resource_overlap.tsv',comparable)
    joined = pd.DataFrame({'entrez_id':sorted(set().union(*finite_sets.values(),mapped_local),key=int)})
    joined['local_root'] = joined.entrez_id.isin(mapped_local)
    for resource,ids in finite_sets.items():
        joined[resource] = joined.entrez_id.isin(ids)
    write('resource_membership.tsv.gz',joined)
    if selection.empty:
        return panel,None,steps
    checks = pd.read_csv(HERE/'case_source_checks.tsv',sep='\t',dtype=str)
    verified = set(checks.loc[checks.decision=='retain','entrez_id'])
    chosen = selection.loc[selection.entrez_id.isin(verified)].iloc[0]
    evidence = [dict(entrez_id=chosen.entrez_id,symbol=chosen.symbol,pmid=p,relationship=t,
                     start_id=a,end_id=b) for p,t,a,b in sorted(direct[chosen.entrez_id])]
    evidence = pd.DataFrame(evidence)
    evidence = evidence.merge(checks,how='left',on=['symbol','entrez_id','pmid'],validate='many_to_one')
    write('case_literature.tsv',evidence)
    cids = sorted(genes[chosen.symbol] & herbs.keys(),key=int)
    items = []
    for cid in cids:
        # Retain the denominator and one deterministic example per ingredient.
        h = sorted(herbs[cid],key=lambda row:int(row[0]))
        items.append(dict(symbol=chosen.symbol,cid=cid,herb_rows=len(h),example_source_row=h[0][0],
                          example_pinyin=h[0][1],example_chinese=h[0][2],example_latin=h[0][3]))
    write('case_ingredients.tsv',items)
    return panel,chosen,steps


def figures(entities,relations,summary,cids,pairs,loco,out):
    plt.rcParams.update({'font.size':9,'axes.spines.top':False,'axes.spines.right':False,
                         'pdf.fonttype':42,'svg.fonttype':'none'})
    fig,ax=plt.subplots(1,2,figsize=(10,4.7),layout='constrained')
    labels=['Processed RNA-seq projects','Differential contrasts','Herb mapping rows','Gene mapping rows',
            'Herb ingredient IDs','Gene ingredient IDs']
    counts=[summary['projects'],summary['contrasts'],cids['herb_source_rows'],cids['gene_source_rows'],
            cids['herb_distinct_cids'],cids['gene_distinct_cids']]
    labels2=['Unique nodes','Unique typed directed edges','PMIDs retained on edges','Herb nodes','Edges involving herbs']
    counts2=[sum(entities.values()),sum(relations.values()),summary['unique_edge_pmids'],entities['herb'],summary['herb_edges']]
    for axis,l,n,title,colors in zip(ax,[labels,labels2],[counts,counts2],['Inputs and mappings','Literature-derived graph'],[['#487FAC']*2+['#B36E39']*4,['#52847B']*5]):
        bars=axis.barh(l,n,color=colors)
        axis.set_xscale('log')
        axis.invert_yaxis()
        axis.bar_label(bars,labels=[f'{v:,}' for v in n],padding=3,fontsize=8)
        axis.set_xlim(1,max(n)*4)
        axis.set_title(title)
        axis.set_xlabel('Count (log scale; units listed on each row)')
    fig.savefig(out/'source_counts.pdf',metadata={'CreationDate': None,'ModDate': None});plt.close(fig)
    fig,axes=plt.subplots(1,2,figsize=(10,4.5),layout='constrained')
    pair_labels=[a.replace('PRJ','')+' / '+b.replace('PRJ','') for a,b in zip(pairs.cohort_a,pairs.cohort_b)]
    vals=pairs.spearman_rho.to_numpy()
    axes[0].barh(pair_labels,vals,color='#336F89')
    axes[0].axvline(0,color='#222',linewidth=.7)
    axes[0].set(xlabel='Spearman correlation of log2 fold changes',title='Between-cohort concordance',xlim=(-1,1))
    for i,v in enumerate(vals):
        axes[0].text(v+.025 if v>=0 else v-.025,i,f'{v:.3f}',va='center',ha='left' if v>=0 else 'right')
    display=loco[loco.top_k==39]
    bars=axes[1].barh(display.omitted,display.overlap,color='#52847B')
    axes[1].bar_label(bars,padding=3)
    axes[1].set(xlim=(0,39),xlabel='Retained among 39 highest absolute scores',title='Omit one cohort · descriptive re-ranking')
    fig.savefig(out/'cohort_robustness.pdf',metadata={'CreationDate': None,'ModDate': None});plt.close(fig)


def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--out',type=type(OUT),default=OUT,help='use default output unless running a verification copy')
    args=p.parse_args()
    import snapshot
    global_dir=args.out.resolve()
    snapshot.OUT=global_dir
    global_dir.mkdir(parents=True,exist_ok=True)
    direct,support,entities,rels,summary=graph()
    genes,herbs,cids=tcm()
    projects,samples,archives=inventory()
    summary.update(projects=projects,expression_sample_columns=samples,contrasts=sum(x['archive']=='Diff.zip' for x in archives))
    df,pairs,loco=cohort()
    panel,chosen,steps=compare(df,direct,support,genes,herbs)
    distributions=[]
    counts=np.array([len(values) for values in support.values()])
    for name,x in [('unique typed gene IDs with retained PMID',len(counts)),('one retained PMID',int((counts==1).sum())),
                   ('median retained PMIDs',float(np.median(counts))),('90th percentile retained PMIDs',float(np.quantile(counts,.9))),
                   ('maximum retained PMIDs',int(counts.max())),('top 1% share of gene-PMID incidences',float(np.sort(counts)[-int(np.ceil(.01*len(counts))):].sum()/counts.sum()))]:
        distributions.append(dict(metric=name,value=x))
    write('publication_concentration.tsv',distributions)
    figures(entities,rels,summary,cids,pairs,loco,global_dir)
    write('case_downranking_example.tsv',panel[panel.symbol=='TNF'].reset_index())
    report=dict(summary,common_genes=len(df),three_way_direction_agreement=int(df.all_three_same_direction.sum()),
                ranked_candidates=steps[-1][1],first_source_checked_candidate=chosen.symbol if chosen is not None else None)
    (global_dir/'summary.json').write_text(json.dumps(report,indent=2)+'\n')


if __name__=='__main__':
    main()
