@echo off
setlocal
title CoopCampaign - Arkadas paketi
rem Derlemeden SONRA calistir: guncel istemci ZIP'ini CoopCampaign\dist icine uretir.
cd /d "%~dp0"
set "PY="
where py >nul 2>nul && set "PY=py -3"
if not defined PY where python >nul 2>nul && set "PY=python"
if not defined PY (
  echo [HATA] Python 3 bulunamadi.
  pause
  exit /b 1
)
%PY% "%~dp0pack_client.py"
echo.
pause
