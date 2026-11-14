# Stop and remove the FinAlly container; the finally-data volume is kept.
$engine = if (Get-Command docker -ErrorAction SilentlyContinue) { 'docker' } else { 'podman' }
& $engine rm -f finally *> $null
Write-Host "FinAlly stopped (volume finally-data kept)"
