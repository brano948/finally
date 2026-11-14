# Build (if needed) and run the FinAlly container. Flags: -Build, -Open
param([switch]$Build, [switch]$Open)
$ErrorActionPreference = 'Stop'
Set-Location (Split-Path $PSScriptRoot -Parent)
$port = if ($env:APP_PORT) { $env:APP_PORT } else { 8000 }

$engine = if (Get-Command docker -ErrorAction SilentlyContinue) { 'docker' } else { 'podman' }

if ($Build -or -not (& $engine images -q finally)) {
    & $engine build -t finally .
    if ($LASTEXITCODE) { exit $LASTEXITCODE }
}

& $engine rm -f finally *> $null
& $engine run -d --name finally -v finally-data:/app/db -p "127.0.0.1:${port}:8000" --env-file .env finally | Out-Null
if ($LASTEXITCODE) { exit $LASTEXITCODE }

Write-Host "FinAlly is running at http://127.0.0.1:$port"
if ($Open) { Start-Process "http://127.0.0.1:$port" }
