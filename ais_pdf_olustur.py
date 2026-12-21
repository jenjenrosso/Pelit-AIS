import os
from playwright.sync_api import sync_playwright

HTML = """<!DOCTYPE html>
<html lang="tr">
<head>
<meta charset="UTF-8">
<style>
  @page { size: A4; margin: 14mm 15mm 14mm 15mm; }
  * { box-sizing: border-box; font-family: 'Segoe UI', Arial, sans-serif; }
  body { margin: 0; color: #1e293b; font-size: 9.5pt; line-height: 1.42; }

  .header {
    display: flex; align-items: center; justify-content: space-between;
    border-bottom: 3px solid #003a70; padding-bottom: 10px; margin-bottom: 14px;
  }
  .logo-wrap { display: flex; align-items: center; gap: 10px; }
  .logo-text { line-height: 1.05; }
  .logo-borusan { font-size: 16pt; font-weight: 800; color: #e30613; letter-spacing: 0.4px; }
  .logo-enbw { font-size: 13pt; font-weight: 700; color: #003a70; letter-spacing: 0.6px; }
  .logo-sub { font-size: 7.5pt; color: #475569; font-weight: 600; letter-spacing: 1px; text-transform: uppercase; }
  .doc-meta { text-align: right; font-size: 8pt; color: #475569; }
  .doc-meta strong { color: #003a70; font-size: 9pt; }

  h1 {
    font-size: 15pt; color: #003a70; margin: 4px 0 6px 0;
  }
  .subtitle { font-size: 9pt; color: #475569; margin-bottom: 12px; }

  h2 {
    font-size: 11pt; color: #ffffff; background: #003a70;
    padding: 5px 10px; border-radius: 4px; margin: 12px 0 7px 0;
  }
  h2.red { background: #b91c1c; }

  .two-col { display: flex; gap: 12px; margin-bottom: 8px; }
  .card {
    flex: 1; border: 1px solid #cbd5e1; border-left: 4px solid #003a70;
    border-radius: 4px; padding: 8px 10px; background: #f8fafc;
  }
  .card.green { border-left-color: #15803d; background: #f0fdf4; }
  .card.amber { border-left-color: #b45309; background: #fffbeb; }
  .card.red   { border-left-color: #b91c1c; background: #fef2f2; }
  .card h3 { margin: 0 0 4px 0; font-size: 9.5pt; color: #0f172a; }
  .card ul { margin: 0; padding-left: 16px; }
  .card li { margin-bottom: 3px; }

  table {
    width: 100%; border-collapse: collapse; margin: 6px 0 10px 0; font-size: 8.6pt;
  }
  th {
    background: #003a70; color: #ffffff; text-align: left;
    padding: 5px 7px; font-weight: 600;
  }
  td {
    border-bottom: 1px solid #cbd5e1; padding: 4.5px 7px; vertical-align: top;
  }
  tr:nth-child(even) td { background: #f8fafc; }
  .num { text-align: right; font-variant-numeric: tabular-nums; white-space: nowrap; }
  .bad { color: #b91c1c; font-weight: 700; }
  .ok  { color: #15803d; font-weight: 700; }

  .rule-box {
    border: 1px solid #94a3b8; background: #eef4fa; border-radius: 5px;
    padding: 8px 12px; margin: 8px 0; font-size: 9pt;
  }
  .footer {
    margin-top: 12px; border-top: 1px solid #cbd5e1; padding-top: 6px;
    font-size: 7.5pt; color: #64748b; display: flex; justify-content: space-between;
  }
</style>
</head>
<body>

<div class="header">
  <div class="logo-wrap">
    <svg width="40" height="40" viewBox="0 0 40 40" xmlns="http://www.w3.org/2000/svg">
      <rect width="40" height="40" rx="6" fill="#003a70"/>
      <path d="M8 30 L20 9 L32 30 Z" fill="none" stroke="#ffffff" stroke-width="2.6" stroke-linejoin="round"/>
      <circle cx="20" cy="23" r="4.2" fill="#e30613"/>
    </svg>
    <div class="logo-text">
      <div><span class="logo-borusan">Borusan</span> <span class="logo-enbw">EnBW</span></div>
      <div class="logo-sub">Enerji • Pelit RES Teknik Özet</div>
    </div>
  </div>
  <div class="doc-meta">
    <strong>AIS Devreye Girme Kuralları</strong><br>
    Kaynak: Nordex Control 23.9.20 (Salt Okunur)<br>
    Tarih: 21.12.2026
  </div>
</div>

<h1>Kanat Buz Önleme Sistemi (AIS) Çalışma Kuralları</h1>
<div class="subtitle">
  Bu doküman, Pelit RES'teki Nordex N163/5.x türbinlerinde (<strong>T2 baz alınarak</strong>) AIS'in hangi şartlarda devreye girdiğini, ne zaman kapandığını ve 07–09.11.2026 buzlanma fırtınasından elde edilen gerçek saha bulgularını yalın ve net şekilde özetler.
</div>

<h2>1. AIS Ne Zaman Devreye Girer? (2 Aşamalı Kural)</h2>

<div class="rule-box">
  <strong>Özet Kural:</strong> AIS'in fiilen ısıtma yapması için <strong>(1) Otomatik Çalışma İzni</strong> ve <strong>(2) Buz Algılama / Isıtma Talebi</strong> şartlarının <strong>ikisi aynı anda</strong> sağlanmalıdır. Hava sadece soğuk ve rüzgarlı diye buz yokken ısıtıcılar açılmaz.
</div>

<div class="two-col">
  <div class="card green">
    <h3>Aşama 1: Çalışma İzni (Enable)</h3>
    <ul>
      <li><strong>Mod:</strong> AIS <code>Auto</code> konumunda ve <code>AIS System OK</code> aktif olmalı.</li>
      <li><strong>Dış sıcaklık:</strong> <strong>-31,0 °C ile +3,0 °C</strong> arasında olmalı (<code>P149.16</code> / <code>P29.13</code>).</li>
      <li><strong>Rüzgar hızı:</strong> <strong>≥ 2,0 m/s</strong> olmalı (<code>P149.10</code>, <code>ST1485</code>).</li>
      <li><strong>Engel yok:</strong> Manuel <code>Off</code>, durdurma/kilit, kontaktör hatası, akım kesintisi/sapması, sensör alt sistem arızası veya izolasyon alarmı olmamalı.</li>
    </ul>
  </div>
  <div class="card amber">
    <h3>Aşama 2: Isıtma Talebi (Tetikleme)</h3>
    <ul>
      <li><strong>Labkotec buz sensörü (AÇIK):</strong> <code>P148.13 = 1</code>, eşik <strong>%93 / %95</strong> (<code>P148.15/16</code>).</li>
      <li><strong>WTG buz algılama (AÇIK):</strong> <code>P149.07 = 3</code> (rüzgar farkı <code>1,5 m/s</code>, burulma/stall belirtileri).</li>
      <li><strong>Parkta buz çözme (AÇIK):</strong> <code>P148.02 = 1</code>, süre <strong>2 saat</strong> (<code>7200 s</code>).</li>
      <li><strong>İstisna (rüzgar aranmaz):</strong> Manuel defrost (<code>ST845</code>) veya kalıcı mod (<code>ST1492</code>).</li>
    </ul>
  </div>
</div>

<h2>2. AIS Ne Zaman Devreden Çıkar (Kapanır)?</h2>
<div class="card">
  <ul>
    <li><strong>Hava ısındığında:</strong> Dış sıcaklık histerezisle birlikte <strong>+4,0 °C üzerine</strong> çıktığında (<code>P29.13 + P98.18</code>).</li>
    <li><strong>Rüzgar düştüğünde:</strong> Rüzgar hızı <strong>1,5 m/s altına</strong> indiğinde (<code>P149.10 − P149.11</code>).</li>
    <li><strong>Buz bittiğinde:</strong> Buz tetiklemesi sona erdikten sonra <strong>40 dk</strong> takip süresi (<code>P149.08 = 2400 s</code>) tamamlanınca sistem bekleme moduna döner.</li>
    <li><strong>Arıza veya kapatma:</strong> Internal/External bir AIS alarmı oluştuğunda (ör. akım kesintisi, kontaktör hatası, <code>AIS SIS Sensor Subsystem invalid</code>, <code>LVL Insulation Alarm</code>) veya mod <code>Off</code> yapıldığında kapanır.</li>
  </ul>
</div>

<h2>3. Doğrulanmış Temel Parametre Eşikleri (T2 — 02/94977)</h2>
<table>
  <thead>
    <tr><th>Parametre</th><th>Değer</th><th>Kısa Açıklama</th><th>Doğrulama Kaynağı</th></tr>
  </thead>
  <tbody>
    <tr><td><code>P29.13</code> / <code>P98.18</code></td><td class="num">3,00 °C / 1,00 K</td><td>Üst dış sıcaklık sınırı ve histerezis</td><td>Tech. → Parameters</td></tr>
    <tr><td><code>P149.16</code> / <code>P149.17</code></td><td class="num">-31,00 °C / 1,00 K</td><td>Alt dış sıcaklık sınırı ve histerezis</td><td>Tech. → Parameters</td></tr>
    <tr><td><code>P149.10</code> / <code>P149.11</code></td><td class="num">2,00 m/s / 0,50 m/s</td><td>Minimum rüzgar hızı şartı ve histerezis</td><td>Tech. → Parameters</td></tr>
    <tr><td><code>P148.15</code> / <code>P148.16</code></td><td class="num">%93 / %95</td><td>Labkotec nacelle buz sensörü min/max eşikleri</td><td>Tech. → Parameters</td></tr>
    <tr><td><code>P148.07–09</code></td><td class="num">59,1 / 61,5 / 59,6 A</td><td>Kanat 1 / 2 / 3 komisyon referans ısıtıcı akımları</td><td>Tech. → Parameters</td></tr>
    <tr><td><code>P149.08</code> / <code>P148.03</code></td><td class="num">2400 s / 7200 s</td><td>Takip ısıtma süresi (40 dk) / park defrost (2 saat)</td><td>Tech. → Parameters</td></tr>
    <tr><td><code>P98.12</code> / <code>P24.16</code></td><td class="num">260 s / 5,00 A</td><td>Isıtma döngü süresi / akım kesinti algılama eşiği</td><td>Tech. → Parameters</td></tr>
    <tr><td><code>P148.17</code> / <code>P149.03</code></td><td class="num">0 / 0</td><td>Harici / dahili CWE buz algılama (<strong>kapalı</strong>)</td><td>Tech. → Parameters</td></tr>
  </tbody>
</table>

<h2 class="red">4. Gerçek Saha Bulguları (07–09.11.2026 Fırtınası — 72 Saat / 432 × 10 dk)</h2>
<table>
  <thead>
    <tr>
      <th>Türbin</th>
      <th class="num">Ort. Sıcaklık</th>
      <th class="num">Ort. Rüzgar</th>
      <th class="num">Ort. Üretim</th>
      <th class="num">Isıtma (&gt;1 kW)</th>
      <th>Durum / Kök Neden</th>
    </tr>
  </thead>
  <tbody>
    <tr>
      <td><strong>T2</strong> (02/94977)</td>
      <td class="num">-5,74 °C</td>
      <td class="num">9,66 m/s</td>
      <td class="num ok">3.030 kW</td>
      <td class="num ok">334 / 432 (%77)</td>
      <td>Sağlıklı — 3 kanat ~60 A dengeli ısıttı</td>
    </tr>
    <tr>
      <td><strong>WTG14</strong> (14/94989)</td>
      <td class="num">-3,43 °C</td>
      <td class="num">5,37 m/s</td>
      <td class="num">1.685 kW</td>
      <td class="num">158 / 432 (%37)</td>
      <td>Kısmen çalıştı — aktif olduğunda ~61 A</td>
    </tr>
    <tr>
      <td><strong>WTG11</strong> (11/94986)</td>
      <td class="num bad">-6,70 °C</td>
      <td class="num bad">10,27 m/s</td>
      <td class="num bad">608 kW</td>
      <td class="num bad">2 / 432 (%0,5)</td>
      <td class="bad">ANA457 = 1 (Off) (%80) — buz varken kapalı!</td>
    </tr>
  </tbody>
</table>

<div class="card red">
  <h3>WTG11 Kritik Saha Uyarısı</h3>
  <ul>
    <li><strong>07–09.11.2026:</strong> Sistem 420/432 pencerede <code>Operable</code> (sağlam) ve buz sayaçları <code>7200 s</code> dolu olmasına rağmen <strong>345/432 pencerede <code>AIS SIS Operation Mode = 1 (Off)</code></strong> kaldığı için ısıtmadı.</li>
    <li><strong>21.12.2026 (Canlı):</strong> Mod <code>0: Auto</code> konumunda, ancak kırmızı <strong><code>AIS SIS Sensor Subsystem invalid</code></strong> alarmı nedeniyle otomatik ve manuel çalışma kilitlidir. Sahada öncelikli kontrol önerilir.</li>
  </ul>
</div>

<div class="footer">
  <span>Borusan EnBW Enerji — Pelit RES SCADA Salt Okunur İnceleme Özeti</span>
  <span>Not: Resmi <code>description.xml</code> &amp; <code>reports.xml</code> (<code>COUNT35</code>) ile doğrulanmıştır.</span>
</div>

</body>
</html>
"""

def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_pdf = os.path.join(base_dir, "Pelit_RES_AIS_Devreye_Girme_Kurallari.pdf")
    tmp_html = os.path.join(base_dir, "scada_tam_analiz", "_ais_ozet.html")
    os.makedirs(os.path.dirname(tmp_html), exist_ok=True)
    with open(tmp_html, "w", encoding="utf-8") as f:
        f.write(HTML)

    with sync_playwright() as p:
        b = p.chromium.launch(headless=True)
        page = b.new_page()
        page.goto("file:///" + tmp_html.replace("\\", "/"), wait_until="load")
        page.pdf(path=out_pdf, format="A4", print_background=True)
        b.close()
    print("PDF CREATED:", out_pdf)


if __name__ == "__main__":
    main()
