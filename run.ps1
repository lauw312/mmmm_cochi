$ErrorActionPreference = "Stop"

Set-Location $PSScriptRoot

if (-not (Test-Path ".venv\Scripts\python.exe")) {
    python -m venv .venv
}

& ".venv\Scripts\python.exe" -c "import PIL, PyInstaller" 2>$null
if ($LASTEXITCODE -ne 0) {
    & ".venv\Scripts\python.exe" -m pip install -r "tamagotchi\requirements.txt"
}

& ".venv\Scripts\python.exe" -m tamagotchi.main
