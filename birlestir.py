# -*- coding: utf-8 -*-
"""NC2 ekran goruntulerinden cikarilan sinyal katalognu tek CSV'de birlestirir.

Girdi: parcalar/*.csv (unit,id,name,si_unit[,show_default])
Cikti: nordex_nc2_sinyal_katalogu.csv (unit,id,name,si_unit) + konsol ozeti
"""
import csv
import glob
import io
import os
import re
from collections import Counter

KOK = os.path.dirname(os.path.abspath(__file__))


def siralama_anahtari(imza):
    birim, kolon = imza
    aile_m = re.match(r"([A-Z]+)", kolon)
    aile = aile_m.group(1) if aile_m else kolon
    kuyruk = kolon[len(aile):]
    sayi_m = re.match(r"(\d+)", kuyruk)
    sayi = int(sayi_m.group(1)) if sayi_m else 0
    return (aile, sayi, kolon)


def main():
    satirlar = {}
    kaynak = {}
    for dosya in sorted(glob.glob(os.path.join(KOK, "parcalar", "*.csv"))):
        with io.open(dosya, encoding="utf-8") as fh:
            for r in csv.DictReader(fh):
                birim = (r.get("unit") or "").strip()
                kolon = (r.get("id") or "").strip()
                if not birim or not kolon:
                    continue
                imza = (birim, kolon)
                if imza not in satirlar:
                    satirlar[imza] = ((r.get("name") or "").strip(),
                                      (r.get("si_unit") or "").strip())
                    kaynak[imza] = os.path.basename(dosya)

    sirali = sorted(satirlar.items(), key=lambda kv: (kv[0][0], siralama_anahtari(kv[0])))
    cikti = os.path.join(KOK, "nordex_nc2_sinyal_katalogu.csv")
    with io.open(cikti, "w", encoding="utf-8-sig", newline="") as fh:
        w = csv.writer(fh)
        w.writerow(["unit", "id", "name", "si_unit"])
        for (birim, kolon), (ad, birim_si) in sirali:
            w.writerow([birim, kolon, ad, birim_si])

    print("toplam satir:", len(sirali))
    print("birim bazinda:", dict(Counter(b for b, _ in satirlar)))
    sayilar = sorted(int(k[3:]) for (_, k) in satirlar if k.startswith("ANA") and k[3:].isdigit())
    if sayilar:
        var = set(sayilar)
        eksik = [n for n in range(sayilar[0], sayilar[-1] + 1) if n not in var]
        print("ANA araligi: %d-%d, adet: %d" % (sayilar[0], sayilar[-1], len(sayilar)))
        print("eksik ANA:", eksik)
    aileler = Counter(re.match(r"([A-Z]+)", k).group(1) for (_, k) in satirlar)
    print("aile sayilari:", dict(sorted(aileler.items(), key=lambda x: -x[1])))
    print("cikti:", cikti)


if __name__ == "__main__":
    main()
