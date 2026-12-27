@echo off
setlocal
cd /d "%~dp0"

if not defined BOBOXYUN_STORAGE_ROOT set "BOBOXYUN_STORAGE_ROOT=D:\BoBoxCloud"
if not defined BOBOXYUN_ALLOWED_HOSTS set "BOBOXYUN_ALLOWED_HOSTS=127.0.0.1,localhost"

set "PORT=8000"
set "BIND=127.0.0.1:%PORT%"
if /i "%~1"=="-lan" set "BIND=0.0.0.0:%PORT%"

rem ---- 找 python：工作区外的 venv 优先（DSH 沙箱下工作区内的 .venv 会被限权） ----
set "PY="
if exist "D:\boboxyun-venv\Scripts\python.exe" set "PY=D:\boboxyun-venv\Scripts\python.exe"
if not defined PY if exist "%~dp0.venv\Scripts\python.exe" set "PY=%~dp0.venv\Scripts\python.exe"
if not defined PY set "PY=python"

echo Storage root : %BOBOXYUN_STORAGE_ROOT%
echo Python       : %PY%
echo URL          : http://%BIND%
echo.

"%PY%" -c "import django" 2>nul
if errorlevel 1 (
  echo [x] Django is not installed in this python.
  echo     Run: "%PY%" -m pip install -r requirements.txt -i https://mirrors.aliyun.com/pypi/simple
  pause
  exit /b 1
)

"%PY%" manage.py migrate --noinput
if errorlevel 1 (
  echo [x] migrate failed
  pause
  exit /b 1
)

echo Press Ctrl+C to stop the server.
"%PY%" manage.py runserver %BIND%
if errorlevel 1 pause
