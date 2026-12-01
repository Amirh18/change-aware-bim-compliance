[CmdletBinding()]
param(
    [switch]$SkipInstall
)

$ErrorActionPreference = 'Stop'
$ProgressPreference = 'SilentlyContinue'
$RepoRoot = Split-Path -Parent $PSScriptRoot
Set-Location -LiteralPath $RepoRoot

function Invoke-Checked {
    param([string]$Label, [scriptblock]$Command)
    Write-Host "`n===== $Label =====" -ForegroundColor Cyan
    & $Command
    if ($LASTEXITCODE -ne 0) {
        throw "$Label failed with exit code $LASTEXITCODE"
    }
}

New-Item -ItemType Directory -Force -Path artifacts | Out-Null

if (-not $SkipInstall) {
    Invoke-Checked 'Install pinned research/test dependencies' { python -m pip install --disable-pip-version-check -r requirements-test.txt }
} else {
    Write-Host 'Skipping dependency installation as requested.' -ForegroundColor Yellow
}

Invoke-Checked 'Check dependency consistency' { python -m pip check }
Invoke-Checked 'Verify pinned dependency versions' { python -c "import sys,ifcopenshell,rdflib,pyshacl; from importlib.metadata import version; print(sys.version); print('ifcopenshell',version('ifcopenshell')); print('rdflib',version('rdflib')); print('pyshacl',version('pyshacl')); print('pytest',version('pytest')); assert sys.version_info[:3] == (3,11,1); assert version('ifcopenshell') == '0.9.0.post1'; assert version('rdflib') == '7.6.0'; assert version('pyshacl') == '0.40.2'; assert version('pytest') == '9.0.2' }
Invoke-Checked 'Full pytest collection and regression suite' { python -m pytest -q --junitxml artifacts/pytest-results.xml }
Invoke-Checked 'Explicit Rule 13 IFC mutation regression' { python tests/test_rule13_ifc_mutations.py }
Invoke-Checked 'Explicit illustrative MEP regression' { python tests/test_mep_illustrative.py }
Invoke-Checked 'Full 72-case IFC/SPARQL/SHACL outcome regression' { python src/run_mutation_study.py --limit 72 --timing-repetitions 1 --out artifacts/full_ifc_shacl_72case.json }
Invoke-Checked 'Two-fixture full IFC/SPARQL/SHACL baseline' { python src/run_ifc_baseline.py --models data/fixtures/stair_mep_mutation_base.ifc data/fixtures/stair_mep_illustrative_pass.ifc --out artifacts/full_ifc_shacl_baseline.json }
Invoke-Checked 'pySHACL graph-size scalability benchmark (6 points)' { python src/run_scalability_study.py --flights 49 100 250 500 1000 2000 --rule-counts 14 --repetitions 3 --engine both --out artifacts/scalability_shacl_graph_size.json --csv artifacts/scalability_shacl_graph_size.csv }
Invoke-Checked 'pySHACL rule-set sensitivity benchmark (9 points)' { python src/run_scalability_study.py --flights 49 500 2000 --rule-counts 4 8 14 --repetitions 3 --engine both --out artifacts/scalability_shacl_rule_sensitivity.json --csv artifacts/scalability_shacl_rule_sensitivity.csv }
Invoke-Checked 'Validate all recorded outputs and parity gates' { python ci/validate_rc4_outputs.py --scale artifacts/scalability_shacl_graph_size.json --rule-sensitivity artifacts/scalability_shacl_rule_sensitivity.json --mutation-72 artifacts/full_ifc_shacl_72case.json --baseline artifacts/full_ifc_shacl_baseline.json }

Write-Host "`nALL VALIDATION STEPS COMPLETED. See the artifacts folder." -ForegroundColor Green
