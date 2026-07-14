# Start JobMatch locally (personal use only)
Set-Location $PSScriptRoot

if (-not (Test-Path ".venv")) {
    python -m venv .venv
}

& .\.venv\Scripts\pip.exe install -q -r requirements.txt

function Test-PortFree([int]$Port) {
    $conn = Get-NetTCPConnection -LocalPort $Port -State Listen -ErrorAction SilentlyContinue
    return -not $conn
}

$port = 8765
while ($port -le 8775) {
    if (Test-PortFree $port) { break }
    $port++
}

if ($port -gt 8775) {
    Write-Host "No free port found between 8765-8775." -ForegroundColor Red
    exit 1
}

if ($port -ne 8765) {
    Write-Host "Port 8765 is in use; using $port instead." -ForegroundColor Yellow
}

Write-Host "Starting JobMatch at http://127.0.0.1:$port" -ForegroundColor Cyan
& .\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port $port --reload