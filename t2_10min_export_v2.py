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

    # Core signals (we'll select them across pages of tenMinTimeSeriesFrame)
    targets = [
        "BHA10FE012",   # Active Power
        "MDL10FS001",   # Wind Speed
        "UZT10CT001",   # Ambient Temp Ch1
        "ANA285",       # Ice Sensor Level %
        "ANA457",       # AIS SIS Operation Mode
        "ANA477",       # AIS Heater Current Blade 1
        "ANA478",       # AIS Heater Current Blade 2
        "ANA479",       # AIS Heater Current Blade 3
        "ANA486",       # AIS Heating Power kW
        "ANA581",       # AIS System State
        "ANA582",       # AIS Operation State
    ]

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            accept_downloads=True,
            viewport={"width": 1440, "height": 900},
        )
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

        # Select WEA -> T2 (02/94977 N163d)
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
                    print("Selected T2:", text)
                    break
        page.wait_for_timeout(3000)

        nav.get_by_text("Logs", exact=True).first.click()
        page.wait_for_timeout(2500)
        _, loc = find_clickable(page, "10 min. Series")
        loc.click()
        page.wait_for_timeout(2500)

        target_fr = next((f for f in page.frames if "tenMinTimeSeriesFrame" in f.name), None)
        if not target_fr:
            print("ERROR: tenMinTimeSeriesFrame not found!")
            browser.close()
            return

        # Find Page dropdown inside tenMinTimeSeriesFrame
        page_sel = None
        page_opts = []
        for sel in target_fr.locator("select").all():
            opts = sel.locator("option").all_text_contents()
            if any("P01" in o for o in opts):
                page_sel = sel
                page_opts = opts
                break

        selected_count = 0
        remaining = set(targets)

        if page_sel and page_opts:
            for pi in range(len(page_opts)):
                if not remaining:
                    break
                page_sel.select_option(index=pi)
                page.wait_for_timeout(900)
                for sid in list(remaining):
                    # Click first cell (Show column) of the matching row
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
                        print(f"  Selected {sid} on page {pi+1}")
                        remaining.remove(sid)
                        selected_count += 1
        print(f"Total signals selected: {selected_count} / {len(targets)}; remaining: {sorted(remaining)}")

        # Set Date From = 01 jan 2026, Date To = 21 dec 2026
        date_sels = []
        for sel in target_fr.locator("select:visible").all():
            opts = sel.locator("option").all_text_contents()
            if any("jan" in o.lower() for o in opts) or opts == [str(i) for i in range(1, 32)] or "2026" in opts:
                date_sels.append((sel, opts))
        print(f"Date dropdowns found: {len(date_sels)}")
        if len(date_sels) >= 6:
            try:
                date_sels[0][0].select_option(label="1")
                date_sels[1][0].select_option(label="jan")
                date_sels[2][0].select_option(label="2026")
                date_sels[3][0].select_option(label="21")
                date_sels[4][0].select_option(label="dec")
                date_sels[5][0].select_option(label="2026")
                print("Set date range: 01 jan 2026 -> 21 dec 2026")
            except Exception as e:
                print("Date select warning:", e)

        page.wait_for_timeout(1000)

        # Click Visualisation tab/button
        vis = target_fr.locator("button:has-text('Visualisation'):visible")
        if vis.count() > 0:
            vis.first.click()
            print("Clicked Visualisation, waiting for table...")
            page.wait_for_timeout(8000)

        page.screenshot(path=os.path.join(out_dir, "t2_10min_ais_visualisation.png"))

        # Try Export download button first
        exp = target_fr.locator("button:has-text('Export'):visible")
        print("Export buttons visible:", exp.count())
        if exp.count() > 0:
            try:
                with page.expect_download(timeout=30000) as dl_info:
                    exp.first.click()
                dl = dl_info.value
                out_csv = os.path.join(out_dir, f"t2_10min_ais_2026_{dl.suggested_filename}")
                dl.save_as(out_csv)
                print("DOWNLOADED CSV:", out_csv)
                browser.close()
                return
            except Exception as e:
                print("Download error:", e)

        # Fallback: scrape the visible visualisation table directly to CSV
        rows = target_fr.evaluate(
            """() => {
                let best = [];
                for (const tbl of document.querySelectorAll('table')) {
                    const trs = Array.from(tbl.querySelectorAll('tr'));
                    if (trs.length > best.length) {
                        best = trs.map(tr => Array.from(tr.querySelectorAll('th, td')).map(c => (c.innerText || '').trim()));
                    }
                }
                return best.filter(r => r.some(c => c.length > 0));
            }"""
        )
        out_csv = os.path.join(out_dir, "t2_10min_ais_2026_table.csv")
        with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows(rows)
        print(f"Scraped table rows: {len(rows)} -> {out_csv}")

        browser.close()


if __name__ == "__main__":
    main()
