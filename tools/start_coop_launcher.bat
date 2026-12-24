@echo off
setlocal EnableDelayedExpansion
title CoopCampaign Launcher
rem Warband Co-op Campaign - Steam baslatici.
rem Bu dosya CoopCampaign\tools icindedir; Warband klasoru iki ust klasordur.
rem Sabit yol YOK. Hata olursa pencere acik kalir.

cd /d "%~dp0..\.."
set "WARBAND=%CD%"
set "LOG=%WARBAND%\CoopCampaign\launcher\launcher_error.log"
set "CHECK=%WARBAND%\CoopCampaign\launcher\check_env.py"

if not exist "%WARBAND%\steam_api64.dll" goto :no_warband
if not exist "%CHECK%" goto :no_files

rem --- Python 3 64-bit + tkinter bul (WindowsApps sahte kisayolu atlanir) ---
set "PY="
where py >nul 2>nul || goto :try_path
py -3 "%CHECK%" >nul 2>nul || goto :try_path
set "PY=py -3"
goto :run

:try_path
for /f "delims=" %%P in ('where python 2^>nul') do call :try_one "%%~P"
if defined PY goto :run
for %%V in (313 312 311 310) do call :try_one "%LOCALAPPDATA%\Programs\Python\Python%%V\python.exe"
if defined PY goto :run
for %%V in (313 312 311 310) do call :try_one "%ProgramFiles%\Python%%V\python.exe"
if defined PY goto :run
goto :no_python

:try_one
if defined PY exit /b 0
if not exist "%~1" exit /b 0
echo %~1 | findstr /i "WindowsApps" >nul && exit /b 0
"%~1" "%CHECK%" >nul 2>nul || exit /b 0
set "PY="%~1""
exit /b 0

:run
echo [CoopCampaign] Python: !PY!
echo [CoopCampaign] Warband: %WARBAND%
if exist "%WARBAND%\CoopCampaign\launcher\apply_coop_patch.py" !PY! "%WARBAND%\CoopCampaign\launcher\apply_coop_patch.py" "%WARBAND%"
if errorlevel 1 goto :fail
set "PYTHONPATH=%WARBAND%\CoopCampaign"
!PY! -m launcher.app 2> "%LOG%"
if errorlevel 1 goto :crashed
exit /b 0

:crashed
echo.
echo [ERRO/HATA] O launcher fechou com erro / launcher hatayla kapandi:
type "%LOG%"
goto :fail

:no_warband
echo [ERRO/HATA] steam_api64.dll nao encontrado / bulunamadi: %WARBAND%
echo A pasta CoopCampaign deve ficar DENTRO da pasta do Warband.
goto :fail

:no_files
echo [ERRO/HATA] Arquivo faltando / dosya eksik: %CHECK%
echo Extraia o ZIP inteiro de novo na pasta do Warband.
goto :fail

:no_python
echo [ERRO/HATA] Python 3 64-bit nao encontrado / bulunamadi.
echo.
echo PT: Instale o Python 3.12 64-bit: https://www.python.org/downloads/
echo     Marque "Add python.exe to PATH". O python da Microsoft Store NAO serve.
echo EN: Install Python 3.12 64-bit from python.org and tick "Add python.exe to PATH".
echo TR: python.org'dan Python 3.12 64-bit kurun, "Add python.exe to PATH" isaretleyin.
goto :fail

:fail
echo.
pause
exit /b 1
