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
    out_dir = os.path.join(base_dir, "scada_tam_analiz", "05_wtg11_analiz")
    os.makedirs(out_dir, exist_ok=True)
    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]

    # State & timer signals for WTG11 during 07-09.11.2026
    state_8 = ["ANA457", "ANA581", "ANA582", "ANA490", "ANA523", "ANA524", "ANA285", "ANA486"]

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

        # Select WEA -> WTG11 (11/94986 N163d)
        hs = header.locator("select").all()
        for idx, text in enumerate(hs[0].locator("option").all_text_contents()):
            if text.strip().upper() == "WEA":
                hs[0].select_option(index=idx)
                page.wait_for_timeout(1200)
                break
        for sel in header.locator("select").all():
            for idx, text in enumerate(sel.locator("option").all_text_contents()):
                if "94986" in text:
                    sel.select_option(index=idx)
                    print("Selected WTG11:", text)
                    break
        page.wait_for_timeout(3000)

        # 1. Screenshot Tech. -> AIS -> AIS/WTG State, Enable, Enable2
        nav.get_by_text("Tech.", exact=True).first.click()
        page.wait_for_timeout(2000)
        _, ais_loc = find_clickable(page, "AIS")
        if ais_loc:
            ais_loc.click()
            page.wait_for_timeout(2000)
            for tab, fn in [
                ("AIS/WTG State", "wtg11_ais_state.png"),
                ("Enable", "wtg11_ais_enable.png"),
                ("Enable2", "wtg11_ais_enable2.png"),
            ]:
                _, tloc = find_clickable(page, tab)
                if tloc:
                    tloc.click()
                    page.wait_for_timeout(1500)
                    page.screenshot(path=os.path.join(out_dir, fn))
                    print("Saved", fn)

        # 2. Pull WTG11 state signals (07-09.11.2026)
        nav.get_by_text("Logs", exact=True).first.click()
        page.wait_for_timeout(2500)
        _, loc = find_clickable(page, "10 min. Series")
        loc.click()
        page.wait_for_timeout(2500)

        target_fr = next((f for f in page.frames if "tenMinTimeSeriesFrame" in f.name), None)
        page_sel = target_fr.locator("#pageSelect")
        remaining = set(state_8)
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
        print(f"Selected state signals: {8 - len(remaining)} / 8 (missing: {sorted(remaining)})")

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
        rows, hdr = [], []
        for _ in range(20):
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
                rows, hdr = res["out"], res["hdr"]
                break

        out_csv = os.path.join(out_dir, "wtg11_ais_states_07_09_nov_2026.csv")
        with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
            w = csv.writer(f)
            if hdr:
                w.writerow(hdr)
            w.writerows(rows)
        print(f"Saved {len(rows)} rows -> {out_csv}")

        # 3. Also grab WTG11 Alarm Log (last 1000 rows via Selection tab)
        _, al_loc = find_clickable(page, "Alarm Log")
        if al_loc:
            al_loc.click()
            page.wait_for_timeout(2000)
            page.screenshot(path=os.path.join(out_dir, "wtg11_alarm_log.png"))
            print("Saved wtg11_alarm_log.png")

        browser.close()
    print("WTG11 root-cause capture done!")


if __name__ == "__main__":
    main()
