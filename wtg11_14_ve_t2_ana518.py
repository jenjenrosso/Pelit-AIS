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


def pull_turbine_signals(page, nav, header, serial_substr, label, targets, out_csv):
    print(f"\n=== Pulling {label} ({serial_substr}) ===")
    hs = header.locator("select").all()
    for idx, text in enumerate(hs[0].locator("option").all_text_contents()):
        if text.strip().upper() == "WEA":
            hs[0].select_option(index=idx)
            page.wait_for_timeout(1200)
            break
    found_unit = False
    for sel in header.locator("select").all():
        for idx, text in enumerate(sel.locator("option").all_text_contents()):
            if serial_substr in text:
                sel.select_option(index=idx)
                print("  Selected unit:", text)
                found_unit = True
                break
        if found_unit:
            break
    if not found_unit:
        print("  ERROR: Unit not found!")
        return

    page.wait_for_timeout(3000)
    nav.get_by_text("Logs", exact=True).first.click()
    page.wait_for_timeout(2000)
    _, loc = find_clickable(page, "10 min. Series")
    if not loc:
        print("  ERROR: 10 min. Series tab not found!")
        return
    loc.click()
    page.wait_for_timeout(2000)

    target_fr = next((f for f in page.frames if "tenMinTimeSeriesFrame" in f.name), None)
    if not target_fr:
        print("  ERROR: tenMinTimeSeriesFrame not found!")
        return

    # Make sure Selection tab is active and list is cleared
    sel_btn = target_fr.locator("button:has-text('Selection'):visible")
    if sel_btn.count() > 0:
        sel_btn.first.click()
        page.wait_for_timeout(400)
    clr = target_fr.locator("button:has-text('Clear List'):visible")
    if clr.count() > 0:
        clr.first.click()
        page.wait_for_timeout(400)

    # Select signals across pages
    page_sel = target_fr.locator("#pageSelect")
    remaining = set(targets)
    for pi in range(page_sel.locator("option").count()):
        if not remaining:
            break
        page_sel.select_option(index=pi)
        page.wait_for_timeout(600)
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
    print(f"  Selected {len(targets) - len(remaining)} / {len(targets)} signals (missing: {sorted(remaining)})")

    # Set date range 07.11.2026 -> 09.11.2026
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
    rows = []
    hdr = []
    for attempt in range(20):
        page.wait_for_timeout(1500)
        res = target_fr.evaluate(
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
            rows = res["out"]
            hdr = res["hdr"]
            break

    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        if hdr:
            w.writerow(hdr)
        w.writerows(rows)
    print(f"  Saved {len(rows)} rows -> {out_csv}")


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "scada_tam_analiz", "04_fiziki_loglar")
    os.makedirs(out_dir, exist_ok=True)
    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]

    ais_8 = ["UZT10CT001", "MDL10FS001", "BHA10FE012", "ANA285", "ANA477", "ANA478", "ANA479", "ANA486"]
    t2_timers = ["ANA518", "ANA523", "ANA524", "ANA285", "ANA486"]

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

        pull_turbine_signals(
            page, nav, header, "94986", "WTG11", ais_8,
            os.path.join(out_dir, "wtg11_10min_ais_07_09_nov_2026.csv"),
        )
        pull_turbine_signals(
            page, nav, header, "94989", "WTG14", ais_8,
            os.path.join(out_dir, "wtg14_10min_ais_07_09_nov_2026.csv"),
        )
        pull_turbine_signals(
            page, nav, header, "94977", "T2_ANA518", t2_timers,
            os.path.join(out_dir, "t2_10min_ana518_timers_07_09_nov_2026.csv"),
        )

        browser.close()
    print("\nALL DONE!")


if __name__ == "__main__":
    main()
