$ErrorActionPreference = "Stop"

$projectRoot = Split-Path -Parent $MyInvocation.MyCommand.Path

if (-not (Get-Command uv.exe -ErrorAction SilentlyContinue)) {
    if (-not (Get-Command winget -ErrorAction SilentlyContinue)) {
        throw "Install uv from https://docs.astral.sh/uv/getting-started/installation/ and run LAUNCH.bat again."
    }

    Write-Host "Installing uv..."
    & winget install --id astral-sh.uv --exact --source winget --accept-source-agreements --accept-package-agreements
    if ($LASTEXITCODE -ne 0) {
        throw "winget could not install uv. Install it manually, then run LAUNCH.bat again."
    }
    $env:Path += ";" + [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
    if (-not (Get-Command uv.exe -ErrorAction SilentlyContinue)) {
        throw "uv is not yet on PATH. Open a new terminal and run LAUNCH.bat again."
    }
}

$launcher = Join-Path $projectRoot "LAUNCH.bat"
if (-not (Test-Path $launcher)) {
    throw "LAUNCH.bat was not found in $projectRoot."
}

Write-Host "Starting Docs to Markdown..."
& $launcher
exit $LASTEXITCODE