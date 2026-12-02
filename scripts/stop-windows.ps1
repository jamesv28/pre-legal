# Stop and remove the Prelegal container on Windows.
$ErrorActionPreference = "Stop"

$Container = "prelegal"

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "docker is not installed or not on PATH."
}

$names = docker ps -a --format "{{.Names}}"
if ($names -contains $Container) {
    docker rm -f $Container | Out-Null
    Write-Host "Prelegal stopped."
} else {
    Write-Host "Prelegal is not running."
}
