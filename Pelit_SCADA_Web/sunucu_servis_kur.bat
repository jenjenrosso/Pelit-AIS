@echo off
chcp 65001 >nul
echo ====================================================================
echo  Pelit RES Web SCADA - Sunucu Otomatik Baslatma Kurulumu (ONSTART)
echo  (Sag tiklayip "Yonetici olarak calistir" seciniz)
echo ====================================================================
echo.
set "APPDIR=%~dp0"
set "APPDIR=%APPDIR:~0,-1%"
for /f "delims=" %%i in ('where python') do (
    set "PYEXE=%%i"
    goto :foundpy
)
:foundpy
echo Python: %PYEXE%
echo Klasor: %APPDIR%
echo.

REM SYSTEM hesabinda PATH sorunu olmamasi icin tam Python yolunu iceren baslatici olustur
(
    echo @echo off
    echo cd /d "%APPDIR%"
    echo "%PYEXE%" -m uvicorn app:app --host 0.0.0.0 --port 8050 ^>^> "%APPDIR%\scada_web.log" 2^>^&1
) > "%APPDIR%\run_service.bat"

schtasks /Create /TN "Pelit_RES_Web_SCADA" /TR "\"%APPDIR%\run_service.bat\"" /SC ONSTART /RU SYSTEM /RL HIGHEST /F
if %errorlevel%==0 (
    echo.
    echo [BASARILI] Gorev olusturuldu! Sunucu restart atildiginda otomatik baslar.
    echo Port: 8050  -^>  http://localhost:8050
    echo Log dosyasi: %APPDIR%\scada_web.log
    schtasks /Run /TN "Pelit_RES_Web_SCADA"
) else (
    echo.
    echo [HATA] Gorev olusturulamadi. Sag tiklayip "Yonetici olarak calistir" secin.
)
pause
