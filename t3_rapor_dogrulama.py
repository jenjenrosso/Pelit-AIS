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
    out_dir = os.path.join(base_dir, "scada_tam_analiz", "06_t3_dogrulama")
    os.makedirs(out_dir, exist_ok=True)
    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]

    signals = ["UZT10CT001", "MDL10FS001", "ANA486", "ANA581", "ANA582", "ANA457", "ANA285", "ANA523"]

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
            if nav and header and header.locator("select").count() >= 2:
                if header.locator("select").nth(0).locator("option").count() >= 4:
                    break
            page.wait_for_timeout(1000)
        page.wait_for_timeout(3000)

        # Select WEA -> T3 (03/94978 N163d)
        hs = header.locator("select").all()
        print("Dropdown 0 options:", hs[0].locator("option").all_text_contents())
        hs[0].select_option(label="WEA")
        page.wait_for_timeout(2500)
        opts1 = header.locator("select").nth(1).locator("option").all_text_contents()
        for idx, text in enumerate(opts1):
            if "94978" in text:
                header.locator("select").nth(1).select_option(index=idx)
                print("Selected T3:", text)
                break
        page.wait_for_timeout(4000)

        # --- 1. SCADA AIS Performance Report (26.11.2026 -> 21.12.2026) ---
        nav.get_by_text("Reports", exact=True).first.click()
        page.wait_for_timeout(2500)
        rfr, ais_loc = find_clickable(page, "AIS Performance Report")
        rep_rows = []
        if rfr and ais_loc:
            ais_loc.click()
            page.wait_for_timeout(1200)
            sels = rfr.locator("select:visible").all()
            if len(sels) >= 6:
                sels[2].select_option(value="2026")
                sels[1].select_option(value="11")
                page.wait_for_timeout(150)
                sels[0].select_option(value="26")
                sels[5].select_option(value="2026")
                sels[4].select_option(value="12")
                page.wait_for_timeout(150)
                sels[3].select_option(value="21")
            page.wait_for_timeout(400)
            rfr.locator("button:has-text('Visualisation'):visible").first.click()
            page.wait_for_timeout(5000)
            page.screenshot(path=os.path.join(out_dir, "t3_scada_ais_report_26nov_21dec.png"))
            rep_rows = rfr.evaluate(
                """() => {
                    const out = [];
                    for (const tr of document.querySelectorAll('tr')) {
                        const tds = Array.from(tr.querySelectorAll('td, th')).map(c => (c.innerText || '').trim());
                        if (tds.length >= 2 && tds[0]) out.push(tds.slice(0, 3));
                    }
                    return out;
                }"""
            )
        with open(os.path.join(out_dir, "t3_scada_report.csv"), "w", newline="", encoding="utf-8-sig") as f:
            csv.writer(f).writerows(rep_rows)
        print(f"SCADA Report rows scraped: {len(rep_rows)}")

        # --- 2. Logs -> 10 min. Series (26.11.2026 -> 21.12.2026 in 2 chunks) ---
        nav.get_by_text("Logs", exact=True).first.click()
        page.wait_for_timeout(2000)
        _, loc = find_clickable(page, "10 min. Series")
        loc.click()
        page.wait_for_timeout(2000)

        tfr = next((f for f in page.frames if "tenMinTimeSeriesFrame" in f.name), None)
        page_sel = tfr.locator("#pageSelect")
        remaining = set(signals)
        for pi in range(page_sel.locator("option").count()):
            if not remaining:
                break
            page_sel.select_option(index=pi)
            page.wait_for_timeout(500)
            for sid in list(remaining):
                found = tfr.evaluate(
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
        print(f"Selected 10-min signals: {8 - len(remaining)} / 8")

        all_rows = []
        hdr = []
        for (fd, fm, td, tm) in [
            (26, 11, 30, 11),
            (1, 12, 5, 12),
            (6, 12, 10, 12),
            (11, 12, 15, 12),
            (16, 12, 20, 12),
            (21, 12, 21, 12),
        ]:
            sel_btn = tfr.locator("button:has-text('Selection'):visible")
            if sel_btn.count() > 0:
                sel_btn.first.click()
                page.wait_for_timeout(300)
            tfr.locator("#fromYear").select_option(value="2026")
            tfr.locator("#fromMonth").select_option(value=str(fm))
            page.wait_for_timeout(120)
            tfr.locator("#fromDay").select_option(value=str(fd))
            tfr.locator("#toYear").select_option(value="2026")
            tfr.locator("#toMonth").select_option(value=str(tm))
            page.wait_for_timeout(120)
            tfr.locator("#toDay").select_option(value=str(td))
            page.wait_for_timeout(300)

            tfr.locator("button:has-text('Visualisation'):visible").first.click()
            chunk_rows = []
            for _ in range(25):
                page.wait_for_timeout(1500)
                res = tfr.evaluate(
                    """() => {
                        const out = [];
                        let hdr = [];
                        for (const t of document.querySelectorAll('table')) {
                            const ths = Array.from(t.querySelectorAll('thead th, th')).map(c => (c.innerText || '').trim().replace(/\\s+/g, ' '));
                            if (ths.length >= 4 && ths[0].toLowerCase().includes('date')) hdr = ths;
                        }
                        for (const tr of document.querySelectorAll('tr')) {
                            const tds = Array.from(tr.querySelectorAll('td')).map(c => (c.innerText || '').trim());
                            if (tds.length >= 4 && /^\\d{2}\\.\\d{2}\\.\\d{4}\\s+\\d{2}:\\d{2}:\\d{2}$/.test(tds[0])) {
                                out.push(tds);
                            }
                        }
                        return {hdr, out};
                    }"""
                )
                if res["out"]:
                    chunk_rows = res["out"]
                    if not hdr and res["hdr"]:
                        hdr = res["hdr"]
                    break
            print(f"  Chunk {fd:02d}.{fm:02d}->{td:02d}.{tm:02d}: {len(chunk_rows)} rows")
            all_rows.extend(chunk_rows)

        out_csv = os.path.join(out_dir, "t3_10min_26nov_21dec.csv")
        with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            if hdr:
                w.writerow(hdr)
            w.writerows(all_rows)
        print(f"Saved 10-min CSV: {len(all_rows)} rows -> {out_csv}")
        browser.close()


if __name__ == "__main__":
    main()
