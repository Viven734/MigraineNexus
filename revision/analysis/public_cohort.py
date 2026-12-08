"""Recompute three-cohort ranks using just the public source and data ZIP releases."""
import argparse
import json
import shutil
import tempfile
import zipfile
from pathlib import Path

import snapshot
from analyze import PROJECTS, cohort


def unpack_blood_files(outer, work):
    files={'Diff.zip':[f'diff/{project}_homo_PBMC_Migraine_Health.txt' for project in PROJECTS],
           'Expression.zip':[f'human/{project}_homo_PBMC_{group}.txt' for project in PROJECTS for group in ('Health','Migraine')]}
    for archive, members in files.items():
        # Use only the nine expected member names. Other SQL, datasets and graph evidence are never read.
        with outer.open(archive) as src, tempfile.TemporaryFile() as buf:
            shutil.copyfileobj(src,buf)
            buf.seek(0)
            with zipfile.ZipFile(buf) as nested:
                for member in members:
                    dst=work/member
                    dst.parent.mkdir(parents=True,exist_ok=True)
                    with nested.open(member) as data,dst.open('xb') as target:
                        shutil.copyfileobj(data,target)


def main():
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',required=True,type=Path)
    parser.add_argument('--out',required=True,type=Path)
    args=parser.parse_args()
    snapshot.OUT=args.out.resolve()
    snapshot.OUT.mkdir(parents=True,exist_ok=True)
    with tempfile.TemporaryDirectory() as folder,zipfile.ZipFile(args.data) as data:
        work=Path(folder)
        unpack_blood_files(data,work)
        df,pairs,loco=cohort(work)
    report={'common_genes':len(df),'three_way_direction_agreement':int(df.all_three_same_direction.sum()),
            'overlap_top39_when_omitting':dict(zip(loco.loc[loco.top_k==39,'omitted'],loco.loc[loco.top_k==39,'overlap']))}
    (snapshot.OUT/'public_cohort_summary.json').write_text(json.dumps(report,indent=2)+'\n')
    print(json.dumps(report,ensure_ascii=False))


if __name__=='__main__':
    main()
