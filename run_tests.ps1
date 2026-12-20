# run_tests.ps1 - run the test suite on Windows.
# From the template ha-integration-template: change it there, not in a project.
#
# Home Assistant is Linux-first. On native Windows the test harness needs two small shims
# (tests/_winshims) on PYTHONPATH and the socket fix in tests/conftest.py. On Linux and in CI
# run plain `pytest`.
#
# Once:   py -3.14 -m venv .venv
#         .\.venv\Scripts\python.exe -m pip install -r requirements-test.txt
# Run:    .\run_tests.ps1 [pytest arguments]

$ErrorActionPreference = "Stop"
Set-Location -Path $PSScriptRoot
$python = Join-Path $PSScriptRoot ".venv\Scripts\python.exe"
if (-not (Test-Path $python)) {
    throw "No .venv here. Create it first: py -3.14 -m venv .venv, then pip install -r requirements-test.txt"
}
$env:PYTHONPATH = (Resolve-Path ".\tests\_winshims").Path
& $python -m pytest @args
exit $LASTEXITCODE
