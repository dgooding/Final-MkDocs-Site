@echo off
setlocal

set "PROJECT_ROOT=%~dp0"
set "APP_DIR=%PROJECT_ROOT%src"
set "UVICORN=%APP_DIR%\.venv\Scripts\uvicorn.exe"

where uv >nul 2>&1
if errorlevel 1 (
    echo Could not find "uv" on your PATH.
    echo Install uv from https://docs.astral.sh/uv/getting-started/installation/
    echo Then run this launcher again. The launcher installs the Python dependencies after uv is available.
    exit /b 1
)

echo Installing or updating all locked project dependencies.
pushd "%APP_DIR%"
uv sync --locked --all-extras --system-certs
if errorlevel 1 (
    popd
    echo Dependency setup failed while running the locked sync.
    echo If your network uses TLS inspection, confirm uv can use the system certificate store.
    exit /b 1
)
popd

if not exist "%UVICORN%" (
    echo Setup completed but Uvicorn was not found at:
    echo %UVICORN%
    exit /b 1
)

rem Never open an unrelated site that is already running on the default port.
for %%P in (8000 8011) do (
    "%APP_DIR%\.venv\Scripts\python.exe" -c "import socket; s = socket.socket(); s.bind(('127.0.0.1', %%P))" 2>nul
    if not errorlevel 1 (
        set "APP_PORT=%%P"
        goto launch
    )
)
echo Could not reserve a local port. Check ports 8000 and 8011 and try again.
exit /b 1

:launch
set "APP_URL=http://127.0.0.1:%APP_PORT%/"
echo Starting Docs to Markdown at %APP_URL%
start "" "%APP_URL%"
call "%UVICORN%" docs_to_markdown.api:app --app-dir "%APP_DIR%" --host 127.0.0.1 --port %APP_PORT%