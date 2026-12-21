# Pelit RES — Nordex Control 23.9.20 Tam SCADA Kullanım ve Analiz Kılavuzu

> **Salt Okunur (Read-Only) Güvencesi:** Tüm inceleme, Excel çıkarımı, ekran görüntüleri ve fiziki log çekimleri yalnızca **`Read mode`** üzerinden yapılmıştır. Hiçbir türbin veya AIS/alt sistem için `Start`, `Stop`, `Reset`, `Auto`, `Off`, `On`, `Edit` gibi kontrol/yazma komutları çalıştırılmamıştır.

---

## 1. Sağ Üstteki 6 Modun Karşılaştırması (Faz 1)

| Mod | Birim Sayısı | Açılan Sol Menü | Ne İçin Kullanılır? |
|---|---|---|---|
| **`MULTIPLE`** | 13 grup tipi | `Start`, `Tech.`, `Logs`, `Reports` | Aynı tipteki birimleri (`WEA.N163_5XXX`, `MFR.690V1A` vb.) toplu seçip işlem/export almak |
| **`GROUPS`** | 17 | `Start`, `Farm`, `Group`, `Monitor`, `Tech.`, `Logs`, `Reports` | Santral ve türbin grubu bazlı görünüm (`01TUR50967` + `01–14TUR`) |
| **`UNITS`** | 31 | `Start`, `Farm`, `Group`, `Monitor`, `Tech.`, `Logs`, `Reports` | Tüm grup, türbin ve alt birimlerin birleşik listesi |
| **`CWE`** | 3 | `Start`, `Farm`, `Group`, `Monitor`, `Tech.`, `Logs`, `Reports` | Santral/trafo merkezi kontrol birimi (`01CWE50967`) |
| **`MFR`** | 17 | `Start`, `Farm`, `Group`, `Monitor`, `Tech.`, `Logs`, `Reports` | Şebeke/ölçüm röleleri (`01MFR50967` + `01–14MFR`) |
| **`WEA`** | 17 | `Start`, `Farm`, `Group`, `Monitor`, **`Monitor2`**, `Tech.`, **`Service`**, `Logs`, `Reports` | Tekil türbin (ör. **T2: `02/94977 N163d`**) — **en kapsamlı menü** |

Ekran görüntüleri: [scada_tam_analiz/01_mod_karsilastirma/](01_mod_karsilastirma/)

---

## 2. `Tech.` Tam Envanteri ve Excel Çıktısı (Faz 2)

**T2 (`02/94977 N163d`)** için oluşturulan çok sekmeli Excel: [SCADA_TECH_ENVANTER.xlsx](SCADA_TECH_ENVANTER.xlsx)

- **`Analog_IO`:** `Tech. → Analog I/O` (`Page 1`–`Page 14`) birleşik tablosu
- **`Digital_IO`:** `Tech. → Digital I/O` (`Bottombox`, `Topbox (DI)`, `Topbox (DO)`, `Topbox (SIS)`, `Pitch Hub`, `WSM`) birleşik tablosu
- **`Parameters`:** `Tech. → Parameters` (`P xx.xx`) listesi
- **`AIS`:** `Tech. → AIS` 8 alt sekme (`AIS/WTG State`, `Electrics/Safety`, `Ice Detection`, `Ice Detection 2`, `Defrost`, `Enable`, `Enable2`, `Service`)
- Ekran görüntüleri: [scada_tam_analiz/02_tech_ekranlar/](02_tech_ekranlar/)

---

## 3. `Monitor`, `Monitor2` ve `Service` Ekranları (Faz 3)

- **`Monitor`:** `Overview`, `Temperature`, `Press./Sys.`, `Yaw`, `Pitch`, `Grid`, `ROTB/HYD`, `GBX`, `Cooling`, `Options`, `MV Switch`, `SSF`
- **`Monitor2`:** Ek izleme paneli
- **`Service`:** `Limitations`, `Remote Service`, `Pitch`, `Turbine`, `Misc.`, `Yaw`, `Rotor`, `Cooling`, `Lubrication`, `Options`, `FCIF`, `OLM`, `Safety`, `PWLC`, `AnaMux`
- Ekran görüntüleri: [scada_tam_analiz/03_monitor_service_ekranlar/](03_monitor_service_ekranlar/)

---

## 4. `Logs` & `Reports` Fiziki Veri Çekimi (Faz 4)

**T2 (`02/94977 N163d`)** için doğrudan SCADA'dan çekilen CSV log dosyaları ([04_fiziki_loglar/](04_fiziki_loglar/)):

| Dosya | Satır Sayısı | Açıklama |
|---|---|---|
| `t2_alarm_log.csv` | 100 | Son alarm ve durum mesajları (`FM`, `FM0`, `FE`) |
| `t2_command_log.csv` | 100 | Operatör ve uzaktan komut kayıtları |
| `t2_active_alarms.csv` | 411 | Aktif alarm görünümü |
| `t2_alarm_history.csv` | 411 | Alarm geçmişi |
| `t2_event_history.csv` | 411 | Olay geçmişi |
| `t2_fast_log.csv` | 411 | Yüksek çözünürlüklü tetikleyici / AIS / buzlanma kayıtları |

### `AIS Performance Report` Resmi NC2 Formülleri (`reports.xml`)
- **Availability of AIS Data:** `(AVAIL / RUNTIME) × 100`
- **SYSTEM_OK:** `TIMER28`
- **Released to operation:** `TIMER31` (`Not Released = TIMER01 − TIMER31`)
- **Anti-icing operation:** `TIMER32`
- **Consumption (kWh):** **`COUNT35`** (doğrudan AIS tüketim sayacı)
- **Availability (Status OK):** `(TIMER28 / TIMER01) × 100`
- **Capacity factor:** `(TIMER32 / TIMER01) × 100`
- **Time in ambient temp. limits:** `(TIMER30 / TIMER01) × 100`
- **ICE_DETECTED:** `(TIMER34 / TIMER01) × 100`
- **Mean ambient temperature:** **`UZT10CT001.av`**

---

## 5. Tek Tıkla Çalışan `.bat` Otomasyon Şablonu (Faz 5)

Saha teknisyenlerinin `.env` ile tek tıkla salt okunur veri çekmesi için: [scada_veri_cek.bat](../scada_veri_cek.bat)
