"""Check every statement of the relational release and optionally do a real MariaDB bootstrap import."""
import argparse
import csv
import gzip
import hashlib
import io
import json
import os
import re
import subprocess
import tempfile
import zipfile
from collections import Counter, defaultdict
from pathlib import Path

from snapshot import ROOT, OUT

HEADER = re.compile(rb'^CREATE TABLE `([a-zA-Z0-9_]+)`')
INSERT = re.compile(rb'^INSERT INTO `?([a-zA-Z0-9_]+)`? ')
SYMBOL = re.compile(rb'^INSERT INTO (human|mouse|rat)_gene \(Gene\) VALUES \(CONVERT\(0x([0-9a-f]+) USING utf8mb4\)\) ON DUPLICATE KEY UPDATE Gene=Gene;$')
MAPPINGS = {'herb_cid','gene_cid'}
GENE = {'human_gene','mouse_gene','rat_gene'}


def scan(stream, allowed, strict):
    ddl={}
    digests=defaultdict(hashlib.sha256)
    counts=Counter()
    genes=defaultdict(set)
    current=None
    buffer=[]
    for raw in stream:
        line=raw.rstrip(b'\r\n')
        if not line.strip():
            continue
        m=HEADER.match(line)
        if m:
            current=m[1].decode()
            buffer=[line]
            if strict and current not in allowed:
                raise ValueError('Unexpected public DDL table')
            continue
        if current is not None:
            if current in allowed:
                buffer.append(line)
            if line.endswith(b';'):
                if current in allowed:
                    if current in ddl:
                        raise ValueError('Duplicate DDL')
                    ddl[current]=b'\n'.join(buffer)
                current=None
            continue
        m=INSERT.match(line)
        if m:
            table=m[1].decode()
            if table not in allowed:
                if strict:
                    raise ValueError('Unexpected public insert target')
                continue
            if strict and table in MAPPINGS:
                raise ValueError('Source-restricted data present')
            counts[table]+=1
            if table not in GENE|MAPPINGS:
                digests[table].update(line+b'\n')
            elif strict:
                item=SYMBOL.fullmatch(line)
                if item is None:
                    raise ValueError('Public symbol row has unexpected structure')
                symbol=bytes.fromhex(item[2].decode()).decode('utf-8')
                if not symbol:
                    raise ValueError('Empty public symbol')
                genes[table].add(symbol)
        elif strict and line!=b'SET NAMES utf8mb4;':
            raise ValueError('Unexpected public SQL statement')
    if current is not None:
        raise ValueError('Unterminated DDL')
    return ddl,digests,counts,genes


def audit(archive):
    contrasts={p.stem for p in (ROOT/'proj/migraine/diff').glob('*.txt')}
    allowed=contrasts|GENE|MAPPINGS
    with (ROOT/'migraine.sql').open('rb') as f:
        orig,hashed,counts,_=scan(f,allowed,False)
    with zipfile.ZipFile(archive) as z,z.open('expression-tables.sql.gz') as raw,gzip.GzipFile(fileobj=raw) as sql:
        public,packed,other,genes=scan(sql,allowed,True)
    if set(orig)!=allowed or set(public)!=allowed:
        raise ValueError('Incomplete schema')
    expected=defaultdict(set)
    for table in sorted(contrasts):
        species='human' if '_homo_' in table else 'rat' if '_rat_' in table else 'mouse'
        with (ROOT/'proj/migraine/diff'/(table+'.txt')).open() as f:
            r=csv.DictReader(f,delimiter='\t')
            expected[species+'_gene'].update(x['GeneSymbol'] for x in r if x['GeneSymbol'] not in ('','NA'))
    results=[]
    for table in sorted(allowed):
        exact_ddl=orig[table]==public[table]
        comparable=lambda blob:re.sub(rb'\sAUTO_INCREMENT\s*=\s*\d+\b',b'',blob)
        if comparable(orig[table])!=comparable(public[table]):
            raise ValueError('Schema changed in '+table)
        checksum=packed[table].hexdigest() if table in contrasts else None
        if table in contrasts and (counts[table]!=other[table] or checksum!=hashed[table].hexdigest()):
            raise ValueError('Differential inserts differ '+table)
        if table in GENE and (expected[table]!=genes[table] or len(expected[table])!=other[table]):
            raise ValueError('Species symbol set differs '+table)
        results.append(dict(table=table,snapshot_rows=counts[table],public_insert_statements=other[table],
                schema_identical_after_line_endings=exact_ddl,permitted_schema_difference='none' if exact_ddl else 'auto_increment starting value',
                validated_public_content='original insert stream' if table in contrasts else 'unique symbols from differential downloads' if table in GENE else 'schema only',
                diff_insert_sha256=checksum or 'NA'))
    return results


def import_sql(archive,mysqld,work,share,audit_results):
    data=work/'data';data.mkdir()
    sql_path=work/'restore.sql'
    with sql_path.open('wb') as out:
        out.write(b'CREATE DATABASE migraine CHARACTER SET utf8mb4;\nUSE migraine;\n')
        out.write(b'SET autocommit=0;\n')
        with zipfile.ZipFile(archive) as z,z.open('expression-tables.sql.gz') as raw,gzip.GzipFile(fileobj=raw) as source:
            for line in source:
                out.write(line)
        out.write(b'COMMIT;\n')
        # Bootstrap uses a newline-delimited batch interface. INTO OUTFILE records successful query completion.
        for i,table in enumerate(sorted(r['table'] for r in audit_results)):
            out.write(f"SELECT COUNT(*) INTO OUTFILE '{work}/count{i}.txt' FROM `{table}`;\n".encode())
        for i,(table,symbol) in enumerate([('human_gene','GAPDH'),('mouse_gene','Gapdh'),('rat_gene','Gapdh')]):
            out.write(f"SELECT COUNT(*) INTO OUTFILE '{work}/symbol{i}.txt' FROM `{table}` WHERE BINARY Gene='{symbol}';\n".encode())
    args=[str(mysqld),'--no-defaults','--bootstrap','--skip-networking','--datadir='+str(data),
          '--innodb-buffer-pool-size=128M','--innodb-flush-log-at-trx-commit=2','--secure-file-priv='+str(work),
          '--tmpdir='+str(work),'--log-error='+str(work/'engine.log')]
    if share:args.append('--lc-messages-dir='+str(share))
    with sql_path.open('rb') as inp:
        proc=subprocess.run(args,stdin=inp,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
    if proc.returncode:
        raise RuntimeError('MariaDB bootstrap import failed; '+(proc.stderr.decode(errors='replace')[-600:]))
    counts={t:int((work/f'count{i}.txt').read_text()) for i,t in enumerate(sorted(r['table'] for r in audit_results))}
    if any(int((work/f'symbol{i}.txt').read_text())!=1 for i in range(3)):
        raise ValueError('Lookup for species marker failed')
    for row in audit_results:
        table=row['table']
        if table not in GENE and counts[table]!=row['public_insert_statements']:
            raise ValueError('Restored row count differs '+table)
        row['mariadb_restored_rows']=counts[table]
    return subprocess.check_output([str(mysqld),'--no-defaults','--version'],text=True).strip()


if __name__=='__main__':
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--data',type=Path,required=True)
    parser.add_argument('--mysqld',type=Path)
    parser.add_argument('--lc-messages-dir',type=Path)
    args=parser.parse_args()
    audit_results=audit(args.data)
    version=None
    if args.mysqld:
        with tempfile.TemporaryDirectory(prefix='migraine-public-db-',dir='/tmp') as folder:
            version=import_sql(args.data,args.mysqld,Path(folder),args.lc_messages_dir,audit_results)
    name='public_sql_restore.tsv' if version else 'public_sql_static_audit.tsv'
    with (OUT/name).open('w') as f:
        writer=csv.DictWriter(f,fieldnames=audit_results[0].keys(),delimiter='\t',lineterminator='\n')
        writer.writeheader();writer.writerows(audit_results)
    print(json.dumps(dict(tables=len(audit_results),data_zip_sha256=hashlib.sha256(args.data.read_bytes()).hexdigest(),
                          engine=version,output=name)))
