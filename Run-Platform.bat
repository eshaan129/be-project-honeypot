@echo off
setlocal
cd /d "%~dp0"

where docker >nul 2>&1
if errorlevel 1 goto docker_cli_missing

docker info >nul 2>&1
if not errorlevel 1 goto engine_ready

if not exist "%ProgramFiles%\Docker\Docker\Docker Desktop.exe" goto engine_unavailable
echo Starting Docker Desktop...
start "" "%ProgramFiles%\Docker\Docker\Docker Desktop.exe"
echo Waiting for Docker Desktop to become ready...
for /L %%i in (1,1,90) do (
    docker info >nul 2>&1
    if not errorlevel 1 goto engine_ready
    timeout /t 2 /nobreak >nul
)
goto engine_timeout

:engine_ready
echo Starting the local platform...
docker compose up -d --build
if errorlevel 1 goto compose_failed

echo Waiting for the API and Elasticsearch...
for /L %%i in (1,1,60) do (
    curl.exe -fsS http://localhost:5000/api/health >nul 2>&1
    if not errorlevel 1 goto app_ready
    timeout /t 2 /nobreak >nul
)
goto app_timeout

:app_ready
echo Platform is ready. Opening http://localhost:5173
start "" "http://localhost:5173"
echo.
echo Leave Docker Desktop running while you use the app.
echo To stop the services later, run: docker compose down
pause
exit /b 0

:docker_cli_missing
echo Docker CLI was not found. Install Docker Desktop, then run this launcher again.
pause
exit /b 1

:engine_unavailable
echo Docker Desktop is not running and its default install path was not found.
echo Start Docker Desktop manually, wait until it is ready, then run this launcher again.
pause
exit /b 1

:engine_timeout
echo Docker Desktop did not become ready in time. Check Docker Desktop and try again.
pause
exit /b 1

:compose_failed
echo The platform could not start. Current service status:
docker compose ps --all
echo Check Docker Desktop and try again.
pause
exit /b 1

:app_timeout
echo The API did not become ready in time. Current service status:
docker compose ps --all
echo Inspect details with: docker compose logs
pause
exit /b 1
