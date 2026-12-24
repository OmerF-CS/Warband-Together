@echo off
setlocal
echo [COOP] Calisan kampanya sunucusu kapatiliyor...
taskkill /IM mb_warband_wse2_dedicated_campaign_x64.exe /F 2>nul
if errorlevel 1 (
    echo [COOP] Calisan bir kampanya sunucusu bulunamadi.
) else (
    echo [COOP] Kampanya sunucusu kapatildi.
)
if /I not "%~1"=="--no-pause" pause
exit /b 0
