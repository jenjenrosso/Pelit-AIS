# Pelit RES — Nordex Control 23.9.20 SCADA & AIS Veri Haritası ve Kullanım Rehberi

> **Salt Okunur (Read-Only) Doğrulama Notu:** Bu doküman `01/94976 N163d` türbini üzerinde **`Read mode`** aktifken hazırlanmıştır. Hiçbir türbin, alt sistem veya AIS kontrol butonuna (`Start`, `Stop`, `Reset`, `Auto`, `Off`, `On`, `Customer Start/Stop`, `Enter`, `Edit`) kesinlikle basılmamıştır.

---

## 1. Hızlı Erişim: Türbin Menülerini Açmak

Varsayılan açılışta sağ üstteki açılır liste **`GROUPS`** (`01TUR50967`) modundadır ve sol menüde yalnızca `Start`, `Farm`, `Group`, `Logs`, `Reports` görünür.

Bir türbinin tüm teknik ve AIS ekranlarını görmek için:
1. Sağ üstteki **1. açılır listeden** `GROUPS` → **`WEA`** seçin.
2. Sağ üstteki **2. açılır listeden** ilgili türbini seçin (ör. `01/94976 N163d`).
3. Sol menüde **`Monitor`**, **`Monitor2`**, **`Tech.`**, **`Service`**, **`Logs`**, **`Reports`** butonları açılır.

---

## 2. "AIS Gerçekten Çalışıyor mu?" — Doğrulama Rehberi

[BUZLANMA_VERI_ANALIZ_REHBERI.md](../BUZLANMA_VERI_ANALIZ_REHBERI.md) ile birlikte kullanıldığında, sorduğunuz her sorunun SCADA'daki kesin karşılığı aşağıdadır:

| Analiz Sorusu | Gidilecek Ekran Yolu | Bakılacak Kesin Sinyaller / Parametreler |
| :--- | :--- | :--- |
| **1. AIS fiilen çalışıyor mu, yoksa "çalışıyor görünüp" ısıtmıyor mu?** | `Tech. → AIS → Electrics/Safety` | **`AIS Heating Power (kW)`** ve **`AIS Heater Current Blade 1/2/3 (A)`** değerlerini, **`AIS Blade 1/2/3 reference current calculated`** (`57.8 / 60.3 / 61.7 A`) ve komisyon referans parametreleri (`P 148.07–09`: `58.50 / 60.80 / 62.00 A`) ile karşılaştırın. Komut açık (`AIS Operation`) ama akım `0.0 A` ise gerçekten ısıtmıyordur. |
| **2. Kontaktör gerçekten kapalı mı / arızalı mı?** | `Tech. → AIS → AIS/WTG State` & `Electrics/Safety` | `AIS SIS Contactor Hub/MCV OCS ReqOn`, `SIS CmdOn`, **`FbOpen`**. Ayrıca `AIS SIS Contactor Hub not Open`, `Fb invalid`, `Fb Invalid And Current Flow Detected` güvenlik göstergeleri. |
| **3. Çalışması gereken koşullarda çalışıyor mu?** | `Tech. → AIS → Enable` & `Enable2` | **Dış Sıcaklık:** `MET Air Temp Outside Ch1` (`4.4 °C`), eşik `P 29.13` (**`3.00 °C`**), histerezis `P 98.18` (**`1.00 K`**), sonuç **`AIS enable outside temperature FbOn`**. **Rüzgar:** `MET Wind Speed`, eşik `P 149.10` (**`2.00 m/s`**), histerezis `P 149.11` (**`0.50 m/s`**), sonuç **`AIS enable wind speed FbOn`**. |
| **4. Otomatik çalışma neden kilitli / devre dışı?** | `Tech. → AIS → Enable2` | **`Automatic operation enable conditions`** tablosundaki `Ok?` sütununda hangi satırın yeşil olmadığını kontrol edin (ör. dış sıcaklık `> 3.00 °C` olduğu için `AIS enable outside temperature FbOn` gri ve `AIS Operation State: 2: Automatic locked`). |
| **5. Üzerinde alarm varken çalışıyor görünüyor mu?** | `Tech. → AIS → Enable` | **Internal Alarms:** `AIS Blade 1/2/3 current interruption`, `reference current deviation`, `AIS SIS Contactor MCV/Hub Failure`, `AIS current measurement PN communication error / clamp error / wire break`. **External Alarms:** `LVL Insulation Alarm while MCV On / Off`, `GRD Griderror Alarm`, `AIS SIS Sensor Subsystem invalid`. |
| **6. Buz gerçekten algılanıyor mu?** | `Tech. → AIS → Ice Detection` & `Ice Detection 2` | **WTG:** `AIS ice detection WTG active`, `THM Request AIS Blade heating`, `THM rotor ice accretion melt process / stop`, `VIB Blade moment torsion natural freq warn/high`, `P 54.17` (`1.50 m/s` rüzgar farkı). **Labkotec Nacelle Sensörü:** `MET Nacelle Ice Sensor Ice Level` (`100.00 %`), `FbOK`, `P 148.15/16` (`93% / 95%` eşikleri). |
| **7. Park halinde / günlük buz çözme (defrost) ayarı ne?** | `Tech. → AIS → Defrost` | `P 148.00` (`AIS defrost daily`: `0`), `P 148.02` (`AIS defrost park`: `1`), `P 148.03` (`AIS defrost duration`: `7200 s`), `AIS request due to defrost / park`. |
| **8. Geçmişte ne zaman çalışmış ve enerji kaybı ne olmuş?** | `Logs → Alarm Log`, `Logs → 10 min. Values` | `FE344` (*LVL Insulation Alarm while AIS On*), `FE5270` (*AIS SIS Contactor Hub Failure*), `FE1836` (*VIB Blade Moment Torsion Stop*), `FE505`, `FE608`, `FE1632` olay kayıtları ve 10 dk üretim/rüzgar/sıcaklık verileri. |

---

## 3. `Tech. → AIS` Sekme Yapısı (8 Alt Sekme)

| # | Alt Sekme | Ekran Görüntüsü | İçerik Özeti |
|---|---|---|---|
| 1 | `AIS/WTG State` | [ais_01_ais_wtg_state.png](ais_8_sekme/ais_01_ais_wtg_state.png) | `AIS System State` (`1: Deactivated`, `2: Initialization`, `3: Operable`, `4: Error`), `AIS Operation State` (`1: Off`..`6: Manual Permanent On`), `AIS Timers` (`77.88 %`), `AIS Contactor` & `WTG` durumu |
| 2 | `Electrics/Safety` | [ais_02_electrics_safety.png](ais_8_sekme/ais_02_electrics_safety.png) | Isıtıcı güç/akım (`Blade 1/2/3`), hesaplanan ve komisyon referans akımları, akım sapma/kesinti alarmları, `Power Box` sıcaklığı (`15.2 °C`), `Center Box` haberleşme ve `SIS` güvenlik süreleri (`90.00 %` maks. ısıtma yüzdesi) |
| 3 | `Ice Detection` | [ais_03_ice_detection.png](ais_8_sekme/ais_03_ice_detection.png) | WTG tabanlı buz algılama, `THM` ısıtma talebi, `CTRL StallIceDetect`, `VIB` kanat burulma frekansı uyarıları, `P 54.17/18`, `P 55.01`, `P 149.05/07/08/09` |
| 4 | `Ice Detection 2` | [ais_04_ice_detection_2.png](ais_8_sekme/ais_04_ice_detection_2.png) | **Labkotec** nacelle buz sensörü (`MET Nacelle Ice Sensor Ice Level`, `FbOK`, kablo kopuk/arıza), `P 91.00/01`, `P 148.13–17` (`93%` / `95%` eşikleri) |
| 5 | `Defrost` | [ais_05_defrost.png](ais_8_sekme/ais_05_defrost.png) | Günlük/park/manuel buz çözme durumu ve `P 148.00 / 148.02 / 148.03` parametreleri |
| 6 | `Enable` | [ais_06_enable.png](ais_8_sekme/ais_06_enable.png) | `Internal Alarms`, `External Alarms`, dış sıcaklık (`P 29.13: 3.00°C`, `P 98.18: 1.00 K`) ve rüzgar hızı (`P 149.10: 2.00 m/s`, `P 149.11: 0.50 m/s`) enable eşikleri |
| 7 | `Enable2` | [ais_07_enable2.png](ais_8_sekme/ais_07_enable2.png) | `Enable Automatic Operation` ve `Enable Manual Operation` için tüm mantıksal şartların `Ok?` kontrol matrisi |
| 8 | `Service` | *(Sol menü `Service` ayrı görüntülenmiştir)* | `Service → Limitations` ekranı: [ais_08_service.png](ais_8_sekme/ais_08_service.png) (aktif/reaktif güç kısıt nedenleri) |

---

## 4. `Tech. → Digital I/O` Alt Sekmeleri (6 Alt Sekme)

| # | Alt Sekme | Ekran Görüntüsü | Buzlanma / AIS / Isıtıcı Açısından Kritik Sinyaller |
|---|---|---|---|
| 1 | `Bottombox` | [tech_dio_1_bottombox.png](tech_dio_1_bottombox.png) | Kule taban panosu dijital giriş/çıkışları |
| 2 | `Topbox (DI)` | [tech_dio_2_topbox_di.png](tech_dio_2_topbox_di.png) | Term `67`: **`MET Nacelle Ice Sensor FbNoIceDetect`**, Term `70`: **`MET Nacelle Ice Sensor FbOK`**, Term `14`: `CCO Nacelle CW Heating FuseOk`, Term `03/10/11`: Jeneratör/dişli kutusu ısıtıcı sigortaları |
| 3 | `Topbox (DO)` | [tech_dio_3_topbox_do.png](tech_dio_3_topbox_do.png) | Term `23`: **`MET Wind SensHtr CmdOn`** (rüzgar sensörü ısıtıcısı komutu), Term `24`: `CCO Nacelle CW Heating CmdOn`, Term `02/03/04`: `GEN/GBX OilHtr CmdOn` |
| 4 | `Topbox (SIS)` | [tech_dio_4_topbox_sis.png](tech_dio_4_topbox_sis.png) | Güvenlik (`PSDI`/`PSDO`) acil stop, yaw, rotor freni ve şalt röleleri |
| 5 | `Pitch Hub` | [tech_dio_5_pitch_hub.png](tech_dio_5_pitch_hub.png) | `1/2/3_PO_K131–K133` pitch hub dijital giriş/çıkışları, akü kontaktörleri (`PIT 1/2/3 Accu Contactor CmdOn`) |
| 6 | `WSM` | [tech_dio_6_wsm.png](tech_dio_6_wsm.png) | Bu türbinde içerik boş (donanım/yapılandırma bağlı değil) |

---

## 5. Tüm Sol Menü ve Üst Sekme Özeti (`WEA` Modu)

- **Start:** `Login`, `Options` (oturum, erişim seviyesi `270`, pencere düzeni)
- **Farm:** `Overview`, `Table`, `Map` (14 türbin + `01TUR50967` genel görünüm)
- **Group:** `Overview` (`01TUR50967` → `01CWE50967` + `01MFR50967`)
- **Monitor:** `Overview` ([monitor_00_default.png](monitor_00_default.png)), `Temperature`, `Press./Sys.`, `Yaw`, `Pitch`, `Grid`, `ROTB/HYD`, `GBX`, `Cooling`, `Options`, `MV Switch`, `SSF`
- **Monitor2:** İkinci izleme ekranı
- **Tech.:** `Analog I/O` (`Page 1`–`Page 14`, [tech_00_default.png](tech_00_default.png)), `Digital I/O` (6 alt sekme), `Pitch`, `Yaw`, `RBL`, `HMI`, `Bus`, `Parameters`, `Safety`, `Alarm Prop.`, `Event Prop.`, **`AIS`** (8 alt sekme), `OLTC`, `VIB`
- **Service:** `Limitations` ([ais_08_service.png](ais_8_sekme/ais_08_service.png)), `Remote Service`, `Pitch`, `Turbine`, `Misc.`, `Yaw`, `Rotor`, `Cooling`, `Lubrication`, `Options`, `FCIF`, `OLM`, `Safety`, `PWLC`, `AnaMux`
- **Logs:** `Alarm Log`, `Active Alarms`, `10 min. Values`
- **Reports:** `Wind Farm` (`Daily / Monthly / Performance Report`), `Export`
