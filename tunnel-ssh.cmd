@echo off
rem ============================================================
rem  boboxyun - expose the local server to the INTERNET over SSH
rem  (uses the built-in Windows OpenSSH client; no download, no account)
rem
rem  usage:   tunnel-ssh.cmd [provider] [port]
rem           provider:  lhr     -> localhost.run   (default, gives *.lhr.life)
rem                      serveo  -> serveo.net      (gives *.serveo.net)
rem                      pinggy  -> pinggy.io over port 443 (gives *.pinggy.link)
rem           port:      default 8000
rem  stop:    Ctrl+C in this window (server keeps running in background)
rem ============================================================
setlocal EnableExtensions
cd /d "%~dp0"

set "PROVIDER=lhr"
if not "%~1"=="" set "PROVIDER=%~1"
set "PORT=8000"
if not "%~2"=="" set "PORT=%~2"

if not defined BOBOXYUN_STORAGE_ROOT set "BOBOXYUN_STORAGE_ROOT=D:\BoBoxCloud"

rem --- allow the tunnel hosts + their CSRF origins, trust proxy header ---
rem NOTE: serveo's real host is *.serveousercontent.com (not serveo.net)
set "BOBOXYUN_ALLOWED_HOSTS=127.0.0.1,localhost,.serveousercontent.com,.serveo.net,.lhr.life,.localhost.run,.pinggy.link,.trycloudflare.com,.loca.lt"
set "BOBOXYUN_CSRF_TRUSTED_ORIGINS=https://*.serveousercontent.com,https://*.serveo.net,https://*.lhr.life,https://*.localhost.run,https://*.pinggy.link,https://*.trycloudflare.com,https://*.loca.lt"
set "BOBOXYUN_TRUST_PROXY=1"

where ssh >nul 2>&1
if errorlevel 1 (
  echo [x] ssh.exe not found - enable "OpenSSH Client" in Windows optional features.
  exit /b 1
)

rem --- restart the server so it picks up the tunnel-friendly env ---
call svc-stop.cmd %PORT% >nul 2>&1
call svc-start.cmd %PORT%
if errorlevel 1 exit /b 1

echo.
echo ============================================================
echo  Provider : %PROVIDER%      local server: http://127.0.0.1:%PORT%
echo  Wait a few seconds, then copy the https:// URL printed below
echo  and open it on any device.  Keep THIS window open.
echo ============================================================
echo.

if /i "%PROVIDER%"=="serveo" goto P_SERVEO
if /i "%PROVIDER%"=="pinggy" goto P_PINGGY
goto P_LHR

:P_LHR
ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o BatchMode=yes -o ServerAliveInterval=30 -o ExitOnForwardFailure=yes -R 80:127.0.0.1:%PORT% nokey@localhost.run
if errorlevel 1 echo [x] ssh to localhost.run failed (exit %errorlevel%^). Try: tunnel-ssh.cmd pinggy
goto :EOF

:P_SERVEO
rem serveo uses keyboard-interactive auth -> do NOT set BatchMode here
ssh -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o PreferredAuthentications=keyboard-interactive,password -o ServerAliveInterval=30 -o ExitOnForwardFailure=yes -R 80:127.0.0.1:%PORT% serveo.net
if errorlevel 1 echo [x] ssh to serveo.net failed (exit %errorlevel%^). Try: tunnel-ssh.cmd pinggy
goto :EOF

:P_PINGGY
rem pinggy may ask for a password/keyboard-interactive -> keep BatchMode off
ssh -p 443 -o StrictHostKeyChecking=no -o UserKnownHostsFile=NUL -o PreferredAuthentications=password,keyboard-interactive -o ServerAliveInterval=30 -o ExitOnForwardFailure=yes -R 0:127.0.0.1:%PORT% a.pinggy.io
if errorlevel 1 echo [x] ssh to pinggy failed (exit %errorlevel%^).
goto :EOF
