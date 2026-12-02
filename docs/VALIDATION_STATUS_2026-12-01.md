# Cumulative validation status — 1 December 2026

At the release-staging stage, executable code, tests, ontology, input fixtures, protocol and recorded historical data were preserved. The published tag retains that snapshot. Subsequent topic-based documentation corrections on main do not change experimental findings.

| Stage | Evidence | Status |
|---|---|---|
| rc4 | Original Windows JSON/CSV/XML in data/results/windows_2026-11-30 | Archived timing and formula verification |
| rc5 | Author console | 28 targeted, 53 total tests |
| rc6 | Author console | 29 targeted, 82 total tests; 14 IFC fixtures; private-model summary only |
| rc7 | Author console | 14 targeted, 96 total tests; 72 component cases; 84 required, 0 missed, 1 masked |

The missing original rc5–rc7 XML/JSON/CSV must not be manufactured from logs. Collect the existing original records from the author's Windows folders. The private IFC and its detailed diagnostic remain private. All figures of merit are computational, not independently established regulatory accuracy. Independent assessment was not performed. The source-specific profile, strict units and component-level pathways are separate research implementations.

Do not overwrite historical rc4 timing data or attribute them to rc7. The GitHub release v1.2.0 is published at commit `921c9ee4369e78d003f28f6650c1b505e40a4fd8`. The author supplied https://doi.org/10.5281/zenodo.24709093; external record verification remains pending. Author approval of code/data licensing and citation metadata is required before publication. The manuscript has four authors; the historical software citation has three. These need not be identical, but contributions and software attribution must be confirmed.

## Subsequent verification update ? 2 December 2026

The component-level experiment was reproduced on Windows
with Python 3.11.1, yielding 14/14 targeted tests,
96/96 regression tests, 72/72 IFC mutation cases,
84 required transitions, zero misses and one masked transition.

Original outputs from this new verification run are included
in `data/results/component_validation_2026-12-02/`.

The original November 30 rc7 records and the earlier rc5-rc6
records remain subject to their historical availability
limitations. No historical timing data were replaced.

## Historical rc6 evidence recovery - 2 December 2026

The post-repair Windows console transcript has been recovered
and archived under:

data/results/author_reported_2026-11-30/rc6_corrected_windows_console.txt

All three repaired IFC fixture hashes agree with the archived
console record. The recovered transcript confirms 29/29
targeted tests and 82/82 full regression tests.

The original pre-repair failure transcript remains unavailable.
The recovered console transcript is distinct from original
machine-readable pytest XML and JSON reports.
