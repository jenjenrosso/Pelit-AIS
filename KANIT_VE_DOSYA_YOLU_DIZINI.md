# Pelit RES — Kanıt ve Dosya Yolu Dizini

**Kanonik kök dizin:** `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export`

**Doğrulama tarihi:** 21.12.2026
**Not:** Bu dosyadaki tüm yollar kanonik kökle birebir yazılmıştır; her satırdaki dosya/klasör diskte mevcuttur. Scriptler göreli (`__file__` / `%~dp0`) çalıştığı için kök dizin taşınsa bile ek yapılandırma gerekmez.

---

## 0. Özet Doğrulama Tablosu

| Bulgu | Doğrulanan Değer / Özet | Birincil Kanıt Dosyası |
|---|---|---|
| T2 Parameters | 4.320 parametre | `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx` (`Parameters` sayfası) |
| T2 Analog I/O | 796 sinyal | `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx` (`Analog_IO` sayfası) |
| T2 Digital I/O | 1.794 sinyal | `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx` (`Digital_IO` sayfası) |
| Resmî KKS kataloğu | 4.676 kayıt | `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\T2_RESMI_KKS_KATALOGU.xlsx` (`KKS_Tumu` sayfası) |
| AIS / Buzlanma sinyalleri | 384 kayıt | `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\T2_RESMI_KKS_KATALOGU.xlsx` (`AIS_Buzlanma` sayfası) |
| ST kodları | 1.501 kayıt | `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\T2_RESMI_KKS_KATALOGU.xlsx` (`ST_Kodlari` sayfası) |
| FM/FE kodları | 1.356 kayıt | `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\T2_RESMI_KKS_KATALOGU.xlsx` (`FM_FE_Kodlari` sayfası) |
| 07–09.11.2026 fırtına verisi | 432 × 10 dk (72 saat), T2 / WTG11 / WTG14 + ANA518 | `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\` |
| WTG11 kök neden | ANA457=1 (Off) 345/432; ısıtma yalnız 2/432 | `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\05_wtg11_analiz\wtg11_ais_states_07_09_nov_2026.csv` |
| T3 SCADA vs 10-dk | Rapor 39.441 kWh; 10-dk toplamı 39.441,9 ≈ 39.442 kWh | `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\06_t3_dogrulama\` |

---

## 1. Resmî Nordex NC2 Sunucu XML Dosyaları (Birincil Kaynak — Yorumsuz Ham Veri)

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\resmi_xml\description.xml` — Tüm KKS/ST/FM/FE sinyal tanımları (ST845, ST1485, ST1492, FM1520–1525, FM5142, FM5199, ST1484, ST1488 vb.)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\resmi_xml\reports.xml` — AIS Performance Report resmî formülleri (TIMER01, TIMER28–34, COUNT34–35, UZT10CT001.av)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\resmi_xml\visuals.xml` — Tüm SCADA ekran yerleşimleri ve sinyal bağlantıları
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\resmi_xml\navigation.xml` — Menü ve sekme ağacı
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\resmi_xml\setpoints.xml` — Setpoint tanımları

---

## 2. Parametre, Sinyal ve Kurallar (Excel, Markdown ve PDF)

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx` — T2 tüm parametreler (4.320), Analog I/O (796), Digital I/O (1.794)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\T2_RESMI_KKS_KATALOGU.xlsx` — Resmî `description.xml` master KKS kataloğu (4.676 kayıt; AIS/Buzlanma 384; ST 1.501; FM/FE 1.356)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\SCADA_TECH_ENVANTER.xlsx` — İlk/ham Tech. envanter çekimi (temiz sürüm: `T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx`)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\Pelit_RES_AIS_Devreye_Girme_Kurallari.pdf` — AIS Devreye Girme / Kapanma Kuralları Özet PDF (Borusan EnBW)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\_ais_ozet.html` — PDF'in HTML kaynağı (kural özeti)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\SCADA_AIS_HARITA_VE_REHBER.md` — SCADA & AIS Veri Haritası ve Kılavuzu
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\Pelit_SCADA_Tam_Kilavuz.md` — Pelit SCADA Tam Kullanım ve Analiz Kılavuzu
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_kilavuz\SCADA_KULLANIM_KILAVUZU.md` — SCADA Kullanım Kılavuzu (arayüz/menü)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\AIS_BUZLANMA_KAYITLARI.md` — Pelit AIS / buzlanma kayıtları ve olay kodları (FE344, FE5270)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\BUZLANMA_VERI_ANALIZ_REHBERI.md` — Buzlanma veri analiz rehberi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\NC2_VERI_CEKIM_BRIFINGI.md` — NC2 veri çekim brifingi (API, kaynak listesi)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\NORDEX_NC2_LOG_NOTLARI.md` — NC2 sinyal/log notları ve registry karşılıkları
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\nordex_nc2_sinyal_katalogu.xlsx` — Nordex NC2 sinyal kataloğu (Excel)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\nordex_nc2_sinyal_katalogu.csv` — Nordex NC2 sinyal kataloğu (CSV)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\ais_sinyal_haritasi.json` — AIS sinyal haritası (JSON)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\menu_haritasi.json` — SCADA menü haritası (JSON)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_kilavuz\menu_structure.txt` — Menü yapısı (metin)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\01_mod_karsilastirma\mod_ozet.json` — 6 mod karşılaştırma özeti (JSON)

---

## 3. Gerçek Saha Verileri ve Doğrulama Kanıtları (CSV + Ekran Görüntüleri)

### 3.1 07–09.11.2026 Fırtına Karşılaştırması (T2 vs WTG11 vs WTG14 & ANA518/523/524)

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_10min_ais_07_09_nov_2026.csv` — T2 432 satır (Temp, Wind, Power, ANA285, ANA477/478/479, ANA486)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\wtg11_10min_ais_07_09_nov_2026.csv` — WTG11 432 satır
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\wtg14_10min_ais_07_09_nov_2026.csv` — WTG14 432 satır
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_10min_ana518_timers_07_09_nov_2026.csv` — T2 ANA518/523/524, buz sensörü, ısıtma gücü (432 satır)

### 3.2 WTG11 Kök Neden Analizi (ANA457=Off + FM5199 kırmızı alarm)

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\05_wtg11_analiz\wtg11_ais_states_07_09_nov_2026.csv` — WTG11 AIS durum/operasyon modu (432 satır)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\05_wtg11_analiz\wtg11_ais_enable.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\05_wtg11_analiz\wtg11_ais_enable2.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\05_wtg11_analiz\wtg11_ais_state.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\05_wtg11_analiz\wtg11_alarm_log.png`

### 3.3 T3 (26.11.2026 – 21.12.2026) SCADA Raporu vs 10 dk Hesap Doğrulaması

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\06_t3_dogrulama\t3_scada_report.csv` — SCADA AIS Performance Report (T3) tablo dökümü ("Consumption 39441 kWh")
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\06_t3_dogrulama\t3_scada_ais_report_26nov_21dec.png` — Rapor ekran görüntüsü
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\06_t3_dogrulama\t3_10min_26nov_21dec.csv` — 3.744 satır 10-dk seri; `AIS Heating Power` × 10/60 toplamı = 39.441,9 kWh (≈ 39.442 kWh)

### 3.4 Ek Fiziki Loglar ve Görselleştirmeler

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_alarm_log.csv` — T2 alarm log (100 satır)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_command_log.csv` — T2 komut log (100 satır)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_active_alarms.csv` — T2 aktif alarmlar (411 satır)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_alarm_history.csv` — T2 alarm geçmişi (411 satır)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_event_history.csv` — T2 olay geçmişi (411 satır)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_fast_log.csv` — T2 fast log (411 satır)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_10min_ais_2026_full.csv` — T2 yıllık 10-dk ham çekim (ara dosya)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_10min_ais_2026_table.csv` — T2 10-dk tablo dökümü (ara dosya)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_07_09_nov_2026_vis.png` — 07–09.11 fırtına görselleştirmesi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_10min_ais_visualisation.png` — T2 10-dk AIS görselleştirmesi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_10min_series_vis.png` — T2 10-dk seri görselleştirmesi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\debug_chunk_nov1.png` — Kasım çekim debug görüntüsü

---

## 4. Ekran Görüntüleri (SCADA / Tech. → AIS / Tech. → Digital I/O)

### 4.1 Tech. → AIS 8 Alt Sekme

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\ais_8_sekme\ais_01_ais_wtg_state.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\ais_8_sekme\ais_02_electrics_safety.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\ais_8_sekme\ais_03_ice_detection.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\ais_8_sekme\ais_04_ice_detection_2.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\ais_8_sekme\ais_05_defrost.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\ais_8_sekme\ais_06_enable.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\ais_8_sekme\ais_07_enable2.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\ais_8_sekme\ais_08_service.png`

### 4.2 Tech. → Digital I/O ve Diğer SCADA Ekranları

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\tech_dio_1_bottombox.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\tech_dio_2_topbox_di.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\tech_dio_3_topbox_do.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\tech_dio_4_topbox_sis.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\tech_dio_5_pitch_hub.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\tech_dio_6_wsm.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\tech_00_default.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\tech_ais.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\tech_rbl.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\tech_vib.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\monitor_00_default.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\logs_00_default.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\reports_00_default.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\logs_canli\wea_logs_00_default.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\logs_canli\wea_reports_00_default.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\logs_reports_detay\` (Logs/Reports alt sekme ekran görüntüleri: `logs_01_alarm_log.png` … `logs_09_prod_data.png`, `reports_01_ais_selection.png`)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\01_mod_karsilastirma\` (6 mod karşılaştırma görüntüleri: `mod_cwe.png`, `mod_groups.png`, `mod_mfr.png`, `mod_multiple.png`, `mod_units.png`, `mod_wea.png`)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\02_tech_ekranlar\` (T2 Tech ekranları: `t2_analog_io_p01.png`, `t2_parameters.png`, `t2_dio_*.png`)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\03_monitor_service_ekranlar\` (Monitor / Monitor2 / Service ekranları: `monitor_*.png`, `monitor2_default.png`, `service_*.png`)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_kilavuz\` (`00_giris.png`, `01_start_login.png`, `01_ana_ekran.png`, `02_farm.png`, `03_group.png`, `04_logs.png`, `05_reports.png`)

---

## 5. Hazırlanan Araçlar, Sunucu Bekçisi ve Ham İndirmeler

### 5.1 Masaüstü GUI + .bat

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\AIS Kontrol\ais_kontrol_gui.py`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\AIS Kontrol\AIS_Kontrol_Baslat.bat`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_veri_cek.bat` — T2 fiziki log / Tech. envanteri tek tık çekim

### 5.2 14 Türbin Canlı Teams Bekçisi + Sunucu Görev Zamanlayıcı Kurulumu

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\AIS Kontrol\ais_anlik_bekci.py`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\AIS Kontrol\sunucu_kurulum_gorev_zamanlayici.bat`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\AIS Kontrol\son_durum.json` — 21.12.2026 23:08 anlık durum anlık görüntüsü (WTG09 FM5142; WTG11 FM5199; WTG13 FM1520/1521/1522; WTG12 Off; diğerleri AUTO_WAIT)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\AIS Kontrol\ciktilar\cek_20261221_222940\` — GUI çekim çıktıları (`WTG01`–`WTG03` için `alarm_log`, `event_history`, `st_log`, `10min_paket1/2` CSV'leri)

### 5.3 Veri Çekme, Analiz ve Raporlama Scriptleri (Kök Dizin)

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\xml_indir_ve_excel_yap.py` — Resmî XML indirme + `T2_RESMI_KKS_KATALOGU.xlsx` üretimi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\t2_temiz_excel.py` — `T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx` üretimi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\t2_10min_export.py` / `t2_10min_export_v2.py` — T2 10-dk AIS çekimi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\t2_yillik_ais_cek.py` — T2 yıllık AIS çekimi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\t2_nov_icing_pull.py` — 07–09.11.2026 T2 buzlanma çekimi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\t2_ais_analiz.py` — T2 AIS etkinlik analizi (eşikler: 3 °C, 2 m/s, %93)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\wtg11_14_ve_t2_ana518.py` — WTG11 / WTG14 / T2 ANA518 karşılaştırma çekimi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\wtg11_kok_neden.py` — WTG11 kök neden analizi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\t3_rapor_dogrulama.py` — T3 AIS Performance Report + 10-dk seri doğrulama
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\ais_pdf_olustur.py` — `Pelit_RES_AIS_Devreye_Girme_Kurallari.pdf` üretimi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\faz1_mod_kesfi.py` — 6 mod keşfi (01_mod_karsilastirma)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\faz2_tech_excel.py` — Tech. envanteri (02_tech_ekranlar / `SCADA_TECH_ENVANTER.xlsx`)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\faz3_monitor_service.py` — Monitor / Service ekranları
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\faz4_fiziki_log_cek.py` — T2 fiziki log CSV çekimi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_ais_8tabs.py` — Tech. → AIS 8 sekme görüntüleri
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_ais_scan.py`, `scada_capture.py`, `scada_capture_all.py`, `scada_deep_crawl.py`, `scada_logs_scan.py`, `scada_logs_reports_all.py` — SCADA tarama/ekran görüntüsü çekim scriptleri
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\inspect_10min_api.py`, `inspect_ais_report_api.py`, `inspect_date_selects.py` — API/rapor keşif scriptleri
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\birlestir.py`, `excel_yap.py` — birleştirme / ilk Excel üretimi
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\test_login.py` — login doğrulama

### 5.4 Ham İndirmeler

- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\_nc2_ham\export_isleri\4bc5bb5a__01.12.2026_11.12.2026\` — 14 türbin `alarmeventLog_*.csv.zip` (01–11.12.2026)
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\_nc2_ham\export_isleri\7789664c__01.12.2026_11.12.2026\` — 14 türbin `alarmeventLog_*.csv.zip` (01–11.12.2026)

---

## 6. Kural → Kanıt Eşlemesi (Başka Yapay Zekâ Kontrolü İçin)

### 6.1 AIS Devreye Girme (Enable) Şartları

Kaynaklar:
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\Pelit_RES_AIS_Devreye_Girme_Kurallari.pdf`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\_ais_ozet.html`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\SCADA_AIS_HARITA_VE_REHBER.md`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\ais_8_sekme\ais_06_enable.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_harita\ais_8_sekme\ais_07_enable2.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx` (`Parameters`)

| Şart | Değer / Sinyal | Kanıt |
|---|---|---|
| Mod | AIS `Auto` + `AIS System OK` (ST1488) | `description.xml` (ST1488), `ais_07_enable2.png` |
| Dış sıcaklık | -31,0 °C … +3,0 °C | `P149.16 = -31,0 °C`, `P29.13 = 3,0 °C`, `P149.17 = 1,0 K`, `P98.18 = 1,0 K` |
| Rüzgar hızı | ≥ 2,0 m/s | `P149.10 = 2,0 m/s`, `P149.11 = 0,5 m/s`, `ST1485` (`AIS enable wind speed FbOn`) |
| Engel durumu | Manuel Off, durdurma/kilit, kontaktör hatası, akım kesintisi/sapması, sensör alt sistemi arızası veya izolasyon alarmı olmamalı | `description.xml` (FM1520–1525, FM5142, FM5199), `ais_06_enable.png`, `ais_07_enable2.png` |
| Isıtma talebi 1 | Labkotec nacelle buz sensörü: `P148.13 = 1`, eşik %93/%95 | `P148.15 = 93 %`, `P148.16 = 95 %`, `P148.17 = 0`, `ais_04_ice_detection_2.png` |
| Isıtma talebi 2 | WTG buz algılama: `P149.07 = 3`, rüzgar farkı 1,5 m/s | `P149.07 = 3`, `P54.17 = 1,5 m/s`, `ais_03_ice_detection.png` |
| Isıtma talebi 3 | Parkta buz çözme: `P148.02 = 1`, süre 2 saat | `P148.02 = 1`, `P148.03 = 7200 s`, `ais_05_defrost.png` |
| İstisna | Manuel defrost (`ST845`) veya kalıcı mod (`ST1492`) — rüzgar aranmaz | `description.xml` (ST845, ST1492) |

### 6.2 AIS Durma / Devreden Çıkma Şartları

| Stop Şartı | Eşik / Sinyal | Kanıt |
|---|---|---|
| Hava ısındığında | Dış sıcaklık histerezisle +4,0 °C üzerine (`P29.13 + P98.18 = 3,0 + 1,0`) | `T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx`, `reports.xml`, `ais_06_enable.png` |
| Rüzgar düştüğünde | Rüzgar hızı 1,5 m/s altına (`P149.10 - P149.11 = 2,0 - 0,5`) | `T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx`, `ST1485`, `ais_06_enable.png` |
| Buz bittiğinde | 40 dk takip süresi (`P149.08 = 2400 s`) tamamlanınca bekleme modu | `T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx` (`P149.08 = 2400 s`) |
| Arıza / kapatma | Internal/External AIS alarmı (akım kesintisi, kontaktör hatası, `AIS SIS Sensor Subsystem invalid`, `LVL Insulation Alarm`) veya mod `Off` | `description.xml` (FM1520–1525, FM5142, FM5199; ST1492), `ais_06_enable.png`, `ais_07_enable2.png` |

### 6.3 Doğrulanmış Temel Parametre Eşikleri (T2 — `02/94977`)

Kaynak: `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx` (`Parameters` sayfası, `Id` / `Current value` / `Default` / `Minimum` / `Maximum` / `Access level` / `Parameter name`).

| Parametre | Değer | Açıklama |
|---|---|---|
| P29.13 / P98.18 | 3,00 °C / 1,00 K | Üst dış sıcaklık sınırı ve histerezis |
| P149.16 / P149.17 | -31,00 °C / 1,00 K | Alt dış sıcaklık sınırı ve histerezis |
| P149.10 / P149.11 | 2,00 m/s / 0,50 m/s | Minimum rüzgar hızı şartı ve histerezis |
| P148.15 / P148.16 | %93 / %95 | Labkotec nacelle buz sensörü min/max eşikleri |
| P148.07 / P148.08 / P148.09 | 59,1 / 61,5 / 59,6 A | Kanat 1 / 2 / 3 komisyon referans ısıtıcı akımları |
| P149.08 / P148.03 | 2400 s / 7200 s | Takip ısıtma süresi (40 dk) / park defrost (2 saat) |
| P98.12 / P24.16 | 260 s / 5,00 A | Isıtma döngü süresi / akım kesinti algılama eşiği |
| P148.17 / P149.03 | 0 / 0 | Harici / dahili CWE buz algılama (kapalı) |
| P148.00 / P148.02 | 0 / 1 | Günlük defrost (off) / park defrost (on) |
| P148.13 / P149.07 | 1 / 3 | Nacelle buz algılama (on) / WTG buz algılama |
| P54.17 | 1,5 m/s | AIS aktivasyonu için THM rüzgar farkı |

### 6.4 AIS Performance Report Resmî Formülleri

Kaynak: `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\resmi_xml\reports.xml` ve `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\Pelit_SCADA_Tam_Kilavuz.md`

| Rapor Alanı | Formül / KKS |
|---|---|
| Availability of AIS Data | `(AVAIL / RUNTIME) × 100` |
| SYSTEM_OK | `TIMER28` |
| Released to operation | `TIMER31` (`Not Released = TIMER01 − TIMER31`) |
| Anti-icing operation | `TIMER32` |
| Consumption (kWh) | `COUNT35` |
| Availability (Status OK) | `(TIMER28 / TIMER01) × 100` |
| Capacity factor | `(TIMER32 / TIMER01) × 100` |
| Time in ambient temp. limits | `(TIMER30 / TIMER01) × 100` |
| ICE_DETECTED | `(TIMER34 / TIMER01) × 100` |
| Mean ambient temperature | `UZT10CT001.av` |
| Manual stop | `COUNT34` / `TIMER29` |

### 6.5 Gerçek Saha Bulguları (07–09.11.2026 Fırtınası — 72 Saat / 432 × 10 dk)

Kaynak dosyalar:
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_10min_ais_07_09_nov_2026.csv`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\wtg11_10min_ais_07_09_nov_2026.csv`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\wtg14_10min_ais_07_09_nov_2026.csv`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\04_fiziki_loglar\t2_10min_ana518_timers_07_09_nov_2026.csv`
- Özet PDF: `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\Pelit_RES_AIS_Devreye_Girme_Kurallari.pdf`

| Türbin | Ort. Sıcaklık | Ort. Rüzgar | Ort. Üretim | Isıtma (>1 kW) | Durum / Kök Neden |
|---|---|---|---|---|---|
| T2 (02/94977) | -5,74 °C | 9,66 m/s | 3.030 kW | 334 / 432 (%77) | Sağlıklı — 3 kanat ~60 A dengeli ısıttı |
| WTG14 (14/94989) | -3,43 °C | 5,37 m/s | 1.685 kW | 158 / 432 (%37) | Kısmen çalıştı — aktif olduğunda ~58–59 A |
| WTG11 (11/94986) | -6,70 °C | 10,27 m/s | 608 kW | 2 / 432 (%0,5) | `ANA457 = 1` (Off) 345/432 (%80) — buz varken kapalı |

WTG11 ayrıntı: `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\05_wtg11_analiz\wtg11_ais_states_07_09_nov_2026.csv` — sistem 420/432 pencerede `Operable` (state 3) ve buz sayaçları 7200 s dolu olmasına rağmen 345/432 pencerede `AIS SIS Operation Mode = 1 (Off)` kaldığı için ısıtmadı. 21.12.2026 canlı durumda `FM5199 (AIS SIS Sensor Subsystem invalid)` kırmızı alarmı vardı:
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\05_wtg11_analiz\wtg11_ais_enable.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\05_wtg11_analiz\wtg11_ais_enable2.png`
- `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\05_wtg11_analiz\wtg11_alarm_log.png`

### 6.6 T3 Doğrulaması (26.11.2026 – 21.12.2026)

- SCADA raporu: `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\06_t3_dogrulama\t3_scada_report.csv` → `Consumption = 39441 kWh`
- 10 dk seri: `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\06_t3_dogrulama\t3_10min_26nov_21dec.csv` (3.744 satır; 26.11.2026 00:00 → 21.12.2026 23:50) → `Σ(AIS Heating Power × 10/60) = 39.441,9 kWh ≈ 39.442 kWh`
- Görsel kanıt: `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\scada_tam_analiz\06_t3_dogrulama\t3_scada_ais_report_26nov_21dec.png`
- Fark: 1 kWh (yuvarlama; rapor kWh tam sayıya yuvarlıyor)

### 6.7 Canlı Son Durum Anlık Görüntüsü (21.12.2026 23:08)

Kaynak: `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\AIS Kontrol\son_durum.json`

- WTG09: `ERROR` — `FM5142 (AIS SIS Contactor Hub not Open)`
- WTG11: `ERROR` — `FM5199 (AIS SIS Sensor Subsystem invalid)`
- WTG13: `ERROR` — `FM1520`, `FM1521`, `FM1522` (AIS Blade 1/2/3 current interruption)
- WTG12: `OFF` — `KAPALI (Off)`, buz %100
- Diğer 10 türbin: `AUTO_WAIT` (Auto beklemede), ısıtma 0 kW
