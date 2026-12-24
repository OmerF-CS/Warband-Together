@echo off
setlocal

rem Gecici Adim 1 sunucu baslatma betigi (Adim 2'den sonra bu isi COOP Baslatici yapar)
if not defined WARBAND_DIR set "WARBAND_DIR=C:\Program Files (x86)\Steam\steamapps\common\MountBlade Warband"

if not exist "%WARBAND_DIR%\mb_warband_wse2_dedicated_campaign_x64.exe" goto err_no_exe

tasklist /FI "IMAGENAME eq mb_warband_wse2_dedicated_campaign_x64.exe" 2>nul | find /I "mb_warband_wse2_dedicated_campaign_x64.exe" >nul
if not errorlevel 1 goto err_already_running

title CoopCampaign Kampanya Sunucusu (UDP 7240)
pushd "%WARBAND_DIR%"
echo [COOP] Kampanya sunucusu baslatiliyor (UDP 7240)...
echo [COOP] Gunluk: "%WARBAND_DIR%\Logs\coop_campaign_server.log"
echo [COOP] Durdurmak icin bu pencereyi kapatin veya tools\stop_server.bat calistirin.
echo.
"%WARBAND_DIR%\mb_warband_wse2_dedicated_campaign_x64.exe" --config-path Modules\CoopCampaign\server\server_config.ini -r Modules\CoopCampaign\server\campaign.txt --module CoopCampaign --load-game --save-no 0
set "EC=%ERRORLEVEL%"
popd
echo.
echo [COOP] Sunucu kapandi (cikis kodu: %EC%).
pause
exit /b %EC%

:err_already_running
echo [COOP] Kampanya sunucusu zaten arka planda calisiyor (UDP 7240)!
echo [COOP] Yeniden baslatmak icin once tools\stop_server.bat calistirin.
pause
exit /b 0

:err_no_exe
echo [COOP] HATA: mb_warband_wse2_dedicated_campaign_x64.exe bulunamadi: %WARBAND_DIR%
pause
exit /b 1
