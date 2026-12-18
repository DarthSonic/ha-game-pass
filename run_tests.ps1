# Runs the test suite on Windows. Linux and CI run plain `python -m pytest`.
# The shims stand in for fcntl and resource, which Home Assistant imports but tests never use.
$env:PYTHONPATH = (Resolve-Path ".\tests\_winshims").Path
& ".\.venv\Scripts\python.exe" -m pytest @args
