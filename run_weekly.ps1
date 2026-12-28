# Run one weekly analysis with the project's virtual environment.
$ErrorActionPreference = "Stop"
$root = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $root

$py = Join-Path $root ".venv\Scripts\python.exe"
if (-not (Test-Path $py)) {
    Write-Error "Virtual environment not found. Run: python -m venv .venv ; .\.venv\Scripts\pip install -r requirements.txt"
    exit 1
}

& $py -m src.main @args
$code = $LASTEXITCODE
if ($code -ne 0) { exit $code }
& $py -m src.deploy_after_run
exit $LASTEXITCODE
