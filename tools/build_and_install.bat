@echo off
setlocal

set "TOOLS_DIR=%~dp0"
pushd "%TOOLS_DIR%.."
set "REPO_DIR=%CD%"
popd

echo [COOP] === 1/2: Module System tam derleme ===
call "%REPO_DIR%\module_system\build_module.bat" --no-pause
if errorlevel 1 goto err_build

echo [COOP] === 2/2: module_files kurulumu ===
call "%TOOLS_DIR%install_dev.bat"
if errorlevel 1 goto err_install

echo [COOP] Derleme ve kurulum basariyla tamamlandi.
exit /b 0

:err_build
echo [COOP] HATA: Derleme basarisiz, kurulum iptal edildi.
exit /b 1

:err_install
echo [COOP] HATA: install_dev.bat basarisiz oldu.
exit /b 1
