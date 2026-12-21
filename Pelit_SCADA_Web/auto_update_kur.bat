@echo off
chcp 65001 >nul
echo ====================================================================
echo  Pelit RES Web SCADA - Otomatik Guncelleme Kurulumu (10 dk'da bir)
echo  (Sag tiklayip "Yonetici olarak calistir" seciniz)
echo ====================================================================
echo.
set "APPDIR=%~dp0"
set "APPDIR=%APPDIR:~0,-1%"
set "UPD=%APPDIR%\auto_update.bat"

schtasks /Create /TN "Pelit_RES_AutoUpdate" /TR "\"%UPD%\"" /SC MINUTE /MO 10 /RU SYSTEM /RL HIGHEST /F
if %errorlevel%==0 (
    echo.
    echo [BASARILI] "Pelit_RES_AutoUpdate" gorevi kuruldu!
    echo Her 10 dakikada bir GitHub kontrol edilir; yeni commit varsa
    echo otomatik pull yapilir ve "Pelit_RES_Web_SCADA" yeniden baslatilir.
    echo Log: %APPDIR%\auto_update.log
) else (
    echo.
    echo [HATA] Gorev olusturulamadi. Sag tiklayip "Yonetici olarak calistir" secin.
)
pause
