$ErrorActionPreference = "Stop"

$project = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $project
$buildEnv = Join-Path $project "work\LocalPilotBuildEnv"
$buildPython = Join-Path $buildEnv "Scripts\python.exe"

if (-not (Test-Path -LiteralPath $buildPython)) {
    python -m venv $buildEnv
    if ($LASTEXITCODE -ne 0) { throw "Could not prepare the temporary build environment." }
}

$savedErrorActionPreference = $ErrorActionPreference
$ErrorActionPreference = "Continue"
& $buildPython -c "import PyInstaller" 2>$null
$pyInstallerCheck = $LASTEXITCODE
$ErrorActionPreference = $savedErrorActionPreference
if ($pyInstallerCheck -ne 0) {
    Write-Host "Installing the Windows packaging tool..."
    & $buildPython -m pip install --upgrade pyinstaller
    if ($LASTEXITCODE -ne 0) { throw "PyInstaller could not be installed. Check your internet connection and Python installation." }
}

Write-Host "Building LocalPilotDemo.exe..."
& python assets\make_logo.py
if ($LASTEXITCODE -ne 0) { throw "Could not generate the LocalPilot logo assets." }
& $buildPython -m PyInstaller --noconfirm --clean --windowed --onefile --name LocalPilotDemo --icon assets\localpilot.ico --add-data "assets\localpilot.png;assets" --add-data "assets\localpilot.ico;assets" main.py
if ($LASTEXITCODE -ne 0) { throw "The LocalPilot build failed." }

Write-Host "Build complete: $project\dist\LocalPilotDemo.exe"
Write-Host "Ollama and a compatible model must still be installed separately."
