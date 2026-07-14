# Load the JobMatch browser extension in Chrome or Edge (one-time setup)
Set-Location $PSScriptRoot

& .\.venv\Scripts\python.exe .\browser-extension\make_icons.py

$extPath = Join-Path $PSScriptRoot "browser-extension"
Write-Host ""
Write-Host "JobMatch browser extension is ready at:" -ForegroundColor Cyan
Write-Host "  $extPath" -ForegroundColor White
Write-Host ""
Write-Host "Install in Chrome or Edge:" -ForegroundColor Yellow
Write-Host "  1. Open chrome://extensions  (or edge://extensions)"
Write-Host "  2. Enable Developer mode"
Write-Host "  3. Click 'Load unpacked'"
Write-Host "  4. Select the browser-extension folder above"
Write-Host ""
Write-Host "Then browse LinkedIn Jobs or TheLadders — click 'Apply via JobMatch'." -ForegroundColor Green
Write-Host "JobMatch must be running (.\run.ps1) before you click the button." -ForegroundColor Green