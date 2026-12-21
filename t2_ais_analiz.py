"""
T2 (02/94977 N163d) — AIS Doğrulama ve Etkinlik Analiz Scripti

Kullanım:
  python t2_ais_analiz.py <10dk_ais_export.csv>

T2 için SCADA'dan doğrulanan kesin parametreler (T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx):
  - P29.13  = 3.00 °C  (AIS enable max dış sıcaklık)
  - P98.18  = 1.00 K   (sıcaklık histerezis)
  - P149.10 = 2.00 m/s (AIS enable min rüzgar hızı)
  - P149.11 = 0.50 m/s (rüzgar histerezis)
  - P148.07 = 59.10 A  (Kanat 1 referans akım)
  - P148.08 = 61.50 A  (Kanat 2 referans akım)
  - P148.09 = 59.60 A  (Kanat 3 referans akım)
  - P148.15 = 93.00 %  (Labkotec nacelle buz sensörü min eşik)
  - P148.16 = 95.00 %  (Labkotec nacelle buz sensörü max eşik)
"""
import sys
import pandas as pd


TEMP_MAX = 3.0
WIND_MIN = 2.0
ICE_MIN = 93.0
HEAT_POWER_ON_KW = 5.0   # Fiilen ısıtma eşiği (kW)
PROD_ON_KW = 10.0        # Türbin üretimde eşiği (kW)


def analyze(csv_path: str):
    df = pd.read_csv(csv_path, sep=None, engine="python")
    print(f"Yüklenen satır: {len(df)}")
    print("Kolonlar:", list(df.columns))

    def col(prefix):
        for c in df.columns:
            if prefix.lower() in c.lower():
                return pd.to_numeric(df[c], errors="coerce")
        return None

    ts = df[df.columns[0]]
    temp = col("UZT10CT001")
    wind = col("MDL10FS001")
    pwr = col("BHA10FE012")
    heat_kw = col("ANA486")
    i1 = col("ANA477")
    i2 = col("ANA478")
    i3 = col("ANA479")
    ice_lvl = col("ANA285")
    ais_mode = col("ANA457")

    if temp is None or wind is None or pwr is None:
        print("HATA: CSV içinde UZT10CT001, MDL10FS001 veya BHA10FE012 kolonu bulunamadı.")
        return

    cond_ok = (temp <= TEMP_MAX) & (wind >= WIND_MIN)
    heating = (heat_kw > HEAT_POWER_ON_KW) if heat_kw is not None else ((i1.fillna(0) + i2.fillna(0) + i3.fillna(0)) > 1.0)
    producing = pwr > PROD_ON_KW
    idle = (pwr <= PROD_ON_KW) & (wind >= WIND_MIN)
    stopped = wind < WIND_MIN

    print("\n=== T2 AIS ÖZET ===")
    print(f"Toplam 10 dk pencere:                 {len(df)}")
    print(f"Koşul sağlandı (T<=3°C & W>=2m/s):    {int(cond_ok.sum())}")
    print(f"Fiilen ısıtma (ANA486 > {HEAT_POWER_ON_KW} kW):        {int(heating.sum())}")
    print(f"  -> Üretimdeyken ısıtma:             {int((heating & producing).sum())}")
    print(f"  -> Boşta/düşük güçte ısıtma:        {int((heating & idle).sum())}")
    print(f"  -> Duruşta ısıtma:                  {int((heating & stopped).sum())}")

    missed = cond_ok & (~heating)
    unexpected = (~cond_ok) & heating
    print(f"\nKoşul SAĞLANDI ama ISITMADI:          {int(missed.sum())}")
    print(f"Koşul SAĞLANMADI ama ISITTI:          {int(unexpected.sum())}")

    if missed.any():
        print("\n--- Örnek Tarihler: Koşul SAĞLANDI ama ISITMADI (ilk 15) ---")
        print(ts[missed].head(15).to_string(index=False))

    if unexpected.any():
        print("\n--- Örnek Tarihler: Koşul SAĞLANMADI ama ISITTI (ilk 15) ---")
        print(ts[unexpected].head(15).to_string(index=False))


if __name__ == "__main__":
    if len(sys.argv) < 2:
        print("Kullanım: python t2_ais_analiz.py <10dk_ais_export.csv>")
    else:
        analyze(sys.argv[1])
