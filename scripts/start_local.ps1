# Start ArogyaVaani AI locally without Docker (Ports 8000 & 3000)
$root = Split-Path -Parent $PSScriptRoot
$backend = Join-Path $root "backend"
$frontend = Join-Path $root "frontend"
$standalone = Join-Path $frontend ".next\standalone"

Write-Host "Starting ArogyaVaani AI Backend on http://127.0.0.1:8000 ..."
Start-Process -FilePath "python" -ArgumentList "-m", "uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000" -WorkingDirectory $backend

if (Test-Path (Join-Path $standalone "server.js")) {
    if (-not (Test-Path (Join-Path $standalone "public"))) {
        Copy-Item -Recurse -Force (Join-Path $frontend "public") (Join-Path $standalone "public")
    }
    if (-not (Test-Path (Join-Path $standalone ".next\static"))) {
        New-Item -ItemType Directory -Path (Join-Path $standalone ".next") -Force | Out-Null
        Copy-Item -Recurse -Force (Join-Path $frontend ".next\static") (Join-Path $standalone ".next\static")
    }
    $env:PORT = "3000"
    $env:HOSTNAME = "0.0.0.0"
    $env:BACKEND_URL = "http://127.0.0.1:8000"
    Write-Host "Starting ArogyaVaani AI Frontend on http://localhost:3000 ..."
    Start-Process -FilePath "node" -ArgumentList "server.js" -WorkingDirectory $standalone
} else {
    Write-Host "Standalone build not found; starting Next.js dev server..."
    Start-Process -FilePath "npm" -ArgumentList "run", "dev" -WorkingDirectory $frontend
}

Write-Host "Open http://localhost:3000 in your browser!"
