# Local Windows validation — Approach A v1.2.0-rc4

This guide runs the reproducibility package locally on Windows. It does not use GitHub Actions and does not change any remote repository branch.

## Scope and important boundaries

The workflow runs:

1. The complete pytest regression suite, including dependency-selection, dependency-coverage, compound-change, Rule 13, MEP, regulatory-applicability, and scalability unit tests.
2. The explicit Rule 13 IFC mutation and illustrative MEP regression scripts.
3. All 72 synthetic IFC mutation cases with SHACL enabled.
4. Full procedural, direct-SPARQL, and SHACL checks on the two distributed synthetic IFC fixtures.
5. A six-point graph-size pySHACL benchmark (49, 100, 250, 500, 1,000, and 2,000 stair flights; 14 rules).
6. A nine-point rule-count sensitivity benchmark (49, 500, and 2,000 flights; 4, 8, and 14 rules).
7. Automated checks of SHACL/SPARQL parity, selective/full SHACL agreement on selected rule-instance pairs, dependency-selector coverage, and complete 72-case execution.

The scalability study uses synthetic RDF graphs. It is not an IFC parser benchmark and does not represent independent building projects or regulatory ground truth. The two-fixture baseline and 72-case mutation experiment use the public synthetic IFC fixtures. The confidential 57.9 MB client IFC is not included and is not uploaded or processed by this workflow.

## 1. Extract the package

Extract the ZIP to a short local path, for example:

`C:\Research\ApproachA_RC4`

Open Windows PowerShell in the extracted project folder. The folder you open must contain `README.md`, `requirements.txt`, `src`, `tests`, and `ci`.

## 2. Locate Python 3.11.1 (64-bit)

Run:

```powershell
py -0p
```

Find the full path for **Python 3.11.1, 64-bit**. The package intentionally checks this exact interpreter version because the recorded research environment specifies Python 3.11.1. Do not substitute another Python patch version for the final reproducibility run without recording that deviation.

If Python 3.11.1 is not installed, install the 64-bit CPython 3.11.1 interpreter first. If several Python versions are installed, use the full executable path rather than relying on whichever `python` happens to be first on PATH.

## 3. Create the virtual environment and install pinned packages

From the repository root, run the following command, replacing the example path with the exact path shown by `py -0p`:

```powershell
.\ci\setup_windows.ps1 -PythonExe "C:\Users\YOUR_USER\AppData\Local\Programs\Python\Python311\python.exe"
```

The setup script creates `.venv` and installs the pinned versions:

- Python 3.11.1
- IfcOpenShell 0.9.0.post1
- RDFLib 7.6.0
- pySHACL 0.40.2
- pytest 9.0.2

An internet connection is needed for the first package installation. The setup script does not modify source files or run experiments.

## 4. Activate the environment

```powershell
.\.venv\Scripts\Activate.ps1
python --version
```

The version command must display `Python 3.11.1`.

If PowerShell blocks activation scripts, allow it only for the current PowerShell process:

```powershell
Set-ExecutionPolicy -Scope Process -ExecutionPolicy Bypass -Force
.\.venv\Scripts\Activate.ps1
```

This does not change the machine-wide execution policy.

## 5. Run a short smoke test first (recommended)

Create the output folder and test the 72-case runner on two cases, then test pySHACL on the smallest graph/rule combination:

```powershell
New-Item -ItemType Directory -Force artifacts | Out-Null
python src/run_mutation_study.py --limit 2 --timing-repetitions 1 --out artifacts/smoke_ifc_shacl_2cases.json
python src/run_scalability_study.py --flights 49 --rule-counts 4 --repetitions 1 --engine both --out artifacts/smoke_pyshacl.json --csv artifacts/smoke_pyshacl.csv
```

The smoke test should finish without an import error. In `smoke_pyshacl.json`, check that `environment.effective_engine` is `both`, `environment.pyshacl` is `0.40.2`, and the result includes a `shacl` object. If the benchmark says it fell back to SPARQL-only mode, do not proceed to the full run; resolve the pySHACL installation first.

## 6. Run the complete validation

From the activated environment and repository root:

```powershell
.\ci\run_pinned_validation.ps1 -SkipInstall
```

`-SkipInstall` avoids reinstalling packages because Step 3 already installed them. If you prefer the runner to reconcile packages again, omit `-SkipInstall`:

```powershell
.\ci\run_pinned_validation.ps1
```

The full benchmark includes 2,000-flight synthetic graphs and repeated full/selective SHACL validation. It may take a substantial amount of time. Keep the computer connected to power and do not close the PowerShell window while the run is active. The script stops at the first failed stage and prints its name.

## 7. Review the outputs

All outputs are written to `artifacts`:

| File | Contents |
|---|---|
| `pytest-results.xml` | Complete pytest report |
| `full_ifc_shacl_72case.json` and `.csv` | 72-case IFC mutation results with SHACL comparisons |
| `full_ifc_shacl_baseline.json` | Procedural/SPARQL/SHACL baseline on both public IFC fixtures |
| `scalability_shacl_graph_size.json` and `.csv` | Six graph-size benchmark points |
| `scalability_shacl_rule_sensitivity.json` and `.csv` | Nine graph-size/rule-count benchmark points |

The last stage runs `ci/validate_rc4_outputs.py`. A successful run ends with `ALL RC4 VALIDATION GATES PASSED` and `ALL VALIDATION STEPS COMPLETED`.

## 8. Package the results for review

From the repository root, run:

```powershell
Compress-Archive -Path .\artifacts\* -DestinationPath .\approach-a-rc4-validation-results.zip -Force
```

Send `approach-a-rc4-validation-results.zip` for review. It contains the result evidence, not the virtual environment or the complete source tree.

## Optional: run the full IFC baseline on another local IFC

If you have authorization to use another IFC locally, the baseline runner can evaluate it without modifying the source IFC:

```powershell
python src/run_ifc_baseline.py --models "D:\SecureProject\model.ifc" --out artifacts\additional_ifc_baseline.json
```

This produces a procedural/SPARQL/SHACL diagnostic. It is not the paired saved-edit selective-vs-full benchmark, and the IFC must remain on your local machine if it is confidential. Do not put confidential IFCs or derived private project data into the results ZIP.

## Troubleshooting

- **`python` is not recognized:** activate `.venv` and confirm `python --version`.
- **Python version assertion fails:** the active interpreter is not exactly 3.11.1; recreate `.venv` using the full path to the correct 64-bit interpreter.
- **IfcOpenShell wheel cannot be installed:** verify that the interpreter is 64-bit CPython 3.11.1 and that pip can reach the package index.
- **pySHACL missing or `effective_engine` is `sparql`:** rerun the setup script, check `python -m pip show pyshacl`, and repeat the smoke benchmark.
- **PowerShell says scripts are disabled:** use the process-scoped execution-policy command in Step 4.
- **A test fails:** preserve the full console output and the `artifacts` directory. Do not edit expected values merely to make the test pass.

## Interpretation note

Passing this suite demonstrates reproducibility and internal consistency for the included software, ontology, synthetic IFC fixtures, and test protocol. It does not independently validate the regulatory interpretation of the rules, prove coverage of all possible BIM changes, or reproduce the confidential large-IFC case study. The scalability timing boundary excludes IFC parsing and RDF graph construction; report that boundary explicitly in any manuscript table or text.
