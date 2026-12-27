@echo off
rem ============================================================
rem  boboxyun - stop / kill the background server
rem  usage:  svc-stop.cmd [port]        default port 8000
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
  taskkill /PID %TARGET% /T /F >nul 2>&1
  if errorlevel 1 (
    echo [i] PID %TARGET% is not running
  ) else (
    echo [OK] killed PID %TARGET%
  )
  del /f /q "%PIDF%" >nul 2>&1
) else (
  echo [i] no pid file found for port %PORT%
)

rem ---- fallback: kill whatever still listens on the port ----
powershell -NoProfile -Command "$k=0; try{ Get-NetTCPConnection -LocalPort %PORT% -State Listen -ErrorAction Stop | ForEach-Object { Stop-Process -Id $_.OwningProcess -Force -ErrorAction SilentlyContinue; Write-Host ('[OK] killed listener PID ' + $_.OwningProcess); $k=1 } }catch{}; if(-not $k){ $lines = (netstat -ano | Select-String (':%PORT% ') | Select-String 'LISTENING'); foreach($l in $lines){ $p = ($l.ToString().Trim() -split '\s+')[-1]; if($p -match '^\d+$'){ Stop-Process -Id ([int]$p) -Force -ErrorAction SilentlyContinue; Write-Host ('[OK] killed listener PID ' + $p); $k=1 } } }"

powershell -NoProfile -Command "try{ $c=New-Object Net.Sockets.TcpClient; $c.ConnectAsync('127.0.0.1',%PORT%).Wait(1200)|Out-Null; if($c.Connected){ Write-Host '[!] port %PORT% is STILL listening'; $c.Close() } else { Write-Host '[OK] port %PORT% is free' } }catch{ Write-Host '[OK] port %PORT% is free' }"
exit /b 0
