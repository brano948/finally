# Build (if needed) and run FinAlly. Flags: -Build (force rebuild), -Open (open browser).
param([switch]$Build, [switch]$Open)
Set-Location (Join-Path $PSScriptRoot "..")

if (-not (Test-Path .env)) { Write-Host "Missing .env: copy .env.example to .env first"; exit 1 }

podman image exists finally
if ($Build -or $LASTEXITCODE -ne 0) {
  podman build -t finally .
  if ($LASTEXITCODE -ne 0) { exit 1 }
}

podman rm -f finally *> $null
podman run -d --name finally -p 127.0.0.1:8000:8000 -v finally-data:/app/db --env-file .env finally | Out-Null
if ($LASTEXITCODE -ne 0) { exit 1 }
Write-Host "FinAlly is running at http://localhost:8000"
if ($Open) { Start-Process "http://localhost:8000" }
