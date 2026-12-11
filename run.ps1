$ErrorActionPreference = "Stop"
Set-Location $PSScriptRoot

if (-not (Test-Path "backend\.venv")) {
    py -m venv backend\.venv
    backend\.venv\Scripts\pip.exe install -r backend\requirements.txt
}
if (-not (Test-Path "frontend\node_modules")) {
    Push-Location frontend; npm install; Pop-Location
}
Push-Location frontend; npm run build; Pop-Location
Set-Location backend
Write-Host "Dashboard running at http://127.0.0.1:8000"
.\.venv\Scripts\uvicorn.exe app.main:app --host 127.0.0.1 --port 8000
