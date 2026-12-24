@echo off
setlocal

pushd "%~dp0.."
set "REPO_DIR=%CD%"
popd

if not defined WARBAND_DIR set "WARBAND_DIR=C:\Program Files (x86)\Steam\steamapps\common\MountBlade Warband"

set "NATIVE_DIR=%WARBAND_DIR%\Modules\Native"
set "TARGET_DIR=%WARBAND_DIR%\Modules\CoopCampaign"
set "SRC_FILES=%REPO_DIR%\module_files"

if not exist "%WARBAND_DIR%\mb_warband_wse2_x64.exe" goto err_no_warband
if exist "%TARGET_DIR%" goto copy_files

if not exist "%NATIVE_DIR%" goto err_no_native
echo [COOP] Modules\CoopCampaign yok; Native kopyalaniyor...
xcopy "%NATIVE_DIR%\*" "%TARGET_DIR%\" /E /I /Y /Q >nul
if errorlevel 1 goto err_copy_native

:copy_files
echo [COOP] module_files kopyalaniyor: "%SRC_FILES%" -^> "%TARGET_DIR%"
xcopy "%SRC_FILES%\*" "%TARGET_DIR%\" /E /I /Y /Q >nul
if errorlevel 1 goto err_copy_files

echo [COOP] Kurulum tamamlandi: %TARGET_DIR%
exit /b 0

:err_no_warband
echo [COOP] HATA: Warband / WSE2 klasoru bulunamadi: %WARBAND_DIR%
exit /b 1

:err_no_native
echo [COOP] HATA: Native modulu bulunamadi: %NATIVE_DIR%
exit /b 1

:err_copy_native
echo [COOP] HATA: Native kopyalama basarisiz oldu!
exit /b 1

:err_copy_files
echo [COOP] HATA: module_files kopyalama basarisiz oldu!
exit /b 1
