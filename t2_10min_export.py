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

    target_ids = ["BHA10FE012", "MDL10FS001", "UZT10CT001"]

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

        # WEA -> T2 (02/94977 N163d)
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

        # Open Logs -> 10 min. Series
        nav.get_by_text("Logs", exact=True).first.click()
        page.wait_for_timeout(2500)
        _, loc = find_clickable(page, "10 min. Series")
        if not loc:
            print("ERROR: 10 min. Series tab not found")
            browser.close()
            return
        loc.click()
        page.wait_for_timeout(2500)

        # Find the frame containing the signal table
        target_fr = None
        for fr in page.frames:
            if fr.name in ("nav", "header", "footer", "debug"):
                continue
            try:
                if fr.get_by_text("BHA10FE012", exact=True).count() > 0:
                    target_fr = fr
                    break
            except Exception:
                pass

        if not target_fr:
            print("ERROR: Signal table frame not found")
            browser.close()
            return

        print("Found signal table in frame:", target_fr.name)
        for sid in target_ids:
            try:
                row = target_fr.locator("tr", has_text=sid).first
                cb = row.locator("input[type='checkbox']").first
                if cb.count() > 0:
                    cb.check()
                    print("  Checked:", sid)
            except Exception as e:
                print("  Could not check", sid, e)

        page.wait_for_timeout(1000)

        # Click Visualisation
        vis = target_fr.locator("button:has-text('Visualisation'):visible")
        if vis.count() > 0:
            vis.first.click()
            print("Clicked Visualisation, waiting for data...")
            page.wait_for_timeout(5000)
        page.screenshot(path=os.path.join(out_dir, "t2_10min_series_vis.png"))

        # Check for Export button
        exp = target_fr.locator("button:has-text('Export'):visible")
        print("Export buttons visible:", exp.count())
        if exp.count() > 0:
            with page.expect_download(timeout=30000) as dl_info:
                exp.first.click()
            dl = dl_info.value
            save_path = os.path.join(out_dir, f"t2_10min_series_export_{dl.suggested_filename}")
            dl.save_as(save_path)
            print("DOWNLOADED:", save_path)

        browser.close()


if __name__ == "__main__":
    main()
