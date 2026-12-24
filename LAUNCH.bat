@echo off
setlocal

set "PROJECT_ROOT=%~dp0"
set "APP_DIR=%PROJECT_ROOT%src"

where uv >nul 2>&1
if errorlevel 1 (
    echo This app uses uv to set up Python 3.12 and its dependencies.
    choice /C YN /M "Install uv with Windows Package Manager and launch"
    if errorlevel 2 exit /b 1
    if errorlevel 1 goto install
    exit /b 1
)

echo Installing or updating all locked project dependencies.
pushd "%APP_DIR%" || exit /b 1
uv sync --python 3.12 --locked --all-extras --system-certs
if errorlevel 1 (
    popd
    echo Dependency setup failed while running the locked sync.
    echo If your network uses TLS inspection, confirm uv can use the system certificate store.
    exit /b 1
)
".venv\Scripts\python.exe" -m docs_to_markdown.launch
set "APP_EXIT=%ERRORLEVEL%"
popd
exit /b %APP_EXIT%

:install
powershell.exe -NoProfile -File "%PROJECT_ROOT%INSTALL_AND_LAUNCH.ps1"
exit /b %ERRORLEVEL%