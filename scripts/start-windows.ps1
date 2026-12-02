# Build and start Prelegal in Docker on Windows. Available at http://localhost:8000
$ErrorActionPreference = "Stop"

$Root = Split-Path -Parent $PSScriptRoot
$Image = "prelegal:latest"
$Container = "prelegal"
$Url = "http://localhost:8000"

if (-not (Get-Command docker -ErrorAction SilentlyContinue)) {
    throw "docker is not installed or not on PATH."
}
docker info *> $null
if ($LASTEXITCODE -ne 0) {
    throw "The Docker daemon is not running. Start Docker Desktop and try again."
}

Push-Location $Root
try {
    Write-Host "Building $Image..."
    docker build -t $Image .
    if ($LASTEXITCODE -ne 0) { throw "docker build failed." }

    # Remove any previous container so the new one starts with a fresh database.
    docker rm -f $Container *> $null

    Write-Host "Starting container..."
    docker run -d --name $Container -p 8000:8000 $Image | Out-Null
    if ($LASTEXITCODE -ne 0) { throw "docker run failed (is port 8000 already in use?)." }

    Write-Host -NoNewline "Waiting for the app"
    for ($i = 0; $i -lt 60; $i++) {
        try {
            Invoke-WebRequest -UseBasicParsing "$Url/api/health" -TimeoutSec 2 | Out-Null
            Write-Host ""
            Write-Host "Prelegal is running at $Url"
            exit 0
        } catch {
            Write-Host -NoNewline "."
            Start-Sleep -Seconds 1
        }
    }
    Write-Host ""
    docker logs --tail 50 $Container
    throw "The app did not become healthy within 60 seconds."
} finally {
    Pop-Location
}
