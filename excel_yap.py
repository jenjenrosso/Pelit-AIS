# -*- coding: utf-8 -*-
"""NC2 sinyal kataloğunu Excel'e çevirir (nordex_nc2_sinyal_katalogu.xlsx).

Girdi: nordex_nc2_sinyal_katalogu.csv (birlestir.py üretir)
Çıktı: sayfalar → Özet, Tüm Sinyaller, türbin bazlı sayfalar, Aileler, Hat Eşleme,
            AIS-Buzlanma (buzlanma önleme izleme seti), Olay Kodlari

Yeni ekran geldikçe: parça CSV ekle → python birlestir.py → python excel_yap.py
"""
import csv
import io
import os
import re
from collections import Counter

from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter

KOK = os.path.dirname(os.path.abspath(__file__))
GIRDI = os.path.join(KOK, "nordex_nc2_sinyal_katalogu.csv")
CIKTI = os.path.join(KOK, "nordex_nc2_sinyal_katalogu.xlsx")

# NC2 UI uzun adlari kesiyor; kesilen satirlari yapisal ipuçlariyla isaretliyoruz
# (kesme karakter sayisi bazli degil, piksel bazli oldugu icin uzunluk esigi yaniltici).
def kesik_suphesi(ad):
    if ad.count("(") != ad.count(")") or ad.count("[") != ad.count("]"):
        return "parantez/ex kapali degil"
    if re.search(r"\s[a-zA-Z]$", ad):
        return "tek harfli kelimeyle bitiyor"
    if ad.endswith(("-", "/", "+")):
        return "kelime ortada bitiyor"
    return ""

AILE_ACIKLAMA = {
    "ANA": "PC tabanlı genel analog sinyal havuzu (PIT/YAW/MCV/OLM/TSC/THM/VIB/RBL/PLC)",
    "BHA": "Şebeke (GRD) elektriksel: gerilim, akım, P/Q/S, cos φ",
    "MDL": "MET: rüzgâr hız/yön, sıcaklık, basınç, buzlanma sensörü",
    "MDK": "Dişli kutu / hidrolik: yağ sıcaklık-basınç, fren basıncı",
    "MKA": "Jeneratör: sargı/rulman sıcaklıkları, devir",
    "UMC": "İvme ölçerler (nacelle fore-aft / side-side), kule/nacelle sıcaklığı",
    "MXA": "Hidrolik akü / basınç",
    "MKF": "Konvertör / soğutma suyu sıcaklığı",
    "MDD": "Ana yatak sıcaklıkları",
    "MDA": "Devir ölçüm (DTR / jeneratör)",
    "UZT": "Dış hava sıcaklığı kanalları",
    "CFC": "Topbox sıcaklığı",
}

HAT_ESLEME = [
    ("WindSpeed_ms", "MDL10FS001", "MET wind speed (registry karşılığı, NC2'de varsayılan seçili)"),
    ("WindSpeed_ms (alternatif)", "MDL10CS011", "MET wind speed primary"),
    ("WindSpeed_ms (rüzgâr tahmini)", "ANA377 / ANA686", "CTRL WindSpeed / Wind Speed Average (WindEstimator)"),
    ("WindSpeed_ms (3dk/30sn ort.)", "ANA291-ANA297", "MET SIS Wind Speed primary/backup 3Min / 30Sek"),
    ("ActivePower_kW", "BHA10FE012", "GRD ActivePower (registry karşılığı, NC2'de varsayılan seçili)"),
    ("ActivePower_kW (alternatif)", "ANA267 / ANA384", "MCV toplam / YAW Active Power"),
    ("Rotor_Speed", "ANA024", "DTR Rot Speed"),
    ("Generator_Speed", "MKA10CS001 / MDA10CS001", "jeneratör devri"),
    ("Ambient_Temp", "UZT10CT001 (+ANA480)", "MET Air Temp Outside Ch1 / Ch2"),
    ("WindDirection / Yaw", "MDL10CG011, MDL10FG001, MDL20CG001", "rüzgâr yönü, nacelle yönü, yaw pozisyonu"),
    ("Cable twist", "MDL20FG011", "YAW Cable twist actual"),
    ("Pitch angle", "ANA060 / ANA065 / ANA066", "PIT 1/2/3 Pitchangle Blade Encoder"),
    ("Pitch setpoint", "ANA072-ANA074", "PIT 1/2/3 Pitchangle Setpoint"),
    ("Curtailment kanıtı", "ANA360 / ANA756", "TSC GridActPwr Limit ID Cause (daily_summary_curtailed için OEM kanıtı)"),
    ("Curtailment sınırları", "ANA660-ANA669, ANA114, ANA381", "OLM akım/güç sınırları, TSC MaxSetpoint, OLM max"),
    ("Türbin durumu", "ANA085 / ANA107", "TSC WTG Operatingstate / Systemstatus (event teyidi)"),
    ("Buzlanma", "ANA285, ANA517-ANA524", "buz seviyesi + ice detection timerları (icing_archive beslemesi)"),
    ("Buzlanma ısıtıcıları", "ANA477-ANA489", "kanat ısıtıcı akımları / ısıtma gücü"),
    ("Titreşim", "ANA012 / ANA014 / ANA317", "nacelle ivme ampl./filtre, absolute acceleration"),
    ("Kanat yükü", "ANA362-ANA367", "RBL flapwise/edgewise bending moment (blade 1/2/3)"),
]

BASLIK_DOLGU = PatternFill("solid", fgColor="1F3864")
BASLIK_FONT = Font(bold=True, color="FFFFFF")
BLOK_FONT = Font(bold=True)

# --- AIS (anti-icing) ve buzlanma izleme seti ---------------------------------
# NC2'den "AIS devrede mi / fiilen ısıtıyor mu / buz gerçekten tespit edildi mi"
# sorularina cevap veren sinyal grubu. ID'ler kataloktan dogrulanir.
AIS_IZLEME = [
    ("A. AIS devrede mi (mod/durum)", "ANA457", "0=Auto 1=Off 2=On 3=Permanent... → AIS'in konumu. 'Devrede mi' sorusunun birinci cevabi"),
    ("A. AIS devrede mi (mod/durum)", "ANA581", "AIS sistem durumu (arizali/aktif/ayni zamanlama)"),
    ("A. AIS devrede mi (mod/durum)", "ANA582", "AIS isletme durumu - ANA457 ile birlikte okunur"),
    ("A. AIS devrede mi (mod/durum)", "ANA490", "Türbinin AIS nedeniyle girdigi isletme modu"),
    ("A. AIS devrede mi (mod/durum)", "ANA459", "Isitma dongüsünün yüzdesel konumu → ısıtma anlık mı, molada mı"),
    ("A. AIS devrede mi (mod/durum)", "ANA579", "Isitma süresi yüzdesi (ANA459'un diger karsi okumasi)"),
    ("A. AIS devrede mi (mod/durum)", "ANA580", "Kalan sogutma fazı → ısıtma molasının ne zaman biteceği"),
    ("B. Isıtma döngüsü parametreleri", "ANA467", "Isınma süresi (operation mode) → pratikte kaç dk ısıtıyor"),
    ("B. Isıtma döngüsü parametreleri", "ANA468", "Isınma molası (operation mode) → zorunlu bekleme"),
    ("B. Isıtma döngüsü parametreleri", "ANA469", "Izin verilen maks. ısınma süresi (limit referansı)"),
    ("B. Isıtma döngüsü parametreleri", "ANA470", "Zorunlu min. mola süresi (limit referansı)"),
    ("B. Isıtma döngüsü parametreleri", "ANA454", "Auto moddaki ısıtma döngüsü süresi"),
    ("B. Isıtma döngüsü parametreleri", "ANA466", "'AIS On' durumuna gecis geri sayimi"),
    ("B. Isıtma döngüsü parametreleri", "ANA455", "'Permanent On' durumuna gecis geri sayimi"),
    ("B. Isıtma döngüsü parametreleri", "ANA483", "Günlük buz çözme (defrost) sayacı"),
    ("B. Isıtma döngüsü parametreleri", "ANA484", "Park modu buz çözme sayacı"),
    ("B. Isıtma döngüsü parametreleri", "ANA485", "Manuel buz çözme sayacı → sahanın elle müdahalesi"),
    ("C. Fisilen ısıtma (fiziksel kanıt)", "ANA477", "Kanat 1 ısıtıcı akımı → referans var ama akım yoksa kontaktör/izolasyon arızası"),
    ("C. Fisilen ısıtma (fiziksel kanıt)", "ANA478", "Kanat 2 ısıtıcı akımı"),
    ("C. Fisilen ısıtma (fiziksel kanıt)", "ANA479", "Kanat 3 ısıtıcı akımı"),
    ("C. Fisilen ısıtma (fiziksel kanıt)", "ANA487", "Kanat 1 hesaplanan referans akımı → ANA477 ile kiyasla"),
    ("C. Fisilen ısıtma (fiziksel kanıt)", "ANA488", "Kanat 2 hesaplanan referans akımı"),
    ("C. Fisilen ısıtma (fiziksel kanıt)", "ANA489", "Kanat 3 hesaplanan referans akımı"),
    ("C. Fisilen ısıtma (fiziksel kanıt)", "ANA486", "AIS isitma gücü (kW) → enerjetik toplam için tek sütun"),
    ("C. Fisilen ısıtma (fiziksel kanıt)", "ANA482", "PowerBox sicakliği → ısıtıcı devresi termal durumda mı"),
    ("C. Fisilen ısıtma (fiziksel kanıt)", "ANA103", "AIS güç yönetimi öncelik faktörü → ısıtma, üretimden ne kadar kırpıyor"),
    ("C. Fisilen ısıtma (fiziksel kanıt)", "ANA578", "AIS güç yönetimi öncelik grubu"),
    ("D. Buz tespiti (OEM algılama)", "ANA285", "Nacelle buz sensörü buz seviyesi (%) → doğrudan sensör kanıtı"),
    ("D. Buz tespiti (OEM algılama)", "ANA517", "Dış buzlanma yoğunluğu (g/m/h)"),
    ("D. Buz tespiti (OEM algılama)", "ANA518", "Dış buz yükü (g/m)"),
    ("D. Buz tespiti (OEM algılama)", "ANA519", "Dış buzlanma olasılığı (%)"),
    ("D. Buz tespiti (OEM algılama)", "ANA520", "CWE dış buzlanma sayacı"),
    ("D. Buz tespiti (OEM algılama)", "ANA521", "CWE iç buzlanma sayacı"),
    ("D. Buz tespiti (OEM algılama)", "ANA522", "IDD (ice detection device) RB sayacı"),
    ("D. Buz tespiti (OEM algılama)", "ANA523", "Nacelle buzlanma sayacı"),
    ("D. Buz tespiti (OEM algılama)", "ANA524", "Türbin buzlanma sayacı → AIS'e geçişin geri sayımı"),
    ("E. Buzlanma kosulu (hava tarafı)", "UZT10CT001", "Dış hava sıcaklığı Ch1 → T<2°C penceresi"),
    ("E. Buzlanma kosulu (hava tarafı)", "ANA480", "Dış hava sıcaklığı Ch2 (Ch1 ile kiyas/saglama)"),
    ("E. Buzlanma kosulu (hava tarafı)", "ANA288", "Sıcaklık düzeltmeli nem (%) → RH≥85% penceresi"),
    ("E. Buzlanma kosulu (hava tarafı)", "ANA286", "Çiy noktası / nem → T-çiy farkı küçülmesi"),
    ("E. Buzlanma kosulu (hava tarafı)", "ANA067", "Dış basınç (hPa) → yoğunluk hesabı"),
    ("E. Buzlanma kosulu (hava tarafı)", "MDL10FS001", "Rüzgâr hızı → AIS ısıtması genelde düşük rüzgârda devreye girer"),
    ("F. AIS'in üretime etkisi", "BHA10FE012", "Aktif güç → ısıtma sırasında ne kadar düştüğü"),
    ("F. AIS'in üretime etkisi", "ANA114", "TSC şebeke aktif güç maks. setpoint → AIS kaynaklı sınırlama"),
    ("F. AIS'in üretime etkisi", "ANA360", "Güç limiti neden ID'si → AIS/geçici buz kaynaklı derate kanıtı"),
    ("F. AIS'in üretime etkisi", "ANA756", "Aynı neden kodunun gecikmesiz hali → olay anını tam yakalamak için"),
    ("F. AIS'in üretime etkisi", "ANA085", "TSC WTG işletme durumu → duruş/kısıtlama ayrımı"),
    ("F. AIS'in üretime etkisi", "ANA107", "TSC WTG sistem durumu"),
    ("G. Buz kanıtı olarak yük/titreşim", "ANA362", "Kanat 1 flapwise eğilme momenti → buz asimetrisi momentsiz artar"),
    ("G. Buz kanıtı olarak yük/titreşim", "ANA364", "Kanat 2 flapwise eğilme momenti"),
    ("G. Buz kanıtı olarak yük/titreşim", "ANA366", "Kanat 3 flapwise eğilme momenti"),
    ("G. Buz kanıtı olarak yük/titreşim", "ANA012", "Nacelle fore-aft ivme genliği"),
    ("G. Buz kanıtı olarak yük/titreşim", "ANA014", "Nacelle side-side ivme (filtreli)"),
    ("G. Buz kanıtı olarak yük/titreşim", "ANA317", "Mutlak nacelle ivmesi (cm/s²)"),
    ("G. Buz kanıtı olarak yük/titreşim", "ANA024", "Rotor devri → buzlu kanatta devir/güç düşüşü"),
]

# NC2 olay kodlari: AIS ve buzlanma emareleri. Sayimlar local event.parquet'den
# (salt-okunur) gelisir; dosya yoksa "-" birakilir.
OLAY_KODLARI = [
    ("FE344", "LVL Insulation Alarm while AIS On", "AIS AÇIKKEN izolasyon düşüklüğü → AIS'in fiilen devrede oldugunun dolaylı kanıtı"),
    ("FE5270", "AIS SIS Contactor Hub Failure", "AIS kontaktör hatası → AIS devreye gitmiyor/gidiyor, ısıtıcı akımı ANA477-479 ile doğrulanmalı"),
    ("FE1836", "VIB Blade Moment Torsion Stop", "Kanat burulma momenti nedeniyle duruş → klasik buz birikmesi sonucu (bizim sınıflandırmada Buzlanma)"),
    ("FE1838", "VIB Blade Moment Torsion (2. kod)", "FE1836 ile aynı aile"),
    ("FE504", "TSC Anemometertest GenRpm too low (Ice on blade?)", "Anemometre testi: kanatta buz şüphesi"),
    ("FE505", "TSC Anemometertest GenRmp too high (Ice on windsensor?)", "Anemometre testi: sensörde buz şüphesi"),
    ("FE1632", "TSC Anemometertest 2 Failed - due to Ice on Windsensor", "Anemometre testi 2 başarısız → rüzgâr ölçümü buz nedeniyle geçersiz"),
    ("FE608", "THM activePower>PowerInWind Stop", "Güç/rüzgâr tutmazlığı → buzlu kanatta güç eğrisi sapması"),
    ("FM10002", "(motor eslemesinde Buzlanma kategorisinde)", "NC2'nin buzlanma kategorisine aldıgımız diğer kod"),
    ("FE1209", "MCV Class C (Service!) Fault", "DIKKAT: metinde 'Service' geçtigi için 'ice' kelime filtresine takılıyor - buzlanmayla ilgisiz"),
]



def oku():
    with io.open(GIRDI, encoding="utf-8-sig", newline="") as fh:
        return list(csv.DictReader(fh))


def _proje_kokleri():
    """event.parquet'yi bulabilecegimiz olasiliklar: repo ici ve sabit proje yolu."""
    buradan = os.path.abspath(os.path.join(KOK, "..", "..", ".."))
    return [buradan, os.path.join(os.path.expanduser("~"), "Desktop", "Santral_Raporu_Temiz")]


def olay_sayimlari():
    """Pelit event.parquet'sinden (salt-okunur) AIS/buzlanma kodu sayimlarini toplar.

    Dosya yoksa ya da okunamazsa bos sozluk doner; Excel yine uretilir.
    """
    yol = None
    for kok in _proje_kokleri():
        aday = os.path.join(kok, "data", "santraller", "10 - Pelit WPP", "event.parquet")
        if os.path.exists(aday):
            yol = aday
            break
    if yol is None:
        return {}
    try:
        import pandas as pd
        df = pd.read_parquet(yol)
        df["Time from"] = pd.to_datetime(df["Time from"], errors="coerce")
        kodlar = df["Event"].fillna("").astype(str).str.strip().str.upper()
    except Exception:
        return {}
    sonuc = {}
    for kod, _metin, _anlam in OLAY_KODLARI:
        alt = df[kodlar == kod]
        if alt.empty:
            continue
        gunler = sorted({t.date().isoformat() for t in alt["Time from"].dropna()})
        sonuc[kod] = (len(alt), ", ".join(gunler[:6]) + (" ..." if len(gunler) > 6 else ""))
    return sonuc


def aile(kolon):
    m = re.match(r"([A-Z]+)", kolon)
    return m.group(1) if m else "?"


def sayi(kolon):
    m = re.match(r"[A-Z]+(\d+)", kolon)
    return int(m.group(1)) if m else 0


def turbin_adi(birim):
    m = re.match(r"(\d+)", birim)
    if not m:
        return ""
    return "WTG%02d" % int(m.group(1))


def yaz(wb, baslik, kolonlar, satirlar, genislikler, ilk_satir_kaydir=True):
    ws = wb.create_sheet(baslik)
    ws.append(kolonlar)
    for j in range(1, len(kolonlar) + 1):
        h = ws.cell(row=1, column=j)
        h.fill = BASLIK_DOLGU
        h.font = BASLIK_FONT
        h.alignment = Alignment(vertical="center")
    for r in satirlar:
        ws.append(r)
    for j, w in enumerate(genislikler, start=1):
        ws.column_dimensions[get_column_letter(j)].width = w
    ws.auto_filter.ref = "A1:%s%d" % (get_column_letter(len(kolonlar)), max(ws.max_row, 1))
    if ilk_satir_kaydir:
        ws.freeze_panes = "A2"
    return ws


def main():
    satirlar = oku()
    kayitlar = []
    for r in satirlar:
        ad = (r["name"] or "").strip()
        kolon = r["id"].strip()
        kayitlar.append({
            "unit": r["unit"].strip(),
            "turbin": turbin_adi(r["unit"]),
            "id": kolon,
            "aile": aile(kolon),
            "name": ad,
            "si_unit": (r["si_unit"] or "").strip(),
            "ad_kesik_suphesi": kesik_suphesi(ad),
        })
    kayitlar.sort(key=lambda k: (k["unit"], k["aile"], sayi(k["id"]), k["id"]))

    wb = Workbook()
    ozet = wb.active
    ozet.title = "Özet"

    kolonlar = ["unit", "turbin", "id", "aile", "name", "si_unit", "ad_kesik_suphesi"]
    basliklar = ["Birim (NC2)", "Türbin", "Sinyal ID", "Aile", "Sinyal adı (UI'daki hali)", "Birim (SI)",
                 "Ad kesik şüphesi"]
    genislik = [13, 8, 13, 7, 52, 12, 26]
    verim = [[k[c] for c in kolonlar] for k in kayitlar]
    yaz(wb, "Tüm Sinyaller", basliklar, verim, genislik)

    birimler = sorted({k["unit"] for k in kayitlar})
    for birim in birimler:
        alt = [k for k in kayitlar if k["unit"] == birim]
        yaz(wb, turbin_adi(birim) or birim, basliklar,
            [[k[c] for c in kolonlar] for k in alt], genislik)

    aile_sayim = Counter(k["aile"] for k in kayitlar)
    aile_satir = [[a, aile_sayim[a], AILE_ACIKLAMA.get(a, "")]
                  for a, _ in sorted(aile_sayim.items(), key=lambda x: (-x[1], x[0]))]
    yaz(wb, "Aileler", ["Önek", "Adet", "Anlamı"], aile_satir, [8, 8, 90])

    yaz(wb, "Hat Eşleme",
        ["Bizim kolon (registry)", "NC2 sinyal ID", "Not"],
        [list(x) for x in HAT_ESLEME], [30, 34, 78])

    # --- AIS-Buzlanma sayfasi -------------------------------------------------
    ad_sozluk = {k["id"]: (k["name"], k["si_unit"]) for k in kayitlar if k["unit"] == "01WEA94976"}
    sayimlar = olay_sayimlari()
    ais_satir, eksik_id = [], []
    for grup, sid, yorum in AIS_IZLEME:
        ad, birim = ad_sozluk.get(sid, ("KATALOGBULUNAMADI", ""))
        if ad == "KATALOGBULUNAMADI":
            eksik_id.append(sid)
        ais_satir.append([grup, sid, ad, birim, yorum])
    yaz(wb, "AIS-Buzlanma",
        ["Grup", "Sinyal ID", "Sinyal adı", "Birim", "Ne arıyoruz?"],
        ais_satir, [30, 13, 46, 10, 72])

    kod_satir = []
    for kod, metin, anlam in OLAY_KODLARI:
        adet, tarihler = sayimlar.get(kod, ("-", "-"))
        kod_satir.append([kod, metin, anlam, adet, tarihler])
    yaz(wb, "Olay Kodlari",
        ["NC2 kodu", "NC2 metni (örnek)", "Ne anlama geliyor", "Bizim kayıtlarda adet", "Görüldüğü tarihler"],
        kod_satir, [11, 46, 62, 18, 34])

    # Özet sayfası (en son yazılır ki okuyan ilk sekmede görsün)
    ana = sorted(sayi(k["id"]) for k in kayitlar if k["aile"] == "ANA")
    eksik = [n for n in range(ana[0], ana[-1] + 1) if n not in set(ana)] if ana else []
    kesik = sum(1 for k in kayitlar if k["ad_kesik_suphesi"])
    blok = [
        ("Nordex NC2 (Pelit WPP) sinyal kataloğu", ""),
        ("", ""),
        ("Kaynak", "NC2 23.9.20.83ddf14 (https://10.231.77.228) → Loglar → Trends/FastLog sinyal seçim ekranları"),
        ("Ekran tarihi", "21.12.2026 — ekran görüntüleri tek tek okunarak transkribe edildi"),
        ("Üretim zinciri", "parcalar/*.csv → birlestir.py → bu Excel (excel_yap.py)"),
        ("", ""),
        ("Toplam kayıt", len(kayitlar)),
    ]
    for b in birimler:
        alt = [k for k in kayitlar if k["unit"] == b]
        blok.append(("%s (%s)" % (turbin_adi(b), b),
                     "%d sinyal — %s" % (len(alt), "tam liste" if len(alt) >= 700 else "listenin başı, devamı bekleniyor")))
    blok += [
        ("ANA aralığı", "%d-%d (%d kayıt)" % (ana[0], ana[-1], len(ana)) if ana else "-"),
        ("Listede görünmeyen ANA ID", ", ".join(str(n) for n in eksik) + "  (NC2 listesinde yok / rezerve ID)"),
        ("Kesik ad riski", "%d kayıt 'Ad kesik şüphesi' kolonunda işaretli. NC2 UI uzun adları piksele göre kestiği için sabit karakter eşiği yok; yalnızca bariz vakalar işaretlendi (kapalı parantez, kelime ortada bitiyor). Kesin doğrulama ancak sunucudan API ile çekim yapılırsa mümkün." % kesik),
        ("Çapraz doğrulama", "WTG01 ve WTG02 ortak ID'leri kıyaslandı: 0 uyuşmazlık (2 OCR hatası bu sayede düzeltildi)"),
        ("Önemli", "Bu katalog çekilebilir SİNYAL listesi; Event log / Alarm history modüllerinin kayıtları değil"),
        ("AIS izleme", "'AIS-Buzlanma' sayfası: 'AIS devrede mi / fiilen ısıtıyor mu / buz tespit edildi mi' sorularının sinyal karşılıkları (%d sinyal). 'Olay Kodlari' sayfası NC2 olay kodlarını ve bizim kayıtlarımızdaki karşılığını gösterir" % len(AIS_IZLEME)),
        ("", ""),
        ("Yeni ekran gelirse", "parcalar/ klasörüne parça CSV ekle, sonra: python birlestir.py && python excel_yap.py"),
    ]
    for satir in blok:
        ozet.append(list(satir))
    ozet["A1"].font = Font(bold=True, size=14)
    for row in ozet.iter_rows(min_row=2, max_row=ozet.max_row, min_col=1, max_col=1):
        row[0].font = BLOK_FONT
        row[0].alignment = Alignment(vertical="top")
    for row in ozet.iter_rows(min_row=2, max_row=ozet.max_row, min_col=2, max_col=2):
        row[0].alignment = Alignment(vertical="top", wrap_text=True)
    ozet.column_dimensions["A"].width = 26
    ozet.column_dimensions["B"].width = 110

    wb.save(CIKTI)
    print("kayıt:", len(kayitlar), "| sayfalar:", wb.sheetnames)
    print("AIS izleme sinyali:", len(AIS_IZLEME), "| katalohta bulunamayan:", eksik_id or "yok")
    print("kesik ad şüphesi:", kesik, "| eksik ANA:", len(eksik))
    print("cikti:", CIKTI)


if __name__ == "__main__":
    main()
