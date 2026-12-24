@echo off
setlocal enabledelayedexpansion
pushd "%~dp0"

set "NO_PAUSE=0"
if /I "%~1"=="--no-pause" set "NO_PAUSE=1"

rem Locate Python 2.7 (required by Warband Module System 1.171)
set "PY27="
if defined PYTHON27 if exist "%PYTHON27%" set "PY27=%PYTHON27%"
if not defined PY27 if exist "%LOCALAPPDATA%\Programs\Python\Python27\python.exe" set "PY27=%LOCALAPPDATA%\Programs\Python\Python27\python.exe"
if not defined PY27 if exist "C:\Python27\python.exe" set "PY27=C:\Python27\python.exe"
if not defined PY27 (
    where python2 >nul 2>&1 && set "PY27=python2"
)
if not defined PY27 (
    echo [COOP] HATA: Python 2.7 bulunamadi. PYTHON27 ortam degiskenini ayarlayin veya Python 2.7.18 kurun.
    popd
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)

echo [COOP] Using Python: %PY27%
"%PY27%" --version 2>&1 | findstr /C:"Python 2.7" >nul
if errorlevel 1 (
    echo [COOP] HATA: Secilen Python 2.7 degil: %PY27%
    popd
    if "%NO_PAUSE%"=="0" pause
    exit /b 1
)

rem Full rebuild every time (partial builds cause "Invalid Quick String ID" crashes)
set "STEPS=process_init.py process_global_variables.py process_strings.py process_skills.py process_music.py process_animations.py process_meshes.py process_sounds.py process_skins.py process_map_icons.py process_factions.py process_items.py process_scenes.py process_troops.py process_particle_sys.py process_scene_props.py process_tableau_materials.py process_presentations.py process_party_tmps.py process_parties.py process_quests.py process_info_pages.py process_scripts.py process_mission_tmps.py process_game_menus.py process_simple_triggers.py process_dialogs.py process_global_variables_unused.py process_postfx.py"

for %%S in (%STEPS%) do (
    "%PY27%" "%%S"
    if errorlevel 1 (
        echo [COOP] HATA: %%S derlemesi basarisiz oldu!
        del /q *.pyc 2>nul
        popd
        if "%NO_PAUSE%"=="0" pause
        exit /b 1
    )
)

del /q *.pyc 2>nul
echo.
echo ______________________________
echo.
echo [COOP] Full module build succeeded.
popd
if "%NO_PAUSE%"=="0" (
    echo Press any key to exit. . .
    pause>nul
)
exit /b 0
