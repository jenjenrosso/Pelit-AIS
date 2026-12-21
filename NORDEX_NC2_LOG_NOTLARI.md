# Nordex NC2 (Pelit WPP) — Sinyal / Log Kataloğu

Kaynak: NC2 `23.9.20.83ddf14` (https://10.231.77.228) → **Logs → Trends/FastLog sinyal seçimi** ekranları,
21.12.2026 tarihinde alınan 21 ekran görüntüsü (`C:\Users\mskaraoglu\Pictures\Screenshots\Screenshot 2026-12-21 10*.png`).
Ekranlar tek tek okunup `parcalar/*.csv` dosyalarına işlendi, `birlestir.py` ile birleştirildi.

## Dosyalar
| Dosya | İçerik |
|---|---|
| `nordex_nc2_sinyal_katalogu.xlsx` | **Kullanıma hazır Excel** (999 kayıt): `Özet`, `Tüm Sinyaller`, `WTG01`, `WTG02`, `Aileler`, `Hat Eşleme`, `AIS-Buzlanma`, `Olay Kodlari` sayfaları |
| `nordex_nc2_sinyal_katalogu.csv` | Birleştirilmiş katalog: `unit, id, name, si_unit` (Excel'in ham hali, makineler için) |
| `AIS_BUZLANMA_KAYITLARI.md` | AIS/buzlanma için NC2'de hangi log modülleri ve hangi kodlar izlenir |
| `BUZLANMA_VERI_ANALIZ_REHBERI.md` | Eldeki verilerde nereye bakılır, bugün koşulabilir sorgular, ileri analiz için gereken veriler |
| `parcalar/*.csv` | Ekran görüntüsü bazlı ham döküm (yeni ekran gelirse buraya eklenir) |
| `birlestir.py` | Parçaları birleştirip kataloğu ve kapsama raporunu üretir |
| `excel_yap.py` | Kataloğu Excel'e çevirir; ek olarak `Aile`, `Ad kesik şüphesi`, `AIS-Buzlanma` ve `Olay Kodlari` üretir |

Excel üretimi: `python birlestir.py && python excel_yap.py`. `Ad kesik şüphesi` sütunu, NC2 UI'ın kestiği
muhtemel satırları yapisal ipuçlarıyla işaretler (kapalı parantez / kelime ortada bitiyor) — şu an 10 kayıt;
UI kestiği piksele göre kestiği için sabit karakter eşiği kullanılamadı, bu yüzden işaretleme yalnızca bariz
vakaları yakalar, kesin doğrulama sunucudan API çekimi gerektirir.

Yeni ekran geldiğiyle: ilgili aralığın parça CSV'si `parcalar/`a eklenir, `python birlestir.py` koşülur
(mükerrer `unit+id` satırları otomatik tekilleşir, konsolda eksik ANA aralığı raporu basar).

> Kanonik konum: `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\` (21.12.2026'da buraya taşındı;
> önceki yeri `Santral_Raporu_Temiz\docs\_audit_notlari\nordex_nc2\` artık yok, ilk çıkarım yapılan
> `AppData\Local\Temp\opencode\nordex_nc2\` kopyası da geçersiz). Klasör repo dışında duruyor,
> `excel_yap.py` olay sayımları için proje kökünü `_proje_kokleri()` üzerinden bulur.

## Birim (Unit) adlandırması
NC2'de türbin adı `<WTG>WEA<seri>` biçiminde: `01WEA94976` = Pelit WTG01, `02WEA94977` = WTG02.
Yani `Turbine` alanımızdaki `WTG01` ↔ NC2 `01WEA94976`; puller tarafında eşleme tablosu gerekecek.

## Kapsama (güncel)
- **WTG01 (`01WEA94976`): 768 sinyal ile TAMAM.** ANA012–ANA768 arası 736 kayıt + listenin başındaki
  isimli (non-ANA) 32 kayıt. ANA013, ANA015–023, 025–027, 029–034, 036–041, 043, 045, 047–049, 061
  NC2 listesinde hiç görünmüyor (rezerve/iç ID) — eksik değil, listede yok.
- **WTG02 (`02WEA94977`): 231 sinyal** (baş blok + ANA012–ANA231). ANA232–ANA768 ve diğer 12 türbin bekleniyor.
- **Çapraz doğrulama:** iki türbinde ortak 230 ID kıyaslandı → **0 uyuşmazlık**. Bu karşılaştırma
  WTG01 tarafında iki OCR hatasını da düzeltti (ANA065/ANA066 "PIT 2/PIT 3 Pitchangle Blade Encoder"
  olacaktı; ANA060 zaten PIT 1 idi) ve `ANA081` adındaki UI kısaltmasını netleştirdi.
- **Kaynak uyarısı:** transcript'te UI'nın kestiği satırlar UI'daki haliyle yazıldı; UI'nın kesmediği
  satırlarda tam ad var. Sunucudan API ile çekim bunu tamamen kaldırır.

## Aile haritası (ID ön eki → anlam)
| Önek | Adet | Anlamı / örnek |
|---|---:|---|
| `ANAxxx` | 736 | PC tabanlı genel analog sinyal havuzu (PIT/YAW/MCV/OLM/TSC/THM/VIB/RBL/PLC hepsi burada) |
| `BHA10*` | 22 | Şebeke (GRD) elektriksel: gerilim L1-L2/L2-L3/L3-L1, akım L1-L3, P/Q/S, cos φ |
| `MDL10*` | 15 | MET: rüzgâr hızı (primary/backup), yön, sıcaklık, basınç, buzlanma sensörü |
| `MDK*` | 12 | Dişli kutu: yağ sıcaklığı/basınç, fren basıncı |
| `MKA*` | 10 | Generatör: sargı/rulman sıcaklıkları, devir |
| `UMC*` | 6 | İvme ölçerler (nacelle fore-aft / side-side), kule/nacelle sıcaklığı |
| `MXA*` `MKF*` `MDD*` | 4+4+4 | Hidrolik akü/basınç, konvertör/soğutma suyu sıcaklığı, ana yatak sıcaklıkları |
| `MDA*` `UZT*` `CFC*` | 2+2+2 | Jeneratör devir (DTR), dış hava sıcaklığı ch1/ch2, topbox sıcaklığı |

## NC2'nin varsayılan seçtiği 17 sinyal (Show kutusu işaretli gelenler)
Rüzgâr + güç + titreşim çekirdeği; NC2 kullanıcılarının günlük izleme seti:
`BHA10CE011/012/013` (gerilimler), `BHA10CE021/022/023` (akımlar), `BHA10FE011/012/013` (S/P/Q),
`BHA10FE021` (cos φ), `BHA10FE022` + `ANA012` (nacelle ivme ampl.), `MDK20DP001` (CTRL wind speed diff.),
`ANA014` (nacelle ivme filtre), `MDL10FS001` (MET wind speed), `MDL10CS011` (MET wind speed primary).

## Bizim hat için anlamı (Pelit registry karşılıkları)
`config/plant_registry.yaml` Pelit için `WindSpeed_ms` / `ActivePower_kW` / `Rotor_Speed` bekliyor. NC2 karşılıkları:

| Bizim kolon | NC2 sinyal ID | Not |
|---|---|---|
| `WindSpeed_ms` | `MDL10FS001` (veya `MDL10CS011` primary) | `ANA377` / `ANA686` = WindEstimator; 3dk/30sn ort. `ANA291`–`ANA297` |
| `ActivePower_kW` | `BHA10FE012` | `ANA267` MCV toplam, `ANA384` YAW Active Power |
| `Rotor_Speed` | `ANA024` (DTR Rot Speed) | jeneratör devri: `MKA10CS001` / `MDA10CS001` |
| sıcaklık | `UZT10CT001` (+`ANA480` ch2) | hub/transformer sıcaklıkları da mevcut |
| rüzgâr yönü / yaw | `MDL10FG001`, `MDL20CG001`, `MDL20FG011` (cable twist) | |
| pitch | `ANA060/065/066` (blade encoder), `ANA072–074` (setpoint) | PIT durum/kelimeleri `ANA054`–`ANA059` |
| **güç kısıtı (curtailment)** | `ANA360` / `ANA756` (TSC GridActPwr Limit ID Cause), `ANA660`–`ANA669` (OLM limitleri), `ANA114`, `ANA381` | `daily_summary_curtailed` hattı için doğrudan OEM kanıtı |
| durum | `ANA085` (TSC WTG Operatingstate), `ANA107` (Systemstatus) | event kaydının teyidi için |
| buzlanma | `ANA285` (ice level), `ANA517`–`ANA524` (ice detection timer), `ANA477`–`ANA489` (buz önma ısıtıcı akımı) | `icing_archive` beslemesi |
| titreşim / kanat yükü | `ANA012/014`, `ANA317`, `ANA362`–`ANA367` (RBL flap/edge moment), `ANA469`–`ANA508` (VIB) | edgewise/vibrasyon kaynaklı kayıp analizi |

Not: son üç satır bizim mevcut hattımızda **olmayan** veriler — NC2 poller'ı kurulursa kayıp sınıflandırması
(özellikle "underperformance" kovuğu) OEM tarafından doğrulanabilir hale gelir.

## Eksikler / sonraki adım
1. WTG02'nin kalan ~537 sinyali (ANA232–ANA768) ve diğer 12 türbinin listeleri (ekran geldikçe parça CSV'ye eklenir).
   Son partta gelen 12 ekranın 5'i sohbete boş düştü (görsel limiti), 7'i işlendi — o 5 ekran tekrar atılırsa eklenir.
2. NC2'nin gerçek **Logs** modülü (Event log / Fast log / Setpoint log / Command log / Alarm history / TenMin)
   henüz ekran olarak görülmedi — event.parquet'ni besleyen asıl kaynak bu; keşfi oturum açıldıktan sonra
   `services/...` uçlarından yapılacak (`main/eventLog.js`, `main/fastLog.js`, `main/setpointLog.js`,
   `main/commandLog.js`, `main/alarmHistory.js`, `main/tenMin.js` modülleri `main/files.js` manifestinde doğrulandı).
3. Ekran OCR'ı yerine sunucudan doğrudan çekim: salt-okunur hesap + `requests` ile aynı katalog
   kesiksiz `Name` değerleriyle alınabilir (uzun adlar UI'da kesildiği için mevcut CSV'de eksik harfli).
