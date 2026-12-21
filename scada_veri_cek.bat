@echo off
chcp 65001 >nul
echo ======================================================
echo  Pelit RES - Nordex Control 23.9.20 Salt Okunur Cekim
echo ======================================================
echo.
echo [1] T2 Fiziki Loglari Cek (CSV)
echo [2] T2 Tech. Envanteri Cek (Excel: Analog/Digital/Params)
echo [3] Cikis
echo.
set /p secim=Seciminiz (1/2/3): 

if "%secim%"=="1" (
    python "%~dp0faz4_fiziki_log_cek.py"
) else if "%secim%"=="2" (
    python "%~dp0faz2_tech_excel.py"
) else (
    echo Cikis yapiliyor...
)
echo.
pause
