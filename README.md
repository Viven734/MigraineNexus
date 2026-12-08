# MigraineNexus

MigraineNexus links migraine transcriptomic contrasts, PubMed literature evidence and herb–ingredient mappings. This working release is **2026.12-rc1**, prepared on 3 December 2026. It includes a local web application, research validation workflows and a small synthetic demonstration.

## Run a local copy

Use Python 3.10+ and Docker with Compose V2 on a Linux x86-64 machine. The initial build downloads the pinned application dependencies and the MariaDB and Neo4j images. From the root of an extracted source archive run

```bash
python3 revision/deploy/prepare.py demo
docker compose config --quiet
docker compose up --build -d
docker compose ps
```

Open [the local site](http://localhost:8080). In Gene Expression Analysis choose human and search for B2M. The synthetic demonstration contains one matching compound (101) and one herb. A separate 1010 record tests partial-identifier exclusion. The knowledge graph contains a synthetic directed edge, explicitly marked in its sentence. Download the four ZIPs and compare them against the local site's release manifest. The tutorial describes the full research snapshot separately.

To use the **public research data** in Docker, extract the source ZIP into a fresh directory, verify the data ZIP against SHA256SUMS, then run

```bash
python3 revision/deploy/prepare.py archive --bundle /path/to/MigraineNexus-2026.12-rc1-data.zip
docker compose -p migrainenexus-archive up --build -d
```

This edition loads real expression and differential results, graph nodes and all directed relations with their PMIDs. The hosted full snapshot also carries evidence sentences, gene annotations and third-party ingredient mappings. Follow the PMID for primary evidence in the public archive edition.

For an *author's full local reproduction*, use a separate checkout, fresh Compose project name and the original handover. The preparer checks all four ZIPs, selects only the 20 scientific SQL tables, unpacks the expression files and generates local credentials. A second invocation reuses the existing data in the same mode. An existing project of another mode is preserved. Only one stack can occupy port 8080 at once.

```bash
python3 revision/deploy/prepare.py snapshot --source /absolute/path/to/original-handover
docker compose -p migrainenexus-full up --build -d
```

The original SQL export is private deployment input. The public research archive contains processed expression and differential tables, nodes and edge identifiers. Sites that have obtained the full, permitted input can run the equivalent full local deployment. The full manifest records SHA-256 values and ZIP member names. Use `docker compose down` to stop the local stack while retaining volumes.

## Reproduce the analyses and evaluation

| Component | Entry point |
|---|---|
| Cohort metadata, graph integrity, CID exact matching, rankings, evidence comparison | `revision/analysis/` |
| Double annotation for graph edges, herbs and raw abstracts, with adjudication and scores | `revision/evaluation/README.md` |
| HTTP, content, ZIP integrity and browser monitoring | `revision/monitoring/README.md` |
| Archive provenance and permitted-source routing | `revision/release-data.md` |

Counts in the full snapshot are 105,065 nodes, 438,205 directed typed edges and 64,865 distinct evidence PMIDs. Each exported edge retains one PMID. Matrix columns count samples, which can include repeated measurements from the same individual. The eight projects provide 244 expression sample columns and 15 differential comparisons. To repeat the three-cohort ranking directly from the data ZIP, run the public entry point documented in `revision/analysis/README.md`. This path does not require the hospital SQL dump or the original evidence sentences.

The three human peripheral-blood projects have different specimens and study designs. The PRJEB67312 source study describes whole blood and repeated sampling. [Original study](https://doi.org/10.1186/s10194-025-02033-z)

## Production migration

The original hospital site uses Apache, Django 3.2, MariaDB 10.3 and Neo4j 3.5. Test in staging before switching the public virtual host. Keep the site's existing host aliases and CORS origins via the corresponding settings. Configure `DJANGO_SECRET_KEY`, `MIGRAINE_DB_NAME`, `MIGRAINE_DB_USER`, `MIGRAINE_DB_PASSWORD`, `MIGRAINE_DB_HOST`, `MIGRAINE_DB_PORT`, `MIGRAINE_ALLOWED_HOSTS`, `MIGRAINE_CORS_ORIGINS`, `NEO4J_URI`, `NEO4J_USER` and `NEO4J_PASSWORD` in the service environment. Use newly provisioned or rotated credentials for public deployment. The application reads the four ZIPs from the backend download directory and also supports the handover layout. Preserve its human, mouse and rat matrix directories. TLS certificate provisioning and the seven-day dual-vantage observation take place at the production site. The container stack binds only the local web port.

## Publish a checked release

With the original data present, run `python3 revision/deploy/package_release.py`. The two ZIPs and SHA256SUMS appear in `revision/release/`. The source ZIP contains only allowlisted code, documentation and public site assets. The scientific archive omits verbatim abstract sentences, full third-party mapping tables and authentication data. The journal manuscript and raw annotation packets are author-side materials.

To publish using a GitHub account independently of ChatGPT, run `bash revision/deploy/publish.sh revision/release` from a trusted computer with Git, GitHub CLI and Python installed. The script verifies both files, uses a temporary GitHub CLI configuration, asks you to confirm the returned username and repository, and opens Zenodo to complete the dataset deposit. No token needs to be shared in chat. Put the final GitHub URL and the **published version DOI** into `proj/vue-notus-main/public/release/manifest.json` and rebuild the site. The user interface shows external links once supplied. The template's original MIT license is included in `proj/vue-notus-main/LICENSE.md`; choose distribution terms for author-owned work with the research team.

[GitHub CLI sign-in](https://cli.github.com/manual/gh_auth_login) · [Zenodo upload instructions](https://help.zenodo.org/docs/deposit/create-new-upload/)

See the [independent-account publishing and hospital deployment guide](revision/PUBLISH.md) for copy-ready deposit metadata and the static deployment procedure.
