# v1.2.0 - Research reproducibility package

Published on GitHub on 1 December 2026 from the merged rc7 snapshot (`25da68575862223c8bbf56388d4e04fbd73c2613`). Only documentation, citation version metadata and the SHA-256 manifest change relative to that snapshot; source, tests, ontology, fixtures and recorded results remain byte-identical.

## Main contributions

- Ontology-declared dependencies and rule-component selection for the 14 active semantic rules.
- Structural and compound RDF graph-change experiments: 186 required changes in 15 compound runs, with zero missed changes and 99.18% aggregate candidate reduction.
- Preserved rc4 Windows scalability records: at 2,000 flights, median full/selective validation-stage ratios of 2.94x (SPARQL) and 28.92x (SHACL).
- Separate regulatory-profile and strict IFC-unit diagnostic implementations, including 14 synthetic unit fixtures and an anonymized private-model summary.
- Component-level reconstruction: author-reported 96 passing tests and 84 required transitions in 72 controlled IFC mutations, zero misses, 72/72 SPARQL and SHACL reconstruction agreement, and one masked M050 transition.

## Scope and evidence

The timings are historical rc4 results, not new rc7 measurements. The original rc4 Windows records are included. The rc5-rc7 summaries are author-reported, and not all original output files are archived. No fresh GitHub Actions validation is claimed. Candidate reduction is not runtime speedup. The experiments establish bounded computational consistency, not independent regulatory accuracy. The profile, unit and component-report paths remain separate research implementations. The confidential IFC and its detailed diagnostic are excluded.

## Citation and archival status

The existing software creators and licenses are retained; confirm contributor attribution and licensing before publication. Software and ontology are MIT; synthetic data and documentation use CC BY 4.0 as detailed in LICENSES.md. The earlier v1.0.0 and v1.1.0 release records remain unchanged. The published v1.2.0 tag points to commit `921c9ee4369e78d003f28f6650c1b505e40a4fd8`. The author supplied the version-specific DOI https://doi.org/10.5281/zenodo.24709093; independent retrieval of its metadata and verification of deposited files remain pending. Post-release documentation updates on main do not alter the published tag or deposited archive. Historical development notes describe their respective snapshots, not the current release status.

**Initial-submission context:** Historical development candidates and internal manuscript-preparation notes are not evidence of editorial or journal peer review. Current documentation uses topic-based filenames. The published tag and archived source snapshot retain historical filenames for provenance; the archive has not been rewritten.
