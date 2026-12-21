@echo off
chcp 65001 >nul
title Pelit RES - Borusan EnBW Canli Web SCADA (Port 8050)
cd /d "%~dp0"
echo ===============================================================
echo  Borusan EnBW Enerji - Pelit RES Canli Web SCADA (Salt Okunur)
echo  Adres: http://localhost:8050   (Agdan: http://<SUNUCU_IP>:8050)
echo ===============================================================
echo.
python -m uvicorn app:app --host 0.0.0.0 --port 8050
pause
