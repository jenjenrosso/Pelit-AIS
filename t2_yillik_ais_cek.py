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

    targets = [
        "BHA10FE012", "MDL10FS001", "UZT10CT001",
        "ANA285", "ANA457", "ANA477", "ANA478", "ANA479",
        "ANA486", "ANA581", "ANA582",
    ]

    # Start with Nov & Dec 2026 (known icing/AIS season!), in 7-10 day chunks so UI never times out
    chunks = [
        (1, 11, 10, 11),
        (11, 11, 20, 11),
        (21, 11, 30, 11),
        (1, 12, 10, 12),
        (11, 12, 21, 12),
    ]

    all_rows = []
    header_row = None

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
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

        # Select all 11 signals once
        page_sel = target_fr.locator("#pageSelect")
        page_count = page_sel.locator("option").count()
        remaining = set(targets)
        for pi in range(page_count):
            if not remaining:
                break
            page_sel.select_option(index=pi)
            page.wait_for_timeout(800)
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
        print(f"Selected signals: {len(targets) - len(remaining)} / {len(targets)}")

        # Pull each month (newest -> oldest or Jan -> Dec)
        for fd, fm, td, tm in chunks:
            # Make sure Selection tab is active
            sel_btn = target_fr.locator("button:has-text('Selection'):visible")
            if sel_btn.count() > 0:
                sel_btn.first.click()
                page.wait_for_timeout(400)

            target_fr.locator("#fromYear").select_option(value="2026")
            target_fr.locator("#fromMonth").select_option(value=str(fm))
            page.wait_for_timeout(150)
            target_fr.locator("#fromDay").select_option(value=str(fd))
            target_fr.locator("#toYear").select_option(value="2026")
            target_fr.locator("#toMonth").select_option(value=str(tm))
            page.wait_for_timeout(150)
            target_fr.locator("#toDay").select_option(value=str(td))
            page.wait_for_timeout(300)

            vis_btn = target_fr.locator("button:has-text('Visualisation'):visible")
            if vis_btn.count() > 0:
                vis_btn.first.click()
            page.wait_for_timeout(8000)

            # Scrape the exact same way as working t2_10min_export_v2.py
            tbl = target_fr.evaluate(
                """() => {
                    let best = [];
                    for (const t of document.querySelectorAll('table')) {
                        const trs = Array.from(t.querySelectorAll('tr'));
                        if (trs.length > best.length) {
                            best = trs.map(tr => Array.from(tr.querySelectorAll('th, td')).map(c => (c.innerText || '').trim()));
                        }
                    }
                    return {hdr: [], rows: best.filter(r => r.some(c => c.length > 0))};
                }"""
            )
            if not header_row and tbl["hdr"]:
                header_row = tbl["hdr"]
            if fm == 11 and fd == 1:
                page.screenshot(path=os.path.join(out_dir, "debug_chunk_nov1.png"))
            month_rows = tbl["rows"]
            print(f"  {fm:02d}/2026 ({fd:02d}.{fm:02d} -> {td:02d}.{tm:02d}): {len(month_rows)} rows")
            all_rows.extend(month_rows)

        browser.close()

    out_csv = os.path.join(out_dir, "t2_10min_ais_2026_full.csv")
    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if header_row:
            w.writerow(header_row)
        w.writerows(all_rows)
    print(f"\nSAVED: {out_csv} (total data rows: {len(all_rows)})")


if __name__ == "__main__":
    main()
