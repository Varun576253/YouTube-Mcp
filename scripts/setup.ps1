param(
    [string]$Python = "python",
    [string]$Wheelhouse = ""
)

$ErrorActionPreference = "Stop"
$projectRoot = Split-Path -Parent $PSScriptRoot
Push-Location -LiteralPath $projectRoot
try {
    & $Python -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)"
    if ($LASTEXITCODE -ne 0) { throw "Python 3.12 or newer is required." }
    $venvPython = Join-Path $projectRoot ".venv\Scripts\python.exe"
    if (-not (Test-Path -LiteralPath $venvPython)) {
        & $Python -m venv .venv
        if ($LASTEXITCODE -ne 0) { throw "Could not create the project virtual environment." }
    }
    & $venvPython -c "import sys; raise SystemExit(0 if sys.version_info >= (3, 12) else 1)"
    if ($LASTEXITCODE -ne 0) { throw "The existing .venv needs Python 3.12 or newer. Preserve it and select a compatible environment." }
    $installArgs = @("-m", "pip", "install", "-r", "requirements.lock")
    if ($Wheelhouse) {
        $wheelPath = (Resolve-Path -LiteralPath $Wheelhouse).Path
        $installArgs += @("--no-index", "--find-links", $wheelPath)
    }
    & $venvPython @installArgs
    if ($LASTEXITCODE -ne 0) {
        throw "Dependency installation failed. Check network access or supply a complete -Wheelhouse. The lockfile was not changed."
    }
    & $venvPython -m pip install --no-deps --no-build-isolation -e .
    if ($LASTEXITCODE -ne 0) { throw "Editable package installation failed." }
    & $venvPython scripts/configure_client.py
    if ($LASTEXITCODE -ne 0) { throw "Client configuration generation failed." }
    Write-Host "Setup complete. Run .\.venv\Scripts\python.exe scripts/local_check.py"
} finally {
    Pop-Location
}
