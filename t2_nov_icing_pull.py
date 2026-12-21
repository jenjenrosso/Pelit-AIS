import csv
import os
from playwright.sync_api import sync_playwright


def load_env(path=".env"):
    env = {}
    with open(path, "r", encoding="utf-8") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, v = line.split("=", 1)
            env[k.strip()] = v.strip()
    return env


def get_frame(page, name):
    for f in page.frames:
        if f.name == name:
            return f
    return None


def find_clickable(page, text):
    for fr in page.frames:
        try:
            loc = fr.get_by_text(text, exact=True)
            if loc.count() > 0:
                return fr, loc.first
        except Exception:
            pass
    return None, None


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "scada_tam_analiz", "04_fiziki_loglar")
    os.makedirs(out_dir, exist_ok=True)
    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]

    # Exactly 8 signals (NC2 max limit!)
    targets = [
        "UZT10CT001",   # MET Air Temp Outside Ch1
        "MDL10FS001",   # MET Wind Speed
        "BHA10FE012",   # GRD ActivePower
        "ANA285",       # MET Nacelle Ice Sensor Ice Level
        "ANA477",       # AIS Heater Current Blade 1
        "ANA478",       # AIS Heater Current Blade 2
        "ANA479",       # AIS Heater Current Blade 3
        "ANA486",       # AIS Heating Power
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(ignore_https_errors=True, viewport={"width": 1440, "height": 900})
        page = context.new_page()

        page.goto(url, wait_until="networkidle", timeout=30000)
        page.request.post(
            "https://10.231.77.228/23.9.20.83ddf14/nc2/services/login",
            form={
                "connection": "basic",
                "client": "nc2",
                "userName": env["SCADA_USERNAME"],
                "pw": env["SCADA_PASSWORD"],
                "language": "en",
            },
            headers={"Referer": url},
        )
        page.goto(
            "https://10.231.77.228/23.9.20.83ddf14/nc2/client/en_47c36601/client.nc2/index_re.html",
            wait_until="load",
            timeout=30000,
        )

        nav = header = None
        for _ in range(30):
            nav = get_frame(page, "nav")
            header = get_frame(page, "header")
            if nav and header:
                break
            page.wait_for_timeout(1000)
        page.wait_for_timeout(3500)

        hs = header.locator("select").all()
        for idx, text in enumerate(hs[0].locator("option").all_text_contents()):
            if text.strip().upper() == "WEA":
                hs[0].select_option(index=idx)
                page.wait_for_timeout(1500)
                break
        for sel in header.locator("select").all():
            for idx, text in enumerate(sel.locator("option").all_text_contents()):
                if "94977" in text:
                    sel.select_option(index=idx)
                    break
        page.wait_for_timeout(3000)

        nav.get_by_text("Logs", exact=True).first.click()
        page.wait_for_timeout(2500)
        _, loc = find_clickable(page, "10 min. Series")
        loc.click()
        page.wait_for_timeout(2500)

        target_fr = next((f for f in page.frames if "tenMinTimeSeriesFrame" in f.name), None)
        page_sel = target_fr.locator("#pageSelect")
        remaining = set(targets)
        for pi in range(page_sel.locator("option").count()):
            if not remaining:
                break
            page_sel.select_option(index=pi)
            page.wait_for_timeout(700)
            for sid in list(remaining):
                found = target_fr.evaluate(
                    """(sid) => {
                        for (const tr of document.querySelectorAll('tr')) {
                            const tds = tr.querySelectorAll('td');
                            if (tds.length >= 2 && (tds[1].innerText || '').trim() === sid) {
                                tds[0].click();
                                return true;
                            }
                        }
                        return false;
                    }""",
                    sid,
                )
                if found:
                    remaining.remove(sid)
        print(f"Selected: {8 - len(remaining)} / 8")

        # Pull 07.11.2026 -> 09.11.2026 (known Pelit icing cluster!)
        target_fr.locator("#fromYear").select_option(value="2026")
        target_fr.locator("#fromMonth").select_option(value="11")
        page.wait_for_timeout(150)
        target_fr.locator("#fromDay").select_option(value="7")
        target_fr.locator("#toYear").select_option(value="2026")
        target_fr.locator("#toMonth").select_option(value="11")
        page.wait_for_timeout(150)
        target_fr.locator("#toDay").select_option(value="9")
        page.wait_for_timeout(300)

        target_fr.locator("button:has-text('Visualisation'):visible").first.click()
        print("Waiting up to 40s for data rows...")

        rows = []
        for attempt in range(20):
            page.wait_for_timeout(2000)
            rows = target_fr.evaluate(
                """() => {
                    const out = [];
                    for (const tr of document.querySelectorAll('tr')) {
                        const tds = Array.from(tr.querySelectorAll('td')).map(c => (c.innerText || '').trim());
                        if (tds.length >= 8 && /^\\d{2}\\.\\d{2}\\.\\d{4}\\s+\\d{2}:\\d{2}:\\d{2}$/.test(tds[0])) {
                            out.push(tds.slice(0, 9));
                        }
                    }
                    return out;
                }"""
            )
            if rows:
                print(f"  Data appeared at {(attempt+1)*2}s: {len(rows)} rows!")
                break

        page.screenshot(path=os.path.join(out_dir, "t2_07_09_nov_2026_vis.png"))
        out_csv = os.path.join(out_dir, "t2_10min_ais_07_09_nov_2026.csv")
        header_row = [
            "Date",
            "UZT10CT001_Temp_C",
            "MDL10FS001_Wind_ms",
            "BHA10FE012_Power_kW",
            "ANA285_IceLevel_pct",
            "ANA477_Heater1_A",
            "ANA479_Heater3_A",
            "ANA478_Heater2_A",
            "ANA486_HeatPower_kW",
        ]
        with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            w.writerow(header_row)
            w.writerows(rows)
        print(f"SAVED {len(rows)} rows -> {out_csv}")
        browser.close()


if __name__ == "__main__":
    main()
