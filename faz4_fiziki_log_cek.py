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


def extract_log_table(page):
    """Extract the largest table across all content frames as list of rows."""
    best = []
    for fr in page.frames:
        if fr.name in ("nav", "header", "footer", "debug", "activity", "receiving"):
            continue
        try:
            rows = fr.evaluate(
                """() => {
                    let b = [];
                    for (const tbl of document.querySelectorAll('table')) {
                        const trs = Array.from(tbl.querySelectorAll('tr'));
                        if (trs.length > b.length) {
                            b = trs.map(tr => Array.from(tr.querySelectorAll('th, td')).map(c => (c.innerText || '').trim().replace(/\\s+/g, ' ')));
                        }
                    }
                    return b.filter(r => r.some(c => c.length > 0));
                }"""
            )
            if len(rows) > len(best):
                best = rows
        except Exception:
            pass
    return best


def save_csv(path, rows):
    with open(path, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerows(rows)


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "scada_tam_analiz", "04_fiziki_loglar")
    os.makedirs(out_dir, exist_ok=True)

    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]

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
        page.wait_for_timeout(4000)

        # Select WEA -> T2 (02/94977 N163d)
        header_selects = header.locator("select").all()
        for idx, text in enumerate(header_selects[0].locator("option").all_text_contents()):
            if text.strip().upper() == "WEA":
                header_selects[0].select_option(index=idx)
                page.wait_for_timeout(1500)
                break
        for sel in header.locator("select").all():
            for idx, text in enumerate(sel.locator("option").all_text_contents()):
                if "94977" in text:
                    sel.select_option(index=idx)
                    print("Selected T2:", text)
                    break
        page.wait_for_timeout(3500)

        # Open Logs
        nav.get_by_text("Logs", exact=True).first.click()
        page.wait_for_timeout(3000)

        tabs = [
            ("Alarm Log", "t2_alarm_log.csv"),
            ("Command Log", "t2_command_log.csv"),
            ("Active Alarms", "t2_active_alarms.csv"),
            ("Alarm History", "t2_alarm_history.csv"),
            ("Event History", "t2_event_history.csv"),
            ("Fast Log", "t2_fast_log.csv"),
        ]

        for label, fname in tabs:
            _, loc = find_clickable(page, label)
            if not loc:
                print(f"  Tab not found: {label}")
                continue
            loc.click()
            page.wait_for_timeout(2500)
            rows = extract_log_table(page)
            out_path = os.path.join(out_dir, fname)
            save_csv(out_path, rows)
            print(f"  Saved {fname}: {len(rows)} rows")

        # Also capture AIS Performance Report screenshot for T2 (01.01.2026 - 21.12.2026)
        nav.get_by_text("Reports", exact=True).first.click()
        page.wait_for_timeout(3000)
        report_fr = get_frame(page, "report")
        if report_fr:
            ais_row = report_fr.get_by_text("AIS Performance Report", exact=True)
            if ais_row.count() > 0:
                ais_row.first.click()
                page.wait_for_timeout(1500)
                # Set Date from to 01 jan 2026 if dropdowns exist
                selects = report_fr.locator("select:visible").all()
                if len(selects) >= 3:
                    try:
                        selects[0].select_option(label="1")
                    except Exception:
                        pass
                    try:
                        selects[1].select_option(label="jan")
                    except Exception:
                        pass
                    try:
                        selects[2].select_option(label="2026")
                    except Exception:
                        pass
                page.wait_for_timeout(1000)
                vis_btns = report_fr.locator("button:has-text('Visualisation'):visible")
                if vis_btns.count() > 0:
                    vis_btns.first.click()
                    page.wait_for_timeout(4000)
                    page.screenshot(path=os.path.join(out_dir, "t2_ais_performance_report_2026.png"))
                    print("  Saved t2_ais_performance_report_2026.png")

        browser.close()
    print("Phase 4 completed!")


if __name__ == "__main__":
    main()
