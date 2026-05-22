Set-Location $PSScriptRoot\..

Write-Host "Starting postgres and redis..."
docker compose up -d postgres redis

Write-Host "Waiting for services..."
Start-Sleep -Seconds 8

Write-Host "Building test image..."
docker compose --profile test build test

Write-Host "Running tests..."
docker compose --profile test run --rm test
