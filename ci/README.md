# Approach A rc4 validation harness

For the complete local Windows instructions, see [`WINDOWS_LOCAL_RUN.md`](WINDOWS_LOCAL_RUN.md).

Quick start from Windows PowerShell at the repository root:

```powershell
py -0p
.\ci\setup_windows.ps1 -PythonExe "C:\full\path\to\Python311\python.exe"
.\.venv\Scripts\Activate.ps1
.\ci\run_pinned_validation.ps1 -SkipInstall
```

The pinned environment is Python 3.11.1, IfcOpenShell 0.9.0.post1, RDFLib 7.6.0, pySHACL 0.40.2, and pytest 9.0.2.

The runner performs the full pytest suite, explicit Rule 13 IFC and MEP checks, the 72-case IFC mutation experiment with SHACL enabled, the two-fixture IFC baseline, the six-point pySHACL graph-size benchmark, the nine-point rule-set sensitivity benchmark, and automated output validation.

Important: the scalability benchmark uses synthetic RDF graphs, not full IFC parsing. The confidential large IFC is not included or tested by this harness. Passing checks demonstrate implementation consistency under the test protocol, not independent regulatory ground truth.
