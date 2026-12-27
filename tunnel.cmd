@echo off
rem ============================================================
rem  boboxyun - expose the local server to the INTERNET using a
rem  Cloudflare quick tunnel (no account, no public IP, HTTPS included)
rem
rem  usage:   tunnel.cmd [port]        default 8000
rem  stop:    Ctrl+C in this window (the server keeps running in background)
rem  stop all: svc-stop.cmd
rem ============================================================
setlocal EnableExtensions
cd /d "%~dp0"

set "PORT=8000"
if not "%~1"=="" set "PORT=%~1"

if not defined BOBOXYUN_STORAGE_ROOT set "BOBOXYUN_STORAGE_ROOT=D:\BoBoxCloud"

rem --- cloudflared gives a random https://<random>.trycloudflare.com host,
rem --- so allow the tunnel host and its origin, and trust the proxy header.
set "BOBOXYUN_ALLOWED_HOSTS=127.0.0.1,localhost,.trycloudflare.com"
set "BOBOXYUN_CSRF_TRUSTED_ORIGINS=https://*.trycloudflare.com"
set "BOBOXYUN_TRUST_PROXY=1"

rem --- locate cloudflared ---
set "CF="
where cloudflared >nul 2>&1 && set "CF=cloudflared"
if not defined CF if exist "D:\cloudflared.exe" set "CF=D:\cloudflared.exe"
if not defined CF if exist "%~dp0cloudflared.exe" set "CF=%~dp0cloudflared.exe"
if not defined CF if exist "%~dp0tools\cloudflared.exe" set "CF=%~dp0tools\cloudflared.exe"

if not defined CF (
  echo [x] cloudflared not found.
  echo     install:   winget install --id Cloudflare.cloudflared -e
  echo     or download: https://github.com/cloudflare/cloudflared/releases/latest/download/cloudflared-windows-amd64.exe
  echo                  and save it as D:\cloudflared.exe
  exit /b 1
)

rem --- restart the server so it picks up the tunnel-friendly env ---
call svc-stop.cmd %PORT% >nul 2>&1
call svc-start.cmd %PORT%
if errorlevel 1 exit /b 1

echo.
echo ============================================================
echo  Tunnel starting. Copy the https://xxxx.trycloudflare.com URL
echo  printed below and open it from any device (phone, other PC...).
echo  Keep THIS window open; Ctrl+C closes the tunnel only.
echo ============================================================
echo.

"%CF%" tunnel --url http://127.0.0.1:%PORT%
