@echo off
chcp 65001 >nul
REM Pelit RES Web SCADA - Otomatik GitHub Guncelleme (10 dk'da bir)
set "REPODIR=%~dp0.."
set "LOGFILE=%~dp0auto_update.log"
cd /d "%REPODIR%"

git fetch origin main >> "%LOGFILE%" 2>&1
if errorlevel 1 (
    echo [%date% %time%] HATA: git fetch basarisiz. >> "%LOGFILE%"
    exit /b 1
)

for /f %%i in ('git rev-parse HEAD') do set "LOCAL=%%i"
for /f %%i in ('git rev-parse origin/main') do set "REMOTE=%%i"

if "%LOCAL%"=="%REMOTE%" (
    exit /b 0
)

echo [%date% %time%] Yeni guncelleme bulundu (%LOCAL% -> %REMOTE%), pull yapiliyor... >> "%LOGFILE%"
git pull origin main >> "%LOGFILE%" 2>&1
if errorlevel 1 (
    echo [%date% %time%] HATA: git pull basarisiz. >> "%LOGFILE%"
    exit /b 1
)

echo [%date% %time%] Servis yeniden baslatiliyor (Pelit_RES_Web_SCADA)... >> "%LOGFILE%"
schtasks /End /TN "Pelit_RES_Web_SCADA" >> "%LOGFILE%" 2>&1
timeout /t 2 /nobreak >nul
schtasks /Run /TN "Pelit_RES_Web_SCADA" >> "%LOGFILE%" 2>&1
echo [%date% %time%] Guncelleme tamamlandi! >> "%LOGFILE%"
