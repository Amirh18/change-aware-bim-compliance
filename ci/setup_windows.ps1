[CmdletBinding()]
param(
    [Parameter(Mandatory = $true)]
    [string]$PythonExe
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

if (-not (Test-Path -LiteralPath $PythonExe -PathType Leaf)) {
    throw "Python executable not found: $PythonExe. Supply the full path reported by 'py -0p'."
}

$DetectedVersion = (& $PythonExe -c "import sys; print('.'.join(map(str, sys.version_info[:3])))").Trim()
if ($LASTEXITCODE -ne 0) {
    throw "Could not execute the selected Python interpreter: $PythonExe"
}
if ($DetectedVersion -ne '3.11.1') {
    throw "This reproducibility package is pinned to Python 3.11.1; selected interpreter is $DetectedVersion."
}

$VenvPython = Join-Path $RepoRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $VenvPython -PathType Leaf)) {
    Invoke-Checked 'Create isolated .venv with Python 3.11.1' { & $PythonExe -m venv .venv }
} else {
    Write-Host 'Existing .venv detected; it will be reused and its pinned packages reconciled.' -ForegroundColor Yellow
}

Invoke-Checked 'Install pinned project and test dependencies' { & $VenvPython -m pip install --disable-pip-version-check -r requirements-test.txt }
Invoke-Checked 'Check dependency consistency' { & $VenvPython -m pip check }
Invoke-Checked 'Verify exact interpreter and package versions' {
    & $VenvPython -c "import sys; from importlib.metadata import version; import ifcopenshell, rdflib, pyshacl; print('Python', sys.version); print('IfcOpenShell', version('ifcopenshell')); print('RDFLib', version('rdflib')); print('pySHACL', version('pyshacl')); print('pytest', version('pytest')); assert sys.version_info[:3] == (3,11,1); assert version('ifcopenshell') == '0.9.0.post1'; assert version('rdflib') == '7.6.0'; assert version('pyshacl') == '0.40.2'; assert version('pytest') == '9.0.2'"
}

Write-Host "`nEnvironment is ready." -ForegroundColor Green
Write-Host "Next commands:" -ForegroundColor Green
Write-Host "  .\.venv\Scripts\Activate.ps1"
Write-Host "  .\ci\run_pinned_validation.ps1"
Write-Host "The setup script does not run or modify the validation experiments."
