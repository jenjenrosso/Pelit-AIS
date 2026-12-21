# Pelit RES — Nordex Control 23.9.20 SCADA & AIS İzleme Platformu

Borusan EnBW Enerji **Pelit RES** (`14 × N163/5.90 MW = 82,60 MW`) için **%100 salt okunur (`Read-Only`)** canlı web izleme ekranı, Teams alarm motoru, AIS analiz araçları ve resmi KKS/parametre envanteri.

## Ana Bileşenler
- **`Pelit_SCADA_Web/`** — FastAPI + WebSocket + SQLite canlı izleme platformu:
  - Resmi **`PC25`** garantili güç eğrisi (`0,975 kg/m³`, `108mHH`, `Cp/Ct`)
  - Offline GPS **Saha Haritası**, **AIS & Buzlanma Merkezi**, **Derate & Güç Kısıtları**, **Alarmlar & Sağlık**
  - Tek çatı **Teams Alarm Motoru** (`08:00–20:00`, `15 dk` arıza gecikmesi, `>%10` Possible Power sapması, `60 dk` özet)
  - Başlatıcılar: `baslat_scada_web.bat` (test), `sunucu_servis_kur.bat` (sunucu `ONSTART` otomatik başlangıç)
- **`AIS Kontrol/`** — Masaüstü GUI (`ais_kontrol_gui.py`, `AIS_Kontrol_Baslat.bat`) ve salt-okunur Teams bekçisi (`ais_anlik_bekci.py`)
- **`scada_tam_analiz/`** — Resmi NC2 XML'leri (`description.xml`, `reports.xml`, `visuals.xml`, `navigation.xml`, `setpoints.xml`), `T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx`, `T2_RESMI_KKS_KATALOGU.xlsx`, `07–09.11.2026` fırtına ve `T3` rapor doğrulama CSV'leri
- **`Pelit_RES_AIS_Devreye_Girme_Kurallari.pdf`** — Borusan EnBW özet PDF

## Kurulum (Sunucu)
1. `.env.example` dosyasını `.env` olarak kopyalayıp `SCADA_USERNAME`, `SCADA_PASSWORD` ve `TEAMS_WEBHOOK_URL` değerlerini girin.
2. `pip install fastapi uvicorn`
3. `Pelit_SCADA_Web\sunucu_servis_kur.bat` dosyasına sağ tıklayıp **Yönetici olarak çalıştır** deyin (`http://<SUNUCU_IP>:8050`).
