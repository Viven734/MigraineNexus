# MigraineNexus research snapshot 2026.12-rc1

Prepared on 3 December 2026 for review. Counts refer to records in the frozen exports. This archive includes 26 processed expression matrices across eight projects, 15 differential-expression tables, 105,065 graph nodes and 438,205 directed relation triples. The identifiers file links each triple to one retained PubMed identifier; 64,865 distinct identifiers occur. The processing-corpus denominator needs the original retrieval manifest.

| File | Contents and provenance |
|---|---|
| Expression.zip and Diff.zip | Group matrices and differential analysis results derived by the project from eight public RNA-seq projects, identified in each filename. |
| expression-tables.sql.gz | MariaDB import containing the 15 real differential-expression tables and a gene-symbol lookup derived from the matrices. Use the source archive’s prepare.py archive command to load this dataset locally. |
| Node.zip | Text-mined entity names, types, identifiers and model scores. A node is a computational record. |
| relationship-identifiers.csv | Source entity ID, target entity ID, relation type and PMID. Join endpoints using the node ID. Fetch literature from the linked PubMed record. |
| analysis/ | Quality counts, cohort robustness, candidate and literature checks, resource overlap, donor-level external results and derived figures. |
| evaluation/ | PubMed identifiers, split assignments and a reproducibility manifest for the prospective annotation set. |
| full-site-manifest.json | Checksums and member lists of the four original site downloads. Its Relationship.zip checksum applies to the full site file with evidence text. |

Cohort names are inherited from the original exports. PRJEB67312 used whole blood sampled twice per participant. PRJEB40032 used peripheral blood mononuclear cells; the comparison design includes attack phase and interictal samples. Check the sample manifest and contrasts for each analysis. The third blood project is PRJNA1163973. The remaining five accessions are PRJNA777452, PRJNA433105, PRJNA522868, PRJNA606043 and PRJNA315518.

The site uses BATMAN-TCM compound/target mappings and stores evidence sentences extracted from PubMed abstracts. Obtain third-party records through their respective sources under the applicable terms. This archive omits bulk BATMAN-TCM mappings and abstract sentences. Literature- and ingredient-derived hypotheses require source review.

[PubMed terms](https://www.nlm.nih.gov/databases/download.html) · [BATMAN-TCM 2.0](https://doi.org/10.1093/nar/gkad926) · [PRJEB67312 study](https://doi.org/10.1186/s10194-025-02033-z)
