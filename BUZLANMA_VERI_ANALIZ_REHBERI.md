# Pelit WPP — Buzlanma / AIS: Eldeki Verilerde Nereye Bakılır, İleri Analiz İçin Ne Gerekir

Hazırlık tarihi: **21.12.2026**. Bu not, aynı klasördeki `AIS_BUZLANMA_KAYITLARI.md`
(NC2'de hangi log modülleri izlenir) ve `nordex_nc2_sinyal_katalogu.xlsx` → `AIS-Buzlanma` sayfası
(çekilebilir 55 sinyal) ile birlikte okunmalı. Aşağıdaki tüm kapsam ve sayımlar 21.12.2026'da
lokal `Santral_Raporu_Temiz` kopyası üzerinde doğrulanmıştır; veriler salt-okunur okunmuştur.

---

## 1. Eldeki veri kaynakları ve gerçek kapsamları

| Kaynak (lokal) | Kapsam / boyut | Buzlanma-AIS açısından ne verir | Bilinen tuzak |
|---|---|---|---|
| `data/santraller/10 - Pelit WPP/event.parquet` | 3.387 satır, **31.05.2026 → 23.11.2026** | Buzlanma/AIS **olaylarının zaman damgası**. `Buzlanma Kaynaklı Duruşlar` kategorisinde 20 satır; AIS emareli 7 satır (FE344 ×4, FE5270 ×3) | FE344 ve FE5270 sınıflandırmada `Türbin Arıza / Diğer`'e düşüyor (bkz. §4). `Duration` alarmın devam süresi; 39–78 saatlik değerler "78 saat durdu" demek değil. |
| `data/santraller/10 - Pelit WPP/scada.parquet` | 310.464 satır (10 dk), **01.06.2026 → 01.11.2026**, 14 türbin; kolonlar: `PCTimeStamp, Turbine, Is_Pure_Normal, ActivePower_kW, WindSpeed_ms, AmbientTemp_C` | Soğuk+düşük rüzgâr pencerelerinin sayılması, güç eğrisi sapması | **Buzlanma sezonunun soğuk dönemi dosyada yok** (veri 1 Kasım'da bitiyor; 05–17.11 olaylarının SCADA karşılığı lokalde yok). `AmbientTemp_C == 0` satırlar var: Haziran %0.2 → Eylül %4.3, Ekim %4.4 — sıfır "gerçek 0°C" değil, büyük olasılıkla eksil değerin 0 yazılması. Ekim–Kasım'da ölçülen en düşük sıcaklık 2.4°C. |
| `data/santraller/10 - Pelit WPP/imputed_with_density.parquet` | 614.880 satır (10 dk), **01.01.2026 → 01.11.2026**; `Calculated_Possible_Power_kW`, `Active Power`, `Wind Speed`, `Ambient Temp`, `Data_Source` | Buz cezasının ölçümü: aynı rüzgâr bandında `Aktif / Mümkün` oranının soğuk günlerde düşmesi | **Ocak–Nisan arası `Ambient Temp` tamamen 0** → dört aylık dönemde sıcaklık filtresiyle analiz yapılamaz. 10 dk çözünürlük, AIS ısıtma döngüsünün dakika ölçeğini ıskalar (ısıtma 15–30 dk'lık pencerelerde aç-kapa olur). |
| `daily_summary.parquet` / `daily_summary_curtailed.parquet` | 2.156 satır (türbin-gün), **01.06 → 01.11** | Buzlanmanın hangi kayıp kovasına düştüğünü görmek: `Underperf_MWh`, `Derate_Loss_MWh`, `Micro_Down_Loss_MWh`, `Event_Down/Curtail_Loss_MWh`, `Internal_Cons_MWh` | AIS ısıtma tüketimi ayrı izlenmiyor; `Internal_Cons_MWh` içinde kayboluyor. Buzlanma olayı ayrılmazsa kaybı `Underperf_MWh`'e düşüyor — Saros WTG02'de gördüğümüz "etiket yanıltıcı" senaryosunun Pelit versiyonu. |
| `icing_archive.parquet` | 3.696 satır (saatlik), **01.06 → 01.11**; `Hour_TS, temperature_2m, relative_humidity_2m, dew_point_2m, icing_risk_pct` | Kural kutusu §7.4 formülüyle meteorolojik buzlanma riski (T/RH/çiy) | ERA5 **2 m** ve santral geneli; 14 türbinin hub yüksekliği ayrı ayrı temsil edilmiyor. **1 Kasım'da bitiyor**, 07–08.11 buzlanma kümesinin hava tarafı bu yüzden doğrulanamıyor. |
| `data/ortak/forecast_snapshots.db` → tablo `forecast_snapshots` | 12.998 satır (tüm sahalar); Pelit 1.299 satır, **03.12.2026 16:00 → 16.12.2026 12:00**; kolonlar `plant_id, target_ts, icing_risk_pct, wind_speed_100m, temp_c` | Gelecek/past tahmin pencereleri için günlük buzlanma riski. Pelit'te 03–16.12 arası günlük ortalama risk **%52–94**, 12, 14 ve 15 Aralık'ta tepe **%100** | Bu bir **model riski**; AIS'in kapalı/açık olduğu hakkında bilgi taşımıyor. `temp_c` Pelit satırlarında boş (GES için doldurulmuş kolon). Yerel kopya 16.12'de kesiliyor. |
| `data/ortak/major_downtimes.db`, `manual_anomalies.db`, `curtailment_intervals.parquet`, `substation_outages.db` | — | Buzlanma duruşlarının elle/otomatik kayıtlarla çakışıp çakışmadığı (aynı saat iki kez kayıp yazılmış mı) | Elle girişlerde kategori serbest metin; "buzlanma" kelimesi farklı yazılmış olabilir |
| `views_forecast/2_Buzlanma_ve_ISG_Bakim.py` (uygulama) + `services/forecast_realization.py` | — | Buzlanma riskinin tahmine nasıl girdiği: `(Wind_Bin × Icing_Band)` realizasyon çarpanı, `≥36 örnek` empirik koşul, `min_apply_wind=0.0`, `use_icing_cal=True` | Ekran "deneysel" etiketiyle yayınlanıyor; kaynak yalnızca meteoroloji, OEM AIS verisi **hiç yok** |
| `nordex_nc2_sinyal_katalogu.xlsx` → `AIS-Buzlanma` | 55 sinyal, 7 grup | NC2'den **hangi sinyallerin çekilebileceğinin** listesi (mod, ısıtıcı akımı, buz sensörü, koşul, etki) | Sinyal adı UI'da kesilen uzunlukta yazılmış olabilir (`Ad kesik şüphesi` sütunu, 10 kayıt) |

## 2. Bugün koşabileceğin dört sorgu

Hepsi proje kökünden (`Santral_Raporu_Temiz`) çalışır; hiçbir şey yazmaz.

**a) AIS ve buzlanma emareli olaylar** — elimizdeki tek OEM kanıtı bu:

```python
import pandas as pd
ev = pd.read_parquet(r"data/santraller/10 - Pelit WPP/event.parquet")
kodlar = ["FE344", "FE5270", "FE1836", "FE1838", "FE504", "FE505", "FE1632", "FE608", "FM10002"]
secilen = ev[ev["Event"].astype(str).str.strip().str.upper().isin(kodlar)]
print(secilen[["Turbine", "Category", "Event", "Event text", "Time from", "Time to", "Duration"]])
```

**b) Soğuk + düşük rüzgâr pencereleri (buzlanma koşulu adayı)** — sıfır tuzağına dikkat:

```python
import pandas as pd
s = pd.read_parquet(r"data/santraller/10 - Pelit WPP/scada.parquet")
s = s[(s["AmbientTemp_C"] > 0) & (s["AmbientTemp_C"] <= 2.0)   # 0 = eksik veri, gerçek sıcaklık değil
       & s["WindSpeed_ms"].between(2.0, 8.0)]
print(len(s), s["PCTimeStamp"].min(), s["PCTimeStamp"].max())
```
Lokal kapsamda (Ekim–1 Kasım) bu filtre **0 kayıt** veriyor; yani elimizdeki SCADA'da buzlanma koşulu
yok — veri soğuk dönemden önce kesiliyor. Analiz için önce §5'teki P0 verisi gerekiyor.

**c) Buz cezasının ölçümü (güç oranı karşılaştırması)** — veri uzayınca kullanılacak desen:

```python
import pandas as pd
d = pd.read_parquet(r"data/santraller/10 - Pelit WPP/imputed_with_density.parquet")
for alt, ust in [(2, 4), (4, 6), (6, 8)]:
    bant = d[d["Wind Speed"].between(alt, ust, inclusive="left")]
    soguk = bant[(bant["Ambient Temp"] > 0) & (bant["Ambient Temp"] <= 2.0)]
    ilik  = bant[bant["Ambient Temp"] >= 6.0]
    or = lambda x: x["Active Power"].sum() / max(x["Calculated_Possible_Power_kW"].sum(), 1e-9)
    print(f"{alt}-{ust} m/s | soguk {or(soguk):.3f} (n={len(soguk)}) | ilik {or(ilik):.3f} (n={len(ilik)})")
```
Kasım soğuk dönemi gelince aynı tablo "AIS yetmediği durumda üretimin %kaç gittiğini" verir;
`n < 36` olan bantlarda yorum yapılmaz (kural kutusu §7.3'teki empirik örnek eşiği).

**d) Meteorolojik riskin güncel durumu** (model bazlı, AIS teyidi değil):

```python
import sqlite3, pandas as pd
con = sqlite3.connect(r"data/ortak/forecast_snapshots.db")
d = pd.read_sql("select target_ts, icing_risk_pct from forecast_snapshots where plant_id='10 - Pelit WPP'", con)
d["target_ts"] = pd.to_datetime(d["target_ts"])
print(d.groupby(d["target_ts"].dt.date)["icing_risk_pct"].agg(["mean", "max"]).round(1))
```

## 3. Veriden çıkan bulgular (21.12.2026 itibarıyla)

- **AIS'in fiilen çalıştığını gösteren tek dolaylı kayıt FE344** ("LVL Insulation Alarm while AIS On"):
  WTG06/07/09/14, 07.11 ×1, 08.11 ×2, 17.11 ×1. "AIS On" ifadesi olay metninde geçtiği için o anlarda AIS açık.
- **AIS donanım hatası var:** FE5270 "AIS SIS Contactor Hub Failure" WTG11'de iki (13.11, 15.11) ve
  WTG14'te bir kez (05.11). Bu iki türbinde ısıtma komutu gidiyor ama akım geçmiyor olabilir — kesin cevap
  `ANA477/478/479` ısıtıcı akımları ile `ANA487/488/489` referans akımlarının karşılaştırılmasıyla çıkar.
- **07–08.11 bölgesel bir buzlanma kümesi:** FE1836 "VIB Blade Moment Torsion Stop" WTG08/09/11/14 üzerinde
  15 kayıt; aynı gün dört ayrı türbin. Yanı sıra 08.11'de FE505 ×3 + FE608, 10.11'de FE1632 (14:54).
- **Bu kümenin enerji karşılığı lokalde hesaplanamıyor:** SCADA ve daily_summary 01.11'de bittiği için
  07–08.11'in 10 dakikalık üretim/rüzgâr verisi bu kopyada yok. Kayıp hesabı için sunucudaki güncel
  `scada.parquet` ya da NC2'den 10 dk export gerekiyor.
- **Aralık şu an yüksek riskli:** snapshot DB'sinde Pelit'in 03–16.12 günlük ortalama riski %52–94,
  12/14/15.12'de tepe %100. Bu meteorolojik bir uyarı; AIS davranışının bu günlerde gerçekten izlenip
  izlenmediği ayrı bir soru ve cevabı NC2'de.
- **Sıcaklık verisi güvenilmez olabilir:** Pelit SCADA'sında `AmbientTemp_C` boş değer yerine 0 yazılmış
  görünüyor (%0.2–%4.4) ve 2.4°C altına hiç inmemiş. Sıcaklığın NC2'deki hangi sinyalden (`UZT10CT001` mi
  `ANA480` mi, yoksa hub/nacelle sensörü mü) alındığı net değil — buzlanma eşiği bu sensöre bağlanacaksa
  önce bu sorunun çözülmesi gerekir.

## 4. Sınıflandırmada bilinen iki boşluk (onayını bekliyor)

1. `processing/downtime/engines/nordex.py` buzlanma kategorisini `FM1836 / FM1838 / FM608 / FM10002 / FM505 / FM1632`
   kodlarına bağlamış. **FE344 ve FE5270 eşlemede yok**, bu yüzden AIS'in kendi arızaları "Türbin Arıza / Diğer"
   içinde kayboluyor. AIS'i izlemek istiyorsak "AIS/Buzlanma Donanım" gibi ayrı bir kategori (veya mevcut
   kategoriye eklemek) mantıklı — bu bir sınıflandırma değişikliği, kural kutusuyla birlikte yaparım.
2. `services/forecast_realization.py:76` ve `:124` buzlanma koruma filtresi `"ice"` anahtar kelimesini
   **alt-dize** olarak arıyor; "MCV Class C (Serv**ice**!) Fault" (FE1209, Pelit'te 32 kayıt) buzlanma olayı
   sanılıp realizasyon eğitiminde korunuyor. Kelime sınırlı eşleşme (`\bice\b`) yeterli.

## 5. İleri analiz için gereken veriler (öncelik sırası)

| Öncelik | Eksik veri | Neden şart | Nasıl alınır | Risk / not |
|---|---|---|---|---|
| **P0** | NC2 **Olay günlüğü**, 01.11–16.12.2026, 14 türbin, **tüm mesaj sınıfları** | "AIS hangi tarihte devreye girdi, ne kadar kaldı" omurgası; bizim export yalnızca duruş odaklı | NC2 → Loglar → Event log → export (veya `sync_nordex_events.py`) | Eski olaylar NC2 tamponundan düşebilir; geciktikçe kayıp riski artıyor |
| **P0** | Pelit **10 dk SCADA**, en az 01.11–16.12.2026 | 07–08.11 kümesinin enerji karşılığı + Aralık risk günlerinin doğrulanması | Sunucudaki `scada.parquet`'ten kopya veya NC2 10-dk export | Lokal kopyada hiç yok; olmadan hiçbir buzlanma kaybı hesaplanamaz |
| **P0** | **FastLog / Trends**, 06–11.11.2026 çekirdek set: `ANA457, ANA581, ANA582, ANA490, ANA477-479, ANA486, ANA487, ANA285, ANA519, ANA524, UZT10CT001, ANA288, MDL10FS001, BHA10FE012, ANA362, ANA014` | AIS modu + fiilen ısıtma + buz tespiti aynı anda ancak burada; FE5270'li türbinlerin gerçekten ısıtıp ısıtmadığı buradan çıkar | NC2 → Loglar → FastLog → sinyal seçimi + export | **En kritik zaman baskısı burada**: FastLog saklama süresi NC2 yapılandırmasına bağlı, geçmiş gün silinmeden alınmalı |
| **P1** | AIS durum/ısıtıcı sinyallerinin **sürekli kaydı** (1–10 dk), sezon boyu | Duty cycle, ısıtma enerjisi ve AIS-öncesi/sonrası güç eğrisi karşılaştırması | `sync_nordex_events.py` benzeri bir puller ile periyodik çekim → yeni `ais_archive.parquet` | Sürekli kayıt başladıktan sonra ancak gelecek sezon için retrospektif analiz mümkün |
| **P1** | **Nem ve çiy noktası** (NC2 `ANA288`, `ANA286`) türbin bazında | Mevcut risk modeli ERA5 2 m verisine dayanıyor; hub yüksekliğinde buzlanma koşulunu türbin başına ölçmek | FastLog/10-dk setine ekle | Nem sensörü olmayan türbin olabilir; sensör envanteri çıkarılmalı |
| **P1** | `icing_archive`'ın **16.12'ye uzatılması** | 07–08.11 kümesinin hava tarafını doğrulamak ve Aralık risk günlerini modelle kıyaslamak | `services/forecast_realization.py` arşiv güncelleme akışı | Arşiv 01.11'de kesik; `req_end = bugün-2gün` kuralı nedeniyle manuel geri doldurma gerekebilir |
| **P2** | **RBL kanat momentleri** `ANA362-ANA367` + titreşim `ANA012/ANA014/ANA317` | Buz birikme hızını ve "AIS yetmedi, buz tuttu" eşiklerini üretken way ile OEM kanıtıyla tanımlamak | FastLog seti | Veri hacmi büyük; yalnızca risk pencerelerinde kaydetmek yeterli olabilir |
| **P2** | **Buz algılama sayaçları** `ANA520-ANA524`, `ANA285` | AIS tetiklenmesinin geri sayımını ve tetiklenmeyen durumları görmek | FastLog seti | Eşik değerleri OEM tarafından açıklanmalı |
| **P3** | **Komut kayıtları + Setpoint log** | AIS Auto→On/Off geçişlerinin operatör müdahalesi mi otomatik mi olduğu | NC2 Loglar | Kim/neyin değiştirdiği raporda tek başına kayıp analizi değil, ama davranış yorumu için gerekli |
| **P3** | AIS **ısıtma enerji sayacı** (kWh toplamı) | Isıtma tüketimini `Internal_Cons_MWh`'den ayırmak | Kataloğa baktım, **toplam enerji sayacı görünmüyor** — yalnızca anlık akım/güç var (`ANA477-479`, `ANA486`); NC2'de sorulacak yoksa güçten entegre edilir | Entegrasyon 1–10 dk çözünürlüğe bağlı, hata payı buna göre raporlanır |

## 6. Veri geldiğinde yapılabilecek analizler

1. **AIS duty cycle:** `ANA457/ANA581/ANA582` modundan türbin-başına "AIS kaç saat devrede, ısıtma kaç döngü,
   döngü başına kaç dakika" — kış sezonu özeti ve işletmeye rapor.
2. **Isıtma enerjisi ve iç tüketim ayrımı:** `ANA486` güçten entegre edilen kWh, `Internal_Cons_MWh` içindeki
   payın gerçek karşılığı; ısıtmanın üretimden götürdüğü ile mukayesesi.
3. **Buz cezası faktörü:** Soğuk+düşük rüzgâr saatlerinde `(Aktif / Mümkün)` oranı, AIS kapalı/açık/arıza
   gruplarına göre — mevcut `icing_band` realizasyon çarpanı yerine **OEM ölçümüne dayalı** bir çarpan
   (`use_icing_cal` bunu yiyebilir, sadece girdi değişir).
4. **FE5270 doğrulaması:** Kontaktör hatası olan WTG11/WTG14'te referans akımın ölçülen akımdan ayrışması →
   bakım önceliği ve "AIS var ama çalışmıyor" türbinlerinin listesi.
5. **Kayıp sınıflandırmasının düzeltilmesi:** Buzlanma kaynaklı kayıpların `Underperf_MWh`'ten ayrılıp kendi
   kovasına alınması (ham SCADA `Lost kWh` yasağı geçerli — hesaplama `calculators/` içinde fizik tabanlı).
6. **Erken uyarı:** Meteorolojik risk (mevcut) + NC2 buz algılama sayaçları (`ANA520-524`) birleşik bir
   "AIS'i kontrol et" alarmı; Aralık gibi yüksek riskli haftalarda işletmeyi önceden uyarır.

## 7. Netleşmesi gereken sorular

1. Pelit SCADA'sındaki `AmbientTemp_C` hangi NC2 sinyalinden geliyor (dış hava mı, hub/nacelle mi)?
2. NC2'de AIS ısıtma enerjisini toplayan bir sayaç var mı; yoksa `ANA486`'yı biz mi entegre edelim?
3. NC2 FastLog ve 10-dk verisinin saklama süreleri nedir? (06–11.11 penceresi hâlâ erişilebilir mi?)
4. WTG02'nin kalan sinyal listesi ve diğer 12 türbinin listeleri ekran olarak gelecek mi, yoksa salt-okunur
   NC2 hesabıyla sunucudan mı çekelim?
5. FE344/FE5270 için kategori kararı ve `"ice"` alt-dize filtresinin düzeltilmesi — onay veriyorsan
   kural kutusuyla (`docs/IS_KURALLARI_VE_KARAR_KUTUGU.md`) birlikte tek commit'te yaparım.

> Hatırlatma: bu klasördeki dosyalar repo dışında (`docs/_audit_notlari/nordex_nc2` yolu boşaltıldı).
> Excel'i yeniden üretmek için: `python birlestir.py` sonra `python excel_yap.py`.
> `excel_yap.py` olay sayımlarını `Santral_Raporu_Temiz\data\...\event.parquet` üzerinden salt-okunur okur;
> proje taşınırsa `excel_yap.py` içindeki `_proje_kokleri()` yolunu güncelle.
