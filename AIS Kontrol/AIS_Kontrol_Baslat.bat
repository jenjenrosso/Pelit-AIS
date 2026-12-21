@echo off
chcp 65001 >nul
title Pelit RES - AIS Kontrol Paneli
echo =========================================================
echo  Pelit RES - AIS Kontrol (Salt Okunur SCADA Veri Cekimi)
echo =========================================================
echo.
python "%~dp0ais_kontrol_gui.py"
if errorlevel 1 (
    echo.
    echo HATA: Python veya gerekli kutuphaneler eksik olabilir.
    pause
)
