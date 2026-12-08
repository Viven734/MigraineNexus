"""Build separate source and archival research data ZIPs using positive file lists."""
import argparse
import csv
import hashlib
import gzip
import re
from pathlib import Path
import tempfile
from zipfile import ZIP_DEFLATED, ZIP_STORED, ZipFile, ZipInfo

ROOT = Path(__file__).resolve().parents[2]
PREFIX = "MigraineNexus"
VERSION = "2026.12-rc1"
VUE = "proj/vue-notus-main/"
ASSETS = {".png", ".jpg", ".jpeg", ".gif", ".svg", ".css", ".woff", ".woff2", ".ttf", ".ico", ".webp"}
ACTIVE_VIEWS = {"Index", "Download", "Tutorial", "tcgapas", "neo4j"}


def source_paths():
    patterns = [
        "README.md", "revision/PUBLISH.md", "revision/release-data.md", ".gitignore", ".dockerignore", "compose.yaml",
        "proj/migraine/manage.py", "proj/migraine/migraine/*.py",
        "proj/migraine/backend/*.py", "proj/migraine/backend/migrations/*.py", "proj/migraine/backend/templates/*.html",
        VUE+"package*.json", VUE+"*config.js", VUE+"LICENSE.md",
        VUE+"scripts/*.js", VUE+"public/release/manifest.json", VUE+"public/index.html",
        VUE+"public/*.png", VUE+"public/*.ico",
        "revision/deploy/*.py", "revision/deploy/*.sh", "revision/deploy/*.Dockerfile",
        "revision/deploy/requirements.txt", "revision/deploy/nginx.conf", "revision/deploy/demo-schema.sql",
        "revision/monitoring/*.py", "revision/monitoring/README.md",
        "revision/analysis/*.py", "revision/analysis/*.md", "revision/analysis/*.tsv",
        "revision/analysis/*hashes.json", "revision/analysis/*.tsv.gz", "revision/analysis/requirements.txt",
        "revision/evaluation/*.py", "revision/evaluation/README.md", "revision/evaluation/PROSPECTIVE.md",
        "revision/evaluation/prospective_metadata/pmid_frame.csv",
        "revision/evaluation/prospective_metadata/release_manifest.json",
    ]
    paths = {p for pattern in patterns for p in ROOT.glob(pattern) if p.is_file()}
    frontend = ROOT / VUE / "src"
    for f in frontend.rglob("*"):
        if not f.is_file():
            continue
        parts = f.relative_to(frontend).parts
        if (parts[0] == "assets" and f.suffix.lower() in ASSETS
                or parts[0] == "views" and f.suffix == ".vue" and (len(parts) == 3 or f.stem in ACTIVE_VIEWS)
                or parts[0] in {"components", "layouts"} and f.suffix in {".vue", ".js"}
                or parts in {("App.vue",), ("main.js",)}):
            paths.add(f)
    return sorted(paths)


def write_file(z, name, path, stored=False):
    meta = ZipInfo(str(name), date_time=(2026, 12, 3, 0, 0, 0))
    meta.compress_type = ZIP_STORED if stored else ZIP_DEFLATED
    meta.external_attr = (0o100755 if path.suffix == ".sh" else 0o100644) << 16
    with z.open(meta, "w") as out, path.open("rb") as inp:
        while block := inp.read(1024 * 1024):
            out.write(block)


def relational_archive(destination):
    """Keep original differential rows and add a minimal gene-symbol lookup."""
    contrasts = {p.stem for p in (ROOT / "proj/migraine/diff").glob("*.txt")}
    if len(contrasts) != 15:
        raise ValueError("Unexpected number of contrast files for this release")
    with destination.open("wb") as raw, gzip.GzipFile(fileobj=raw, mode="wb", mtime=0) as sql:
        sql.write(b"SET NAMES utf8mb4;\n")
        sql.write((ROOT / "revision/deploy/demo-schema.sql").read_bytes())
        observed = set()
        with (ROOT / "migraine.sql").open("rb") as lines:
            for line in lines:
                m = re.match(rb"INSERT INTO `([A-Za-z0-9_]+)` VALUES ", line)
                if m and m[1].decode() in contrasts:
                    if not line.rstrip().endswith(b";"):
                        raise ValueError("Unsupported multiline scientific insert")
                    observed.add(m[1].decode())
                    sql.write(line)
        if observed != contrasts:
            raise ValueError("Missing contrast rows")
        genes = {"human": set(), "mouse": set(), "rat": set()}
        for table in sorted(contrasts):
            species = table.split("_")[1]
            group = genes["human" if species == "homo" else species]
            with (ROOT / "proj/migraine/diff" / (table + ".txt")).open(newline="") as f:
                group.update(row["GeneSymbol"] for row in csv.DictReader(f, delimiter="\t") if row["GeneSymbol"] not in ("", "NA"))
        for species, symbols in genes.items():
            for gene in sorted(symbols):
                hex_value = gene.encode("utf8").hex()
                sql.write(f"INSERT INTO {species}_gene (Gene) VALUES (CONVERT(0x{hex_value} USING utf8mb4)) ON DUPLICATE KEY UPDATE Gene=Gene;\n".encode())


def main():
    p = argparse.ArgumentParser(description=__doc__)
    p.add_argument("--out", type=Path, default=ROOT / "revision/release")
    a = p.parse_args()
    a.out.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=a.out) as tmp:
        work = Path(tmp)
        src = work / f"{PREFIX}-{VERSION}-source.zip"
        with ZipFile(src, "w") as z:
            for f in source_paths():
                write_file(z, Path(PREFIX) / f.relative_to(ROOT), f)
        data = work / f"{PREFIX}-{VERSION}-data.zip"
        with ZipFile(data, "w") as z:
            for name in ("Diff", "Expression", "Node"):
                f = ROOT / "proj/migraine" / (name + ".zip")
                write_file(z, f.name, f, stored=True)
            sql = work / "expression-tables.sql.gz"
            relational_archive(sql)
            write_file(z, sql.name, sql, stored=True)
            edges = work / "relationship-identifiers.csv"
            with (ROOT / "relationships.csv").open(newline="", encoding="utf-8-sig") as f, edges.open("w", newline="") as out:
                reader, writer = csv.DictReader(f), csv.writer(out)
                keep = (":START_ID", ":END_ID", "type:TYPE", "pmid")
                writer.writerow(keep)
                for row in reader:
                    writer.writerow([row[k] for k in keep])
            write_file(z, edges.name, edges)
            result_dir = ROOT / "revision/results/analysis"
            supplements = (
                "summary.json", "graph_integrity.tsv", "graph_types.tsv", "source_counts.pdf",
                "cohort_inventory.tsv", "cohort_pairwise.tsv", "cohort_robustness.pdf",
                "exploratory_leave_one_out.tsv", "gene_rank_sensitivity.tsv.gz", "case_filter_counts.tsv",
                "case_cohort_statistics.tsv", "case_literature.tsv", "case_downranking_example.tsv",
                "legacy_significance_audit.tsv", "cid_audit.tsv", "resource_overlap.tsv",
                "publication_bias.json", "publication_concentration.tsv", "external_summary.tsv",
                "external_donor_qc.tsv", "external_anchor_genes.tsv", "herb_ingredient_examples.tsv",
                "public_sql_restore.tsv",
            )
            for name in supplements:
                write_file(z, "analysis/" + name, result_dir / name)
            prospective = ROOT / "revision/evaluation/prospective_metadata"
            for name in ("pmid_frame.csv", "release_manifest.json"):
                write_file(z, "evaluation/" + name, prospective / name)
            write_file(z, "README.md", ROOT / "revision/release-data.md")
            write_file(z, "full-site-manifest.json", ROOT / VUE / "public/release/manifest.json")
        hashes = []
        for f in (src, data):
            with ZipFile(f) as z:
                if z.testzip():
                    raise ValueError(f"Corrupt ZIP: {f.name}")
            with f.open("rb") as inp:
                digest = hashlib.sha256()
                for block in iter(lambda: inp.read(1024 * 1024), b""):
                    digest.update(block)
            hashes.append(f"{digest.hexdigest()}  {f.name}\n")
        web_dist = a.out / f"{PREFIX}-{VERSION}-web-dist.zip"
        if web_dist.is_file():
            with ZipFile(web_dist) as z:
                if "index.html" not in z.namelist() or z.testzip():
                    raise ValueError("Invalid compiled web distribution")
            hashes.append(f"{hashlib.sha256(web_dist.read_bytes()).hexdigest()}  {web_dist.name}\n")
        sums = work / "SHA256SUMS"
        sums.write_text("".join(hashes))
        for f in (src, data, sums):
            f.replace(a.out / f.name)
        print("".join(hashes), end="")


if __name__ == "__main__":
    main()
