@echo off
chcp 65001 >nul
echo ===============================================================
echo  Pelit RES - AIS Bekcisi Sunucu Otomatik Baslatma Kurulumu
echo  (Sunucu yeniden baslayinca otomatik baslar - Yönetici calistir)
echo ===============================================================
echo.
set "SCRIPT=%~dp0ais_anlik_bekci.py"
for /f "delims=" %%i in ('where python') do set "PYEXE=%%i" & goto :foundpy
:foundpy
echo Python: %PYEXE%
echo Script: %SCRIPT%
echo.

schtasks /Create /TN "Pelit_RES_AIS_Bekci" /TR "\"%PYEXE%\" \"%SCRIPT%\" --daemon" /SC ONSTART /RU SYSTEM /RL HIGHEST /F
if %errorlevel%==0 (
    echo.
    echo [BASARILI] "Pelit_RES_AIS_Bekci" gorevi olusturuldu!
    echo Sunucu restart atildiginda otomatik olarak baslayacaktir.
    echo Simdi hemen baslatiliyor...
    schtasks /Run /TN "Pelit_RES_AIS_Bekci"
) else (
    echo.
    echo [HATA] Gorev olusturulamadi. Bu dosyaya sag tiklayip "Yonetici olarak calistir" secin.
)
pause
