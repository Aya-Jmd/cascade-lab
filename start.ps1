param([switch]$Replay, [int]$Port = 5173)
$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot
$python = Join-Path $PSScriptRoot '.venv/Scripts/python.exe'
if (-not (Test-Path -LiteralPath $python)) {
    python -m venv .venv
    if ($LASTEXITCODE -ne 0) { throw 'Python 3.11+ is required' }
    & $python -m pip install -r requirements.txt
    if ($LASTEXITCODE -ne 0) { throw 'Dependency installation failed' }
}
$launchArgs = @('-m', 'cascade.cli', 'web', '--port', $Port)
if ($Replay) { $launchArgs += '--replay' }
Write-Host "Open http://127.0.0.1:$Port"
& $python @launchArgs
