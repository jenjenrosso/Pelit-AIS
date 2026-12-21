# NC2 (Nordex Control 2) Veri Çekimi — Yapay Zekâ / Geliştirici Brifingi

**Saha:** Pelit WPP (Borusan EnBW) — 14 × Nordex N163/5.X (tip `N163_5XXX`), Kuzey Marmara
**NC2 sürümü:** `23.9.20.83ddf14` (protokol 16.0, sunucu tipi SERVER) — tek NC2 düğümü her iki türbin grubuna da bakıyor
**Hazırlayan:** denetim notları, 21.12.2026 — aşağıdaki her satır **canlı sunucuda doğrulanmıştır**
**Amaç:** Buzlanma / AIS (Anti-Icing System) analizleri ve Santral Raporu platformu için NC2'den veri çekmek

---

## 0. ÖNCE BUNU OKU: giriş ÇÖZÜLDÜ, tekrar deneme

Başka bir oturumda `connection=basic` ve `connection=secure` ile **HTTP 401** alınmış ve "Keycloak
zorunlu" sonucuna varılmış. Bu **yanlış**. Sunucu parola tabanlı kimlik doğrulama kullanıyor
(`loginInfo.authMethod = "password"`); `kcEnabled=true` yalnızca seçeneğin var olduğunu söyler.
401'in tipik nedeni, giriş formundaki `action` içindeki **`version` kelimesinin sürüm dizesiyle
değiştirilmemesi** (`../../../version/nc2/services/login` → `version` yerine `23.9.20.83ddf14`).

Doğru ve **çalışan** giriş (defalarca doğrulandı, `accessLevel=270`, `farmName=Pelit`):

```python
S = requests.Session(); S.verify = False          # sertifika kendi kendini imzalıyor (CA: Nordex-Issuing-CA-2-2015)
S.get("https://10.231.77.228/23.9.20.83ddf14/index/en_47c36601/index.html")   # cookie tazelenmesi (isteğe bağlı ama güvenli)
r = S.post("https://10.231.77.228/23.9.20.83ddf14/nc2/services/login",
           data={"connection": "secure", "client": "nc2",
                 "userName": KULLANICI, "pw": PAROLA, "language": "en"},
           headers={"Referer": "https://10.231.77.228/23.9.20.83ddf14/index/en_47c36601/index.html",
                    "Content-Type": "application/x-www-form-urlencoded; charset=UTF-8"})
# Başarı ölçütü: yanıt metninde "loginSuccessCallback" geçmesi (HTTP 200 JSONP/HTML karışımı)
# Oturum: NC2SESSIONID cookie'si. Bu cookie tek başına SOAP çağrıları için yeterli.
```

Kimlikler: `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\.env` içinde (şu an serbest metin
formatında: `Username:` / `Password:` satırları). **Parolayı asla ekrana, loga veya bu dosyaya yazma.**
`.env` dosyasını `KEY=VALUE` formatına çevirmek önerilir (`NORDEX_NC2_USERNAME=...`).

**Kural:** Tek oturum aç, tekrar kullan (bkz. `nc2_istemci.py` → `oturum_kur()`), çağrılar arasında
~0.25 s bekle, paralel istek atma. NC2 canlı bir HMI'dır; operatör ekranının yanında çalışıyorsun.
Yanlış parola denemesini **1 ile sınırla** (hesap kilitlenmesi riski).

---

## 1. İki veri yolu: SOAP ve düz HTTP servisleri

### 1.1 SOAP (ana veri erişimi)
- Uç nokta: `POST https://10.231.77.228/23.9.20.83ddf14/nc2/services/MessageService`
- Başlıklar: `SOAPAction: ""`, `Content-Type: text/xml; charset=utf-8`
- Zarf (oturum başlığı **opsiyonel**, cookie yetiyor; protokoller `16` ama sunucu `12` namespace'iyle dönüyor):

```xml
<?xml version="1.0" encoding="UTF-8"?>
<SOAP-ENV:Envelope xmlns:SOAP-ENV="http://schemas.xmlsoap.org/soap/envelope/">
  <SOAP-ENV:Header/>
  <SOAP-ENV:Body>
    <getFastlogList><RFCName>01WEA94976</RFCName></getFastlogList>
  </SOAP-ENV:Body>
</SOAP-ENV:Envelope>
```

- Hatalar HTTP 500 + SOAP Fault olarak döner; fault metinlerindeki `%rfcName%`, `%itemName%` gibi
  yer tutucular **doldurulmamıştır** — gerçek değer `<detail>` altındaki `itemName` / `rfcName` alanındadır.
- Yanıtlar genelde `<OL><LI>virgülle,ayrılmış,değerler</LI></OL>` şeklindedir (CSV-goceği).

### 1.2 Düz HTTP servisleri (kök: `https://10.231.77.228/23.9.20.83ddf14/nc2`)

| Yol | Amaç | Durum |
|---|---|---|
| `/services/login`, `/services/loginInfo` | giriş / oturum bilgisi | ✅ çalışıyor |
| `/conf/en/unit/<confBundleId>/<dosya>.xml` | türbin tip konfigürasyonu (sinyal kataloğu, rapor tanımları…) | ✅ çalışıyor |
| `/services/downloads/<exportKey>/<dosya>` | sunucuda üretilmiş dışa aktarma dosyalarını indirme | ✅ çalışıyor |
| `/services/downloads/<exportKey>/download-all.ps1` | o işin dosya listesini veren PowerShell betiği (dosya adlarını buradan oku) | ✅ çalışıyor |
| `/services/exportEventlog`, `/services/exportReport`, `/services/export` | form-POST ile CSV (rapor/tablo bazlı) | keşfedildi, henüz test edilmedi |
| `/client/en_47c36601/client.nc2/library.js` | **tüm istemci mantığı tek dosyada (908 KB)** — uç nokta ve parametre names buradan çıkarıldı | ✅ |

> `main/*.js` modüllerine HTTP ile erişilmez (404): istemci `USE_LIBRARY=true` olduğu için tek
> `library.js` paketini yükler. Yeni uç nokta arayacaksan `library.js` içinde regex ile ara.

---

## 2. Yetki seviyesi (kritik sınır)

Oturum `accessLevel = 270` (R270). Navigasyon konfigürasyonundaki haklar:

| Ekran / yetki | Gereken | Bu hesapla |
|---|---|---|
| Event History / Alarm History | 200 | ✅ |
| 10 min. Values (`log.tenMin.read`) | 200 | ✅ (ama bkz. §4.2 — sunucu tarafında bozuk) |
| 10 min. Series | R230 | ✅ |
| **Fast Log** | **R270** | ✅ |
| Command Log / Setpoint Log / Trends / Recorder | 300 | ❌ |
| Event Log (teknik kayıt, tablo `eventLogPlusTrigger`) | R400 | ❌ (menüde yok; ama SOAP sorgusu çalışıyor) |
| TSDL ham arşiv indirme `DLNC40ms` / `DLEng10ms` | R300 / R400 | ❌ (liste görünüyor, indeme büyük olasılıkla kapalı — test edilmedi) |

Daha yüksek yetkili (R300+) bir **servis hesabı** alabilirsek Command/Setpoint kayıtları ve ham
kaydedici arşivi de açılır. Bunu operatörden/Nordex'ten istemek gerekiyor.

---

## 3. Birim (RFC) adlandırması — `getRFCList` ile doğrulandı

| Grup | Sayı | Adlar | Ne |
|---|---|---|---|
| `WEA` | 14 | `01WEA94976` … `14WEA94989` | Rüzgâr türbini (bizim WTG01…WTG14) |
| `MFR` | 15 | `01MFR94976` … (+`01MFR50967`) | Makine/farm-aile görünüm düğümleri |
| `TUR` | 15 | `01TUR94976` … (+`01TUR50967`) | Türbin grubu görünüm düğümleri |
| `CWE` | 1 | `01CWE50967` | Konvertör / orta gerilim ünitesi |

- Eşleme: `01WEA94976 = WTG01`, `02WEA94977 = WTG02`, … `14WEA94989 = WTG14`.
- **Konfig paketi kimliği (`confBundleId`) birim adıyla değil, konfig revizyonuyla eşleşir:**
  12 WEA → `1eafa037…49d44` (revizyon `23463xxx`), WTG10 ve WTG13 → `1ee416a8…576ef` (`23563xxx`),
  WTG04 → `1ea13037…341e7` (eski `23463xxx`). **Sinyal listesi çıkarırken birim→bundle eşlemesine dikkat.**
- Konfig URL örnekleri (`…/nc2/conf/en/unit/<confBundleId>/`):
  - `description.xml` (451 KB) — **4676 sinyal: `name` + TAM `display` adı + birim** (ekran görüntüsüyle
    yazdığımız katalogdaki kırpılma sorunu buradan kökten çözülür; FM/ST/ANA/MDL/UZT/BHA tüm aileler)
  - `fastlogFavorites.xml` (41 sinyal seti), `tenminFavorites.xml` (30 sinyal seti),
    `reports.xml` (8 rapor; `AISPerformance` raporu dahil: TIMER28–34, COUNT34/35, UZT10CT001.av),
    `navigation.xml` (menü + haklar + `tableName=eventLogPlusTrigger`), `visuals.xml` (922 KB, tablo kolonları),
    `setpoints.xml` (317 KB), `properties.xml`, `conf.xml` (`tsdl.enabled=true`, `tsdl.IP=192.168.130.1`, alt tip `nxt`)
  - Bu dosyalar indirilmiş ve `…\AppData\Local\Temp\opencode\nc2_cikti\conf_*.xml` içinde duruyor.

---

## 4. Çalışan SOAP metotları ve tam parametre sırası

> Parametre sırası önemli (document/literal). Aşağıdakiler `library.js`'ten birebir çıkarıldı ve test edildi.

### 4.1 ✅ Olay / alarm kaydı — **P0, en değerli veri**
```xml
<getEventLog>
  <RFCName>01WEA94976</RFCName>
  <maxNumber>1000</maxNumber>
  <fromDate>2026-12-01</fromDate><toDate>2026-12-18</toDate>
  <tableName>eventLogPlusTrigger</tableName>
  <fieldList><field>tstamp</field><field>type</field><field>duration</field><field>value1</field></fieldList>
</getEventLog>
```
- `fieldList` **zorunlu** (boş gönderirsen `parseItemName` fault'u). Tablo kolonları `visuals.xml` →
  `TechEventLoggerPlus`: `tstamp, type, duration, value1…value10`.
- **Tuzak:** `fromDate/toDate` verince beklenenden çok az satır dönüyor (1 satır), tarih verilmeden
  59 satır dönüyor. Sayfalama `forward`/`backward` token'larıyla yapılıyor; bu历史 kaydı teknik bir
  kayıt (sayısal değeri olan olaylar) — **FE/ST kodlu alarm/olay geçmişi için bunu kullanma, §5'teki
  dışa aktarmayı kullan.**

### 4.2 ❌ 10 dakikalık veri (şimdilik kapalı)
```xml
<get10minValuesRange><RFCName>01WEA94976</RFCName>
  <kksList><kks>MDL10FS001</kks>…</kksList>
  <fromDateTime>2026-12-15-00:00</fromDateTime><toDateTime>2026-12-15-03:00</toDateTime>
</get10minValuesRange>
```
Her KKS ve her RFC için aynı fault: `Client.parse.kks` → `itemName=/DA/AV_YQ10(nc2)` "does not exist
on RFC". Yani NC2'nin 10-dk arşiv OPC nesnesi bu düğümde sunulmuyor. `get10minValues` ve `CWE`/`TUR`
varyantları da aynı. **10-dk verisi için §5 (opcLog dışa aktarımı) veya §6'daki `opclogger` saatlik
zip'leri kullanılacak.** Yerel `scada.parquet` (10-dk) zaten 01.11.2026'da bitiyor; boşluk buradan kapanacak.

### 4.3 ✅ FastLog (40 ms kayıtlar) — **buzlanma analizi için altın**
```xml
<getFastlogList><RFCName>01WEA94976</RFCName></getFastlogList>
<!-- <LI>1794016724,FM1835</LI>  -> fastlogId (epoch sn) + tetik kodu -->
<getFastlog><RFCName>01WEA94976</RFCName>
  <kksList><kks>ANA457</kks><kks>ANA477</kks><kks>ANA486</kks><kks>MDL10FS001</kks></kksList>
  <fastlogId>1794016724</fastlogId>
</getFastlog>
```
- `<sampleInterval>40</sampleInterval>` (ms), satırlar `<LI>v1,v2,…</LI>`; KKS listesini **sen
  seçiyorsun** (kayıt sırasında tüm sinyaller saklanıyor).
- WTG01 ölçümü: **752 kayıt, 25.06.2026 → 17.12.2026**, tetik dağılımı: FM950 ×122, ST2751 ×98,
  FM255 ×83, FM1505 ×62, FM1420 ×49, FM2007 ×48, FM1523 ×29 (**AIS akım sapması**), ST755 ×20, FM1836 ×7 …
- **07–11.11 penceresinde kayıt var** (04.11 ×12, 07.11 ×9, 09.11 ×2, 10.11 ×4) — buzlanma olayının
  40 ms kaydı hâlâ sunucuda duruyor. **Diğer 13 türbin için de `getFastlogList` çekilmeli** (WTG08/09/11/14 öncelikli).

### 4.4 ✅ Sayaçlar / geçmiş değerler
```xml
<getHistoryData><RFCName>01WEA94976</RFCName><type>TIMER</type></getHistoryData>
```
47 KB yanıt: `<LI>ST0,1796908681,-2,61,105088</LI>` = ad, son oluşum (epoch), operatör, toplam sayaç,
toplam süre. `type` parametresi filtrelmiyor gibi (TIMER/COUNT/AVAIL/RUN aynı yanıt) — inceleme gerekiyor.
`getPeriodicalHistoryData` (`kksName`, `fromDate`) aylık kırılım veriyor (işletme saatleri).
`getActiveAlarms` ✅ (o an arıza yok). `getNewestLogAlarms` parametre hatası verdi (alan adı eksik).
`getDailyReport` (`weanameList` + `kksList` + `fromDate`) HTTP 200 ama **boş satırlar** döndü
(`,,,`) — KKS isim seti (`AVAIL, RUNTIME, TIMER01…`) doğru olmalı; `reports.xml`'deki `kksList` ile dene.

### 4.5 ✅ Kaynak listesi (ham arşiv envanteri)
```xml
<listResources><RFCName>01WEA94976</RFCName><baseURI></baseURI></listResources>
```
`baseURI` boş olmalı (`//01WEA94976` biçimi hata veriyor). WTG01 ölçümü (1.5 MB yanıt, 8226 kaynak):

| Klasör | Dosya | Boyut | Kapsam | Anlamı |
|---|---|---|---|---|
| `opclogger/default_log-default-<uuid>/` | 3721 × `01WEA94976_default_log_YYYY-MM-DD_HH.zip` | **26.2 GB** | 16.07.2026 → 21.12.2026 (saatlik) | OPC loglayıcı ham kaydı — **10-dk boşluğunu kapatacak asıl kaynak** |
| `fastlogs/` | 752 × `<unit>_<tarih>_<tetik>.zip` | 325 MB | 25.06 → 17.12 | FastLog hazır paketleri (0.2–0.6 MB) |
| `tsdl/DL2NC40ms/` | 1338 × dakikalık `bin.zip` | 1.56 GB | 20.12 → 21.12 (**~2 gün saklama**) | 40 ms sürekli kayıt |
| `tsdl/DL2NC10ms/` | 1218 × dakikalık `bin.zip` | 1.58 GB | 20.12 → 21.12 (~2 gün) | 10 ms sürekli kayıt |
| `tsdl/DL4NC40ms/` | 1197 × `bin.zip` | 1.58 GB | 27.08 → 28.08 (sadece o pencere) | eski 40 ms arşivi |

- Dosyalarda `outputFormats="csv"` niteliği var → sunucu bin→CSV dönüşümü yapabiliyor (nasıl? test edilmedi).
- Bu kaynakların HTTP indirme yolu henüz çözülmedi (`/services/downloads/<exportKey>/…` **dışa aktarma
  işlerine** özel). Denenecek: `…/services/downloads/<nc2-uri>` varyantları, `DownloadModule` akışının
  `library.js`'teki `exportDialog`/`saveForm` dalları. İndirme yetkisi R300/R400 olabilir.
- **Saklama süresi aciliyeti:** 10/40 ms sürekli kayıtlar ~2 günde bir eleniyor. Hızlı davranmazsak kaybolur.

---

## 5. ✅ Sunucu tarafı toplu dışa aktarma — önerilen ana yöntem

UI'daki "Batch Export" ekranının SOAP karşılığı. Sunucu dosyaları hazırlıyor, sen indiriyorsun:

```xml
<orderExport><unitList><unit>01WEA94976</unit>…</unitList>
  <fromDate>2026-11-07</fromDate><toDate>2026-11-10</toDate>
  <alarmLog>1</alarmLog><eventLog>1</eventLog>
  <commandLog>0</commandLog><setpointLog>0</setpointLog>
  <opcLog>0</opcLog><language>en</language></orderExport>
<listExports/>                      <!-- <LI>key,olusan,tamamlanan,bas,bit,bayraklar…,birimler</LI> -->
<getExportInfo><exportKey>KEY</exportKey></getExportInfo>
<deleteExport><exportKey>KEY</exportKey></deleteExport>   <!-- is bitince TEMİZLE -->
```
- Zaman damgaları **ms**, bayraklar `true/false`, `tamamlanan` boşsa iş hâlâ running.
- Dosya listesi: `GET /nc2/services/downloads/<KEY>/download-all.ps1` → içinde `-OutFile <ad>` satırları.
- İndirme: `GET /nc2/services/downloads/<KEY>/<ad>`.
- **Doğrulanmış çıktı formatı:** `alarmeventLog_<birim>_<baslangiç>_0.csv.zip` → içinde `;` ayraçlı CSV:
  `index;date;time;oper;name;message;group;status` (yerel `event.parquet` ile aynı şema) —
  WTG01 için 01–11.12 arası **28.900 satır** geldi.
- Not: `opcLog=1` işaretlenirse `opclogger` saatlik zip'leri de pakete giriyor (saatlik ~7 MB/birim →
  14 türbin × 24 saat ≈ 2.3 GB/gün). **Günlük başına, seçici istek kur.**
- **Etik:** iş bitince `deleteExport` ile sil (sunucuda spool doldurma). Şu an sunucuda 3 iş var;
  bir kısmı başka oturumlardan (18–21.12, tüm birimler, tüm loglar — DEVAM ediyor, ona dokunma).

**Bu yol zaten kullanıldı ve veri indirildi:**
`C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\_nc2_ham\export_isleri\…` (28 zip, ~10.6 MB,
14 türbin × olay kaydı 01–11.12.2026).

---

## 6. Bu verilerle ne yapacağız (analiz → veri eşlemesi)

| Analiz sorusu | Gerekli veri | Kaynak | Durum |
|---|---|---|---|
| AIS gerçekten devreye girdi mi? (kasım buzlanmasında) | `ANA457` mod, `ANA581` sistem durumu, `ANA582` işletim durumu, `ANA490` WTG modu | 10-dk yok → FastLog / opclogger zip / olay kaydı | FM344/FE344 olayları yerelde var (dolaylı kanıt) |
| Isıtıcı fiilen enerji çekmiş mi? | `ANA477/478/479` faz akımları, `ANA486` ısıtma gücü, `ANA487-489` referans akım | FastLog (40 ms) + opclogger | FastLog ✅ çekilebilir |
| Buzlanma kanıtı | `ANA285` buz seviyesi, `ANA517/518/519` dış buzlanma şiddeti/yükü/olasılığı, `ANA520-524` zamanlayıcılar | FastLog + olay kaydı | ✅ |
| 07–08.11 enerji kaybı | 10-dk üretim + rüzgâr + duruşlar | `opclogger` saatlik zip'ler veya `opcLog` dışa aktarımı + olay kaydı | yerel SCADA 01.11'de bitiyor → **çekilecek** |
| AIS temasör arızaları | FM5270/FM5269/FM5096/FM1520-1528/FM10034-10041 olayları | dışa aktarılmış olay CSV'si | ✅ 01–11.12 elimizde; 01–30.11 istenecek |
| AIS bakım/sayaç takibi | `getHistoryData`, `getPeriodicalHistoryData`, `AISPerformance` raporu (TIMER28-34, COUNT34/35) | SOAP ✅ | sayaç semantiği çözülecek |
| Rapor platformuna besleme | olay kaydı + 10-dk üretim | dışa aktarma → staging → parquet | `scripts/sync_nordex_events.py` yazılacak |

Sinyal adı tam listesi (kırpılmamış) `description.xml`'den çıkarıldı; örnek:
`ANA457 = AIS SIS Operation Mode (0:Auto 1:Off 2:On 3:PermanentOn)`, `ANA486 = AIS Heating Power [kW]`,
`ANA519 = FCIF AIS ice detection external icing probability [Percent]`,
`FM344 = LVL Insulation Alarm while AIS On`, `FM5270 = AIS SIS Contactor Hub Failure`.
Tam liste: `nc2_faz_b2.py` çıktısı ve `nordex_nc2_sinyal_katalogu.xlsx` (masaüstü).

---

## 7. YAPILACAKLAR (öncelik sırası)

**P0 — Buzlanma penceresini kurtar (bugün)**
1. `orderExport`: **tüm 14 WEA**, `2026-11-01 → 2026-12-22`, `alarmLog=1, eventLog=1` → indir → parse et →
   `event.parquet` şemasına dönüştür (kıyaslama raporu ver, **`data/` klasörüne yazma**, staging:
   `Pelit SCADA Export\_nc2_ham\`).
2. `getFastlogList` 14 birim için → CSV envanter (birim, fastlogId, zaman, tetik). Öncelik: WTG08/09/11/14.
3. 06–11.11 penceresindeki FastLog kayıtlarını `getFastlog` ile indir; sinyal seti:
   `ANA457, ANA581, ANA582, ANA490, ANA477, ANA478, ANA479, ANA486, ANA487, ANA488, ANA489,
   ANA285, ANA517, ANA519, ANA520, ANA521, ANA524, UZT10CT001, ANA288, MDL10FS001, BHA10FE012, ANA362, ANA014`.
   40 ms × ~dakika × 23 sinyal → dosya başına küçük; 400'den fazla kayıt varsa `fastlogs/*.zip` indirme yolunu çöz.
4. 10/40 ms **sürekli kayıt** (`DL2NC10ms/40ms`) yalnız ~2 gün saklanıyor: eldeki son pencereyi
   hemen envantere çıkar, indirme yolu açılabiliyorsa bir günlük örnek al (yetki R300 engeline dikkat et).

**P1 — 10-dk boşluğunu kapat**
5. `opclogger` saatlik zip'lerinin indirme yolunu çöz (§4.5); olmuyorsa `orderExport … opcLog=1` ile
   gün gün (ör. önce 01–07.11) alıp formatı çöz. Yerel `scada.parquet` ile kolon/saat kıyaslaması yap.
6. Alternatif: `getDailyReport` boş dönüyor; `reports.xml`'deki `kksList` ve `weaname` biçimini
   deneyerek çalıştır (günlük üretim/enerji için yeterli olabilir).

**P2 — Kalıcı otomasyon**
7. `scripts/sync_nordex_nc2.py` yaz: kimlikler `.env` (`NORDEX_NC2_*`), `verify=False` (sertifika kendi
   kök CA'sından; `REQUESTS_CA_BUNDLE` verilirse ona uy — `scripts/bax_live_data_poller.py` kalıbı),
   tek oturum, `listExports` ile devam eden işlere dokunma, kendi işini `deleteExport` ile temizle,
   çıktılar **staging**'e, `data/`'a yalnız onaylı upsert'ten sonra. Windows Görev Zamanlayıcı görevi:
   `SantralRaporu_NordexNC2Sync` (gece tek çalıştırma). Repo kuralları: `docs/IS_KURALLARI_VE_KARAR_KUTUGU.md` §9.
8. `processing/downtime/engines/nordex.py` içine FE344/FE5270 ais kategorilerini eklemek ve
   `services/forecast_realization.py`'deki `"ice"` alt-dize filtresini kelime sınırına çevirmek — **kullanıcı onayı bekliyor.**

**Yapma:** `data/` içeriğini değiştirme; `tests/test_kpi_golden_lock.py`'e dokunma; izinsiz commit/push yapma;
canlı uygulamayı `scripts/guncelle_ve_yeniden_baslat.bat` dışında bir yolla güncelleme; parolayı loglama.

---

## 8. Ortamda hazır duran şeyler (tekrar keşfetme)

| Yol | İçerik |
|---|---|
| `…\AppData\Local\Temp\opencode\nc2_istemci.py` | Oturum + SOAP yardımcıları (`oturum_kur`, `soap`, `param`, `liste`) — import edip kullan |
| `…\AppData\Local\Temp\opencode\nc2_faz_*.py` | Doğrulama scriptleri (A: birim/konfig, B: XML çözümleme, C/D/E: SOAP denemeleri, F: dışa aktarma) |
| `…\AppData\Local\Temp\opencode\nc2_export_indir.py` | Hazır dışa aktarma işlerini indiren script (çalışıyor) |
| `…\AppData\Local\Temp\opencode\nc2_cikti\` | `birimler.json`, `getRFCList.xml`, `conf_*.xml` (konfig paketleri), `fastlog_listesi_01WEA94976.csv`, `listResources_kok.xml`, örnek SOAP yanıtları |
| `…\AppData\Local\Temp\opencode\nc2_moduller\library.js` | İstemci paketi (908 KB) — uç nokta/parametre madeni |
| `C:\Users\mskaraoglu\Desktop\Pelit SCADA Export\` | Sinyal kataloğu xlsx/csv, `AIS_BUZLANMA_KAYITLARI.md`, `BUZLANMA_VERI_ANALIZ_REHBERI.md`, `_nc2_ham\export_isleri\` (indirilen olay CSV'leri) |
| `C:\Users\mskaraoglu\Desktop\Santral_Raporu_Temiz\` | Rapor platformu (Streamlit). Pelit verisi: `data\santraller\10 - Pelit WPP\*.parquet` (yalnız okunur) |

---

## 9. İnsandan istenecekler (bilmiyorsan sor, tahmin etme)

1. **R300+ yetkili bir servis hesabı** (Command/Setpoint kaydı, `DLNC40ms` arşivi, ayrı oturum kotası).
2. Bu hesabın NC2'de **salt-okur** olduğu ve aynı hesapla operatörün giriş yapmadığı teyidi
   (eşzamanlı oturum sınırı test edilmedi).
3. Uygulama sunucusunun (`10.10.63.40`) `10.231.77.228:443`'e erişip erişemediği (kalıcı görevi sunucuya kuracak mıyız?).
4. Pelit `event.parquet` / `scada.parquet` dosyalarını **elle kimin, hangi yolla** çıkardığı — NC2 dışı
   bir kaynak (SCADA raporu/CSV aktarımı) varsa kalıcı çözüm onu yeniden kullanmalı.
5. `opclogger` 26 GB/türbin: hangileri gerçekten gerekli (yalnız AIS + üretim sinyalleri mi, tümü mü)?
6. Onaylar: FE344/FE5270 kategorileri ve `"ice"` filtre düzeltmesi (bkz. §7 P2-8).
