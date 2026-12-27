@echo off
rem ============================================================
rem  boboxyun - start the server in the BACKGROUND
rem  usage:  svc-start.cmd [port]        default port 8000
rem          svc-stop.cmd  [port]
rem          svc-status.cmd [port]
rem  Logs and pid file live in .\logs\server-<port>.{out.log,err.log,pid}
rem  NOTE: runs with --noreload so the PID is the real server process.
rem ============================================================
setlocal EnableExtensions
cd /d "%~dp0"

set "PORT=8000"
if not "%~1"=="" set "PORT=%~1"
set "BIND=127.0.0.1:%PORT%"

if not defined BOBOXYUN_STORAGE_ROOT set "BOBOXYUN_STORAGE_ROOT=D:\BoBoxCloud"
if not defined BOBOXYUN_ALLOWED_HOSTS set "BOBOXYUN_ALLOWED_HOSTS=127.0.0.1,localhost"

rem ---- locate python: venv OUTSIDE the workspace first (sandbox-safe) ----
set "PY="
if exist "D:\boboxyun-venv\Scripts\python.exe" set "PY=D:\boboxyun-venv\Scripts\python.exe"
if not defined PY if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
if not defined PY set "PY=python"

if not exist "%~dp0logs" mkdir "%~dp0logs"
set "OUT=%~dp0logs\server-%PORT%.out.log"
set "ERR=%~dp0logs\server-%PORT%.err.log"
set "PIDF=%~dp0logs\server-%PORT%.pid"

rem ---- already running? ----
if exist "%PIDF%" (
  set /p OLDPID=<"%PIDF%"
  tasklist /FI "PID eq %OLDPID%" 2>nul | find "%OLDPID%" >nul
  if not errorlevel 1 (
    echo [i] already running  PID=%OLDPID%  URL=http://%BIND%
    exit /b 0
  )
  echo [i] removing stale pid file
  del /f /q "%PIDF%" >nul 2>&1
)

"%PY%" -c "import django" 2>nul
if errorlevel 1 (
  echo [x] Django is not installed in: %PY%
  echo     run: "%PY%" -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple
  exit /b 1
)

"%PY%" manage.py migrate --noinput >nul 2>&1
if errorlevel 1 (
  echo [x] migrate failed
  exit /b 1
)

echo Starting boboxyun in background ...
echo   python : %PY%
echo   storage: %BOBOXYUN_STORAGE_ROOT%
echo   url    : http://%BIND%

powershell -NoProfile -Command "$p = Start-Process -FilePath '%PY%' -ArgumentList @('manage.py','runserver','%BIND%','--noreload') -WorkingDirectory '%~dp0.' -RedirectStandardOutput '%OUT%' -RedirectStandardError '%ERR%' -WindowStyle Hidden -PassThru; $p.Id | Set-Content -Encoding ascii '%PIDF%'"
if errorlevel 1 (
  echo [x] failed to launch the server
  exit /b 1
)

rem ---- wait until the port answers (max ~20s) ----
powershell -NoProfile -Command "for($i=0;$i -lt 30;$i++){ try{ $c=New-Object Net.Sockets.TcpClient; $c.ConnectAsync('127.0.0.1',%PORT%).Wait(700)|Out-Null; if($c.Connected){ $c.Close(); exit 0 } }catch{}; Start-Sleep -Milliseconds 700 }; exit 1"
if errorlevel 1 (
  echo [x] server did not start in time - see: %ERR%
  exit /b 1
)

set "PID="
for /f %%i in (%PIDF%) do set "PID=%%i"
echo.
echo [OK] running  PID=%PID%  URL=http://%BIND%
echo [OK] logs     %OUT%
echo [i]  stop    svc-stop.cmd %PORT%
exit /b 0
