"""Prepare an isolated data directory for the local Compose stack."""
import argparse
import gzip
import hashlib
import json
import os
from pathlib import Path
import re
import secrets
import shutil
import tempfile
from zipfile import ZIP_DEFLATED, ZipFile

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ARCHIVES = ("Expression", "Diff", "Node", "Relationship")
DIFF_TABLES = set(re.findall(r"db_table = '([^']+)'", (ROOT / "proj/migraine/backend/models.py").read_text()))
EXPECTED_TABLES = {t for t in DIFF_TABLES if t.startswith(("PRJNA", "PRJEB"))} | {
    "human_gene", "mouse_gene", "rat_gene", "herb_cid", "gene_cid"
}


def digest(path):
    h = hashlib.sha256()
    with path.open("rb") as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b""):
            h.update(chunk)
    return h.hexdigest()


def filter_dump(source, writer, schema_only=False):
    """Copy only recognized CREATE statements and INSERT rows for scientific tables."""
    seen = set()
    counts = {}
    in_schema = False
    with source.open("rb") as lines:
        for line in lines:
            if in_schema:
                writer.write(line)
                in_schema = not line.rstrip().endswith(b";")
                continue
            match = re.match(rb"CREATE TABLE `([A-Za-z0-9_]+)`", line)
            if match and match[1].decode() in EXPECTED_TABLES:
                table = match[1].decode()
                if table in seen:
                    raise ValueError(f"duplicate schema for {table}")
                seen.add(table)
                writer.write(line)
                in_schema = not line.rstrip().endswith(b";")
                continue
            if not schema_only and line.startswith(b"INSERT INTO "):
                match = re.match(rb"INSERT INTO `([A-Za-z0-9_]+)` VALUES ", line)
                if match and match[1].decode() in EXPECTED_TABLES:
                    table = match[1].decode()
                    if not line.rstrip().endswith(b";") or table not in seen:
                        raise ValueError(f"unsupported dump format for {table}")
                    writer.write(line)
                    counts[table] = counts.get(table, 0) + 1
    if in_schema or seen != EXPECTED_TABLES or (not schema_only and set(counts) != seen):
        raise ValueError("Incomplete scientific schema or data")
    return counts


def unpack(archive, directory, allowed):
    with ZipFile(archive) as z:
        for member in z.infolist():
            if member.is_dir():
                continue
            if re.fullmatch(allowed, member.filename) is None:
                raise ValueError(f"unexpected member in {archive.name}: {member.filename}")
            target = directory / member.filename
            target.parent.mkdir(parents=True, exist_ok=True)
            with z.open(member) as src, target.open("xb") as dst:
                shutil.copyfileobj(src, dst)


def snapshot(folder, source):
    manifest = json.loads((ROOT / "proj/vue-notus-main/public/release/manifest.json").read_text())
    project = source / "proj/migraine"
    for name in ARCHIVES:
        src = project / (name + ".zip")
        if digest(src) != manifest["archives"][src.name]["sha256"]:
            raise ValueError(f"Checksum mismatch for {src.name}")
        shutil.copyfile(src, folder / "download" / src.name)
    unpack(project / "Expression.zip", folder, r"(human|mouse|rat)/[A-Za-z0-9_.-]+\.txt")
    for name, csv_file in (("Node", "nodes.csv"), ("Relationship", "relationships.csv")):
        unpack(project / (name + ".zip"), folder / "graph", re.escape(csv_file))
    with gzip.open(folder / "science.sql.gz", "wb") as out:
        out.write(b"SET NAMES utf8mb4;\n")
        counts = filter_dump(source / "migraine.sql", out)
    (folder / "sql-row-counts.json").write_text(json.dumps(counts, indent=2) + "\n")


def archived(folder, bundle):
    """Run the public research edition from the separately deposited dataset."""
    with ZipFile(bundle) as data:
        for name in ("Expression.zip", "Diff.zip", "Node.zip"):
            with data.open(name) as src, (folder / "download" / name).open("xb") as dst:
                shutil.copyfileobj(src, dst)
        with data.open("expression-tables.sql.gz") as src, (folder / "science.sql.gz").open("xb") as dst:
            shutil.copyfileobj(src, dst)
        unpack(folder / "download/Expression.zip", folder, r"(human|mouse|rat)/[A-Za-z0-9_.-]+\.txt")
        unpack(folder / "download/Node.zip", folder / "graph", r"nodes\.csv")
        rels = folder / "graph/relationships.csv"
        with data.open("relationship-identifiers.csv") as src, rels.open("xb") as dst:
            shutil.copyfileobj(src, dst)
        with ZipFile(folder / "download/Relationship.zip", "w", ZIP_DEFLATED) as z:
            z.write(rels, "relationships.csv")


def demonstration(folder):
    """Create a small synthetic fixture with the production tables and all four downloads."""
    project = "PRJEB40032"
    diff_table = f"{project}_homo_PBMC_Migraine_Health"
    with gzip.open(folder / "science.sql.gz", "wb") as out:
        out.write((HERE / "demo-schema.sql").read_bytes())
        out.write(f"""
INSERT INTO human_gene (Gene,Description,Summary,Alias) VALUES ('B2M','Demo gene','Synthetic records for software testing','');
INSERT INTO gene_cid (Gene,CID) VALUES ('B2M','101');
INSERT INTO herb_cid (Pinyin,Chinese,English,Latin,Ingredients) VALUES ('Demo','','Demo herb','','101'),('Decoy','','Partial identifier','','1010');
INSERT INTO {diff_table} (ENSG,BaseMean,Log2FoldChange,Pvalue,`P.adj`,Significance,Project,Species,`Group`,GeneSymbol) VALUES ('DEMO1','1','1','0.5','0.5','No','{project}','Homo sapiens','Migraine_Health','B2M');
""".encode())
    items = {}
    for species in ("human", "mouse", "rat"):
        f = folder / species / f"DEMO_{species}_sample_Test.txt"
        f.parent.mkdir()
        f.write_text("GeneID\tsample1\tsample2\tGene symbol\nDEMO1\t1\t2\tB2M\n")
    items["Expression"] = [f for s in ("human", "mouse", "rat") for f in (folder / s).glob("*.txt")]
    diff = folder / "diff" / (diff_table + ".txt")
    diff.parent.mkdir()
    diff.write_text("ENSG\tBaseMean\tLog2FoldChange\tPvalue\tP.adj\tSignificance\tProject\tSpecies\tGroup\tGeneSymbol\nDEMO1\t1\t1\t0.5\t0.5\tNo\tPRJEB40032\tHomo sapiens\tMigraine_Health\tB2M\n")
    items["Diff"] = [diff]
    graph = folder / "graph"
    graph.mkdir()
    nodes, rels = graph / "nodes.csv", graph / "relationships.csv"
    nodes.write_text("node_id:ID,name,type,normalized_id,probability,:LABEL\ng,B2M,gene,demo-g,1,GENE\nd,Demo disease,disease,demo-d,1,DISEASE\n")
    rels.write_text(":START_ID,:END_ID,type:TYPE,pmid,context\ng,d,associated_with,,Synthetic demonstration sentence.\n")
    items.update(Node=[nodes], Relationship=[rels])
    for name, paths in items.items():
        with ZipFile(folder / "download" / (name + ".zip"), "w", ZIP_DEFLATED) as z:
            for path in paths:
                z.write(path, path.name if path.parent == graph else path.relative_to(folder))


def write_manifest(data, mode):
    metadata = json.loads((ROOT / "proj/vue-notus-main/public/release/manifest.json").read_text())
    metadata["mode"] = mode
    if mode in {"demo", "archive"}:
        metadata["archives"] = {}
        if mode == "demo":
            metadata.update(version="synthetic-demo-1", github=None, doi=None)
        for path in sorted((data / "download").glob("*.zip")):
            with ZipFile(path) as demo_zip:
                metadata["archives"][path.name] = {"sha256": digest(path), "bytes": path.stat().st_size, "members": [m.filename for m in demo_zip.infolist() if not m.is_dir()]}
    with tempfile.NamedTemporaryFile("w", dir=data, delete=False) as f:
        json.dump(metadata, f, indent=2)
        f.write("\n")
    os.chmod(f.name, 0o644)
    os.replace(f.name, data / "manifest.json")


def main():
    cli = argparse.ArgumentParser(description=__doc__)
    cli.add_argument("mode", choices=("demo", "archive", "snapshot"))
    cli.add_argument("--source", type=Path, default=ROOT, help="original handover directory for snapshot mode")
    cli.add_argument("--bundle", type=Path, help="published data ZIP for archive mode")
    cli.add_argument("--workspace", type=Path, default=ROOT, help="Compose project directory")
    args = cli.parse_args()
    if args.mode == "archive" and not args.bundle:
        cli.error("--bundle is required in archive mode")
    base = args.workspace.resolve()
    local = base / ".local"
    local.mkdir(exist_ok=True)
    final = local / "data"
    if final.exists():
        if not (final / "mode").is_file() or (final / "mode").read_text().strip() != args.mode:
            cli.error("existing data use a different mode; use a separate checkout and Compose project")
    else:
        with tempfile.TemporaryDirectory(dir=local) as temp:
            staging = Path(temp) / "data"
            (staging / "download").mkdir(parents=True)
            if args.mode == "snapshot":
                snapshot(staging, args.source.resolve())
            elif args.mode == "archive":
                archived(staging, args.bundle)
            else:
                demonstration(staging)
            (staging / "mode").write_text(args.mode + "\n")
            staging.rename(final)
    write_manifest(final, args.mode)
    env = base / ".env"
    if not env.exists():
        with os.fdopen(os.open(env, os.O_WRONLY | os.O_CREAT | os.O_EXCL, 0o600), "w") as f:
            for var in ("DJANGO_SECRET_KEY", "MIGRAINE_DB_PASSWORD", "LOCAL_DB_ROOT_PASSWORD", "NEO4J_PASSWORD"):
                f.write(f"{var}={secrets.token_hex(32)}\n")
            f.write(f"MIGRAINE_MODE={args.mode}\n")
    print(f"Prepared {args.mode} data in {final}; start with docker compose up --build -d")


if __name__ == "__main__":
    main()
