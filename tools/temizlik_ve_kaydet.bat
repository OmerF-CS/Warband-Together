@echo off
setlocal
rem CoopCampaign - eski test dosyalarini kaldirir (silmez, _coop_eski klasorune tasir) ve Git'e kaydeder.
cd /d "%~dp0..\.."
set "WB=%CD%"
set "OLD=%WB%\_coop_eski"
if not exist "%OLD%" mkdir "%OLD%"
if not exist "%OLD%\tools" mkdir "%OLD%\tools"

echo [1/3] Oyun klasorundeki eski test exe ve loglari tasiniyor...
for %%F in (mb_warband_wse2_x64_coop.exe mb_warband_wse2_x64_coop2.exe mb_warband_wse2_x64_coop3.exe mb_warband_wse2_x64_coop4.exe mb_warband_wse2_x64_coop_d3d9.log mb_warband_wse2_x64_coop2_d3d9.log mb_warband_wse2_x64_coop3_d3d9.log mb_warband_wse2_x64_coop4_d3d9.log) do call :mv "%WB%\%%F" "%OLD%"

echo [2/3] tools klasorundeki eski test dosyalari tasiniyor...
for %%F in (test_lan.bat test_lan2.bat test_lan3.bat test_lan4.bat test_lan5.bat test_debug.bat test_baglanti.bat join_local.bat join_proxy.bat udp_proxy.bat udp_proxy.js udp_proxy.log) do call :mv "%WB%\CoopCampaign\tools\%%F" "%OLD%\tools"
for %%F in (module_coop_presentations.py.yedek_claude module_coop_scripts.py.yedek_claude module_game_menus.py.yedek_claude) do call :mv "%WB%\CoopCampaign\module_system\%%F" "%OLD%"

echo [3/3] Git kaydi...
cd /d "%WB%\CoopCampaign"
where git >nul 2>nul
if errorlevel 1 goto nogit
git add -A
git commit -m "Adim 1.6: basit launcher + otomatik baglanma, tarafsiz oyuncu partileri, otomatik kayit, uid ile parti eslestirme, test dosyalari temizligi"
git log --oneline -3
goto done

:nogit
echo Git bulunamadi, sadece temizlik yapildi.

:done
echo.
echo Bitti. Tasinan dosyalar: %OLD%
echo (Her sey calisiyorsa bu klasoru daha sonra silebilirsin.)
pause
exit /b 0

:mv
if exist "%~1" move /Y "%~1" "%~2\" >nul && echo   tasindi: %~nx1
exit /b 0
