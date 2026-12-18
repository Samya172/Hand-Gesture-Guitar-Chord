$ErrorActionPreference = 'Stop'
Set-Location -LiteralPath $PSScriptRoot

$venvPython = Join-Path $PSScriptRoot '.venv\Scripts\python.exe'
if (-not (Test-Path -LiteralPath $venvPython)) {
    if (-not (Get-Command py -ErrorAction SilentlyContinue)) {
        throw 'Python Launcher (py) was not found. Install Python 3.11 and enable the launcher.'
    }
    py -3.11 -m venv (Join-Path $PSScriptRoot '.venv')
}

$activateScript = Join-Path $PSScriptRoot '.venv\Scripts\Activate.ps1'
. $activateScript
python -m pip install -r (Join-Path $PSScriptRoot 'requirements.txt')

Write-Host 'Setup complete. Start the app with: python app.py'
