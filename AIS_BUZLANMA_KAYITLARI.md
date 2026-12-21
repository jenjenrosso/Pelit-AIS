# Pelit WPP — AIS (buzlanma önleme) ve buzlanma durumları: hangi kayıtlar izlenir?

Hazırlayan: denetim notları, 21.12.2026. Sinyal ID'leri `nordex_nc2_sinyal_katalogu.csv`
(NC2 23.9.20.83ddf14 sinyal seçimi ekranları) üzerinden doğrulanmıştır; olay kodu sayımları
lokal `data/santraller/10 - Pelit WPP/event.parquet` dosyasından salt-okunur okunarak alınmıştır
(kapsam 31.05.2026 – 23.11.2026). Kullanıma hazır liste: aynı klasördeki Excel, **`AIS-Buzlanma`**
ve **`Olay Kodlari`** sayfaları.

> Bu not "hangi NC2 kaydı izlenir" sorusuna cevap verir. **Eldeki verilerde nereye bakılır, hangi
> sorgular bugün koşulur ve ileri analiz için hangi veriler gerekir** sorularının cevabı aynı klasördeki
> `BUZLANMA_VERI_ANALIZ_REHBERI.md` dosyasındadır.

Kapsam uyarısı: bu sinyal ve kod seti **yalnızca Pelit** için geçerli — filodaki tek Nordex sahası Pelit
(digerleri Vestas / Gamesa / GE). AIS donanımı ve NC2 kodları OEM'e özel, o yüzden başka sahaya genellenemez.

## 1. Kısa cevap: izlenecek dört NC2 kaydı

| NC2 modülü | Ne verir | AIS/buzlanma için neden gerekli |
|---|---|---|
| **Loglar → Olay günlüğü (Event log)** | FMID/FE kodlu olaylar, başlangıç-bitiş, mesaj sınıfı | AIS devreye girme/çıkma, buz tespiti ve buz kaynaklı duruşların **zaman damgası**. Şart: **tüm mesaj sınıfları** (Info dâhil) export edilsin; bizim mevcut `event.parquet`'imiz duruş odaklı olduğu için "AIS On" gibi bilgi mesajlarını içermiyor |
| **Loglar → FastLog / Trends** | Yüksek örneklemeyle sinyal kaydı (seçilebilir sinyal listesi) | AIS'in **modunu ve fiilen ısıtıp ısıtmadığını** gösteren tek kaynak. Olay günlüğü "AIS devrede" demez, sadece sonuç üretir |
| **Loglar → 10 dk verisi (TenMin)** | 10 dakikalık ortalamalar, uzun saklama | Sezonluk eğilim ve ısıtma enerjisi hesabı; FastLog tampon süresi sınırlı olduğu için uzun dönem ancak burada kalır |
| **Loglar → Komut kayıtları (Command log) + Alarm geçmişi (Alarm history)** | Operatör müdahaleleri ve arızaların tam künyesi | AIS'in Auto'dan çekilip çekilmediği (manuel müdahale) + FE5270/FE344 gibi AIS donanım arızalarının tam tarihi/tekrarı |

Ek olarak `Setpoint log` AIS setpoint/sınır değişikliklerinde, `batchExport` / `standardReports`
toplu export'ta işe yarar (bu modüllerin adları NC2'nin `main/files.js` manifestinde doğrulanmıştır).

## 2. "AIS devrede mi" sorusunun sinyal karşılığı

Excel'deki `AIS-Buzlanma` sayfası 55 sinyali yedi gruba ayırıyor. Üç katmanlı okuma öneriyorum —
tek sinyale bakarak "devrede" demek yanıltıcı olur:

1. **Mod/durum:** `ANA457` (AIS SIS Operation Mode, NC2 adında yazdığına göre `0:Auto 1:Off 2:On 3:Permanent…`),
   `ANA581` sistem durumu, `ANA582` işletme durumu, `ANA490` türbin işletme modu.
   Bu katman "AIS'in düğmesi nerede" sorusuna cevap verir — **`ANA457 = 1 (Off)` değilse AIS devrede demektir.**
2. **Fiilen ısıtma:** `ANA477/478/479` kanat ısıtıcı akımları, `ANA486` ısıtma gücü (kW),
   `ANA487/488/489` hesaplanan referans akımlar. **Referans akım var ama ölçülen akım yoksa** kontaktör/izolasyon
   arızası var demektir — ki Pelit'te tam olarak bu arıza görülüyor (aşağıda). Döngü zamanlaması:
   `ANA467/468` (ısıtma süresi / mola), `ANA469/470` (izin verilen limitler), `ANA580` kalan soğutma fazı,
   `ANA483/484/485` günlük/park/manuel defrost sayaçları.
   Isıtma eşiği (kaç amper "ısıtıyor" sayılır) veriyle kalibre edilmeli; katalogdan bakarak sabit eşik uydurmak yanlış olur.
3. **Buz gerçek mi:** `ANA285` nacelle buz sensörü seviyesi (%), `ANA517/518/519` dış buzlanma yoğunluğu/yükü/olasılığı,
   `ANA520–ANA524` CWE/IDD/nacelle/türbin buzlanma sayaçları. Koşul tarafı: `UZT10CT001`/`ANA480` sıcaklık,
   `ANA288` nem, `ANA286` çiy noktası, `ANA067` basınç, `MDL10FS001` rüzgâr.

Isıtmanın üretime etkisini ölçmek için aynı pencerede `BHA10FE012` (aktif güç), `ANA114` (TSC maks. setpoint),
`ANA360`/`ANA756` (güç limiti neden kodu) ve yük/titreşim kanıtı olarak `ANA362–ANA366` + `ANA012/ANA014/ANA317`
kaydedilmeli. Buz birikmiş kanatta burulma momenti ve titreşim arttığı için, bu kanal "AIS yetmedi, buz tuttu"
ayırmını yapmanın OEM tarafındaki tek yolu.

## 3. Elimizdeki kayıtlarda şu an ne görünüyor

`event.parquet` (31.05–23.11.2026) içinde AIS ve buzlanma emaresi taşıyan kayıtlar:

| Kod | Metin | Adet | Tarihler | Yorum |
|---|---|---:|---|---|
| FE344 | LVL Insulation Alarm **while AIS On** | 4 | 07.11, 08.11 (×2), 17.11 | AIS'in **fiilen açık** olduğunun elimizdeki tek dolaylı kanıtı (WTG06/07/09/14) |
| FE5270 | **AIS SIS Contactor Hub Failure** | 3 | 05.11, 13.11, 15.11 | WTG11 (×2) ve WTG14'te AIS kontaktör hatası → bu türbinlerde ısıtma istenen şekilde devreye gitmiyor olabilir |
| FE1836 | VIB Blade Moment Torsion Stop | 15 | 07–08.11 | WTG08/09/11/14'te aynı gün kümesi → bölgesel buzlanma deseni |
| FE504 / FE505 | Anemometertest (Ice on blade / windsensor) | 3 + 3 | 28.08, 06.10 / 08.11 | Sensörde/kanatta buz şüphesi |
| FE1632 | Anemometertest 2 Failed – Ice on Windsensor | 1 | 10.11 (14:54 süre) | Rüzgâr ölçümü buz nedeniyle geçersiz |
| FE608 | THM activePower > PowerInWind Stop | 1 | 08.11 | Güç–rüzgâr tutmazlığı (buzlu kanat eğri sapması) |

İki yapısal sorun burada ortaya çıkıyor:

- **AIS emareleri raporlarda kayboluyor.** `processing/downtime/engines/nordex.py` buzlanma kategorisini
  `FM1836/FM1838/FM608/FM10002/FM505/FM1632` kodlarına bağlamış; **FE344 ve FE5270 bu eşlemede yok**, o yüzden
  "Türbin Arıza / Diğer" kutusuna düşüyor. AIS'in durumuyla ilgileniyorsak bu iki kodun kategorisi ayrılmaya değer
  (bu bir sınıflandırma değişikliği — kural kutusuna dokunmadan önce onayın gerekiyor).
- **Model tarafı Kasım'ı görmüyor.** `icing_archive.parquet` (ERA5 T/RH/çiy bazlı risk, saatlik) Pelit'te
  **01.11.2026'da bitiyor**; 07–08.11 buzlanma kümesi risk arşivinde karşılıksız kalıyor. Yani "hava buzlanmaya
  müsait miydi" sorusunu şu an cevaplayamıyoruz; arşivin 16.12'ye kadar uzatılması gerekiyor.

Bir de dikkat: `services/forecast_realization.py:76` ve `:124` buzlanma koruma filtresi `"ice"` anahtar kelimesini
**alt-dize** olarak arıyor; bu yüzden "MCV Class C (Serv**ice**!) Fault" (FE1209, Pelit'te 32 kayıt) buzlanma
olayı sanılıp realizasyon eğitiminde korunuyor. Kelime sınırlı eşleşmeye (`\bice\b`) çevirmek doğru olur — onay verirsen
kural kutusuyla birlikte güncellerim.

## 4. Pratik reçete (elle alınacak iki export)

1. **Olay günlüğü**, Pelit, `01.11.2026 – 16.12.2026`, tüm türbinler, **tüm mesaj sınıfları**; metin filtresi
   `AIS`, `Ice`, `Heating`, `Defrost`, `Insulation` + kod listesi `FE344, FE5270, FE1836, FE1838, FE504, FE505,
   FE1632, FE608, FM10002`. Bu, "AIS hangi tarihte devreye girdi, ne kadar kaldı" sorusunun omurgası.
2. **FastLog / Trends**, en azından `06.11 – 11.11.2026` penceresi için şu çekirdek set:
   `ANA457, ANA581, ANA582, ANA490, ANA477, ANA478, ANA479, ANA486, ANA487, ANA285, ANA519, ANA524, UZT10CT001,
   ANA288, MDL10FS001, BHA10FE012, ANA362, ANA014`. FastLog tamponunun saklama süresi NC2 yapılandırmasına bağlı;
   geçmiş gün hâlâ erişilebilir durumda iken almak gerekiyor.

Aynı iki iş otomatik hale gelirse (`scripts/sync_nordex_events.py` taslağı bu sinyalleri yazar), AIS ve buzlanma
takibi `event.parquet` + yeni bir `ais_archive` üzerinden raporlara bağlanabilir — şu an platformda AIS'e bakan
hiçbir ekran yok; buzlanma ekranı (`views_forecast/2_Buzlanma_ve_ISG_Bakim.py`) yalnızca meteorolojik risk üretiyor.
