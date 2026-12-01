# Regulatory source audit and interpretation corrections

## Purpose

The 2021 Iranian National Standard (INSO) PDF supplied for this revision was
checked against the 14 formalized rules in Table 2. This audit is separate from
the 18-IFC and 72-mutation implementation-consistency experiments. It does not
claim independent expert adjudication; that requires qualified expert assessors.

## Source identity and scope

The supplied document identifies itself as *Petroleum Industry — Safety
Requirements for Industrial Stairs, Ladders and Platforms*, INSO, 2021 (1400).
Its preface lists IPS-E-SF-400 (First Edition, July 2014) and ISO 14122-1,
-2, -3, and -4 (2016) among the source documents. Section 1 limits the main
scope to stairs, platforms, and fixed ladders used as infrastructure in oil and
gas structures, machinery, and facilities; it also addresses building/civil/
industrial structures at petroleum installations when their principal function
is to provide access to relevant routes or components.

**Bibliographic caveat:** the supplied PDF leaves the INSO standard-number field
blank and also contains blank approval-session/date fields in the preface. The
citation can identify the title and year, but the formal standard number and
publication/approval record should be checked against the official INSO catalogue
or an issued copy before final submission.

## Rule-by-rule audit

| Rule | Source provision | Source interpretation | Required treatment |
|---|---|---|---|
| 1 | INSO §6-1; ISO 14122-3 §5.1 | 600 ≤ g + 2h ≤ 660 mm | Mandatory numeric check within the applicable profile. |
| 2 | INSO §6-2; ISO 14122-3 §5.2 | Going is 210–310 mm; the source defines going as tread depth minus overlap. | Mandatory numeric check; preserve measurement definition. |
| 3 | INSO §3-14; ISO 14122-1 §3.3/Fig. 3 | A stair is defined by pitch >20° and ≤45°. | Classification/definition gate, not an independent compliance PASS/FAIL rule. |
| 4 | INSO §6-3; ISO 14122-3 §5.3 | Nosing overlap ≥10 mm; the clause also says it is applied consistently at landings/floors. | Mandatory numeric check, with the correct geometric datum. |
| 5 | INSO §7-1-3, Table 3, Fig. 15 | 480 ≤ 2h + g ≤ 800 mm is used in deriving recommended rise/going combinations. Table 3 differentiates private, semi-public, and public stairs and supplies category-specific dimensions. | Advisory design screen only; do not label the broad expression alone PASS/FAIL or a mandatory violation. Review Table 3/Fig. 15 for the relevant use category. |
| 6 | INSO §7-1-2 | At least three risers in a single-flight stair. | Mandatory only for a spiral stair in the Section 7 scope and a single-flight stair. |
| 7 | INSO §7-1-2 | Default maximum is 16 risers in a single-flight stair. | Mandatory default condition, subject to the exception in Rule 8. |
| 8 | INSO §7-1-2 | The maximum may increase to 22 only where an intermediate landing cannot practicably be provided in the space between 16 risers. | Conditional exception; requires explicit, documented feasibility evidence. Rules 7 and 8 are mutually exclusive branches, not two independent maximum checks. |
| 9 | INSO §6-9; ISO 14122-3 §5.9 | A single separate straight flight has maximum climb height 4,000 mm. | Mandatory numeric check; use measured vertical climb or sum of actual risers. A simple h×n calculation assumes uniform rises. |
| 10 | INSO §6-9; ISO 14122-3 §5.9 | In multiple flights, each flight's climb height is ≤3,000 mm and a landing is required before the next flight; landing length must be at least stair width and at least 800 mm. | Current formula captures only the 3,000-mm part. The landing-presence and landing-dimension conditions must be disclosed as not yet formalized or added as a subcheck. |
| 11 | INSO §§8-1-1, 8-1-3; ISO 14122-3 §7.1.3 | A guardrail is required where potential fall height exceeds 500 mm; guardrail height is ≥1,100 mm. | Current height-only formula is partial; presence trigger must be checked before claiming compliance. |
| 12 | INSO §8-2-4; ISO 14122-3 §7.2.1.4 | Stair handrail height is 900–1,000 mm above the relevant stair nosing. | Mandatory numeric check with the stair-nosing datum. |
| 13 | INSO §8-2-4; ISO 14122-3 §7.2.1.4 | Landing handrail height is at least 1,100 mm above the landing walking level. | Mandatory numeric check with the landing-walking-surface datum. |
| 14 | 29 CFR 1926.1052(c)(6) | Handrail height is 30–37 in above the tread, measured in line with the face of the riser at the forward edge. | OSHA construction profile only. Preserve controlling inch limits (762–939.8 mm if converted exactly); if the top edge of a stairrail system also serves as a handrail, use §(c)(7), 36–37 in, not §(c)(6). |

## Important implementation finding: Rules 5–8 in the mutation fixture

The current 72-case protocol includes cases M021–M040 for Rules 5–8. The
controlled IFC fixture contains an `IfcStair` and `IfcStairFlight` whose
`PredefinedType` fields are unset (`$`). Therefore, the fixture does not establish
that the stair is spiral. The protocol also does not encode whether an
intermediate landing at the 16-riser interval is practicable. These cases verify
that the code paths respond to the programmed numeric thresholds; they do not
validate the source-specific applicability of Rules 5–8.

The previous 72-case results should be retained as historical formula-level
implementation tests, but not described as independent regulatory validation.
A new context-aware validation set is needed for spiral-stair classification,
single-flight scope, and the conditional 16/22-riser exception.

## Proposed source-aware status semantics

- `PASS` / `FAIL`: only after the governing profile, target type, applicability,
  required inputs, and measurement datum have been established.
- `NOT_APPLICABLE`: the selected profile or component context excludes the rule.
- `INSUFFICIENT_INFORMATION`: required context or evidence is missing/ambiguous.
- `ADVISORY_REVIEW_REQUIRED`: used for Rule 5; never recoded as legal PASS/FAIL.
- `CLASSIFIED_AS_STAIR` / `OUTSIDE_DEFINED_STAIR_PITCH`: used for Rule 3 as a
  definition/classifier, not as a compliance result.

## Independent expert validation protocol

Two qualified expert assessors should independently assess a blinded subset before
seeing software outputs. At least one expert assessor should have industrial/petroleum
stair design experience and one should have regulatory/code-compliance
experience. Each should record (1) source clause and edition, (2) whether the
profile applies, (3) target component classification, (4) measurement datum and
unit, (5) normative force, (6) correct threshold/exception, and (7) expected
result. Disagreements should be adjudicated and retained in a decision log.

Report inter-assessor agreement before adjudication and software-versus-adjudicated
agreement after adjudication. Keep `NOT_APPLICABLE` separate from
`INSUFFICIENT_INFORMATION`; do not calculate accuracy for Rule 5 as if it were a
mandatory binary rule. Do not populate expert outcomes until actual expert assessors
have completed the assessment.
