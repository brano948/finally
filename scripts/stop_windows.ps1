# Stop and remove the container; the finally-data volume is kept.
podman rm -f finally *> $null
Write-Host "FinAlly stopped (data volume kept)"
