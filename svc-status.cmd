@echo off
rem ============================================================
rem  boboxyun - show whether the background server is running
rem  usage:  svc-status.cmd [port]        default port 8000
rem ============================================================
setlocal EnableExtensions
cd /d "%~dp0"

set "PORT=8000"
if not "%~1"=="" set "PORT=%~1"
set "PIDF=%~dp0logs\server-%PORT%.pid"

set "TARGET="
if exist "%PIDF%" (
  for /f %%i in (%PIDF%) do set "TARGET=%%i"
)

if defined TARGET (
  tasklist /FI "PID eq %TARGET%" 2>nul | find "%TARGET%" >nul
  if errorlevel 1 (
    echo [i] process not running   ^(stale pid file: %TARGET%^)
  ) else (
    echo [OK] process running  PID=%TARGET%
  )
) else (
  echo [i] no pid file for port %PORT%
)

powershell -NoProfile -Command "try{ $c=New-Object Net.Sockets.TcpClient; $c.ConnectAsync('127.0.0.1',%PORT%).Wait(1500)|Out-Null; if($c.Connected){ Write-Host ('[OK] port %PORT% is listening  ->  http://127.0.0.1:%PORT%/'); $c.Close() } else { Write-Host '[i] port %PORT% is NOT listening' } }catch{ Write-Host '[i] port %PORT% is NOT listening' }"

if exist "%~dp0logs\server-%PORT%.err.log" (
  echo.
  echo ---- last lines of err log ----
  powershell -NoProfile -Command "Get-Content '%~dp0logs\server-%PORT%.err.log' -Tail 5 -ErrorAction SilentlyContinue"
)
exit /b 0
