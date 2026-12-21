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


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]

    captured = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            viewport={"width": 1440, "height": 900},
        )
        page = context.new_page()

        def on_response(resp):
            u = resp.url
            if "/services/" in u or "report" in u.lower() or "10min" in u.lower() or "series" in u.lower():
                if not any(u.endswith(ext) for ext in (".gif", ".png", ".css", ".js")):
                    captured.append((resp.request.method, resp.status, u))

        page.on("response", on_response)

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

        header_selects = header.locator("select").all()
        for idx, text in enumerate(header_selects[0].locator("option").all_text_contents()):
            if text.strip().upper() == "WEA":
                header_selects[0].select_option(index=idx)
                page.wait_for_timeout(1500)
                break
        for sel in header.locator("select").all():
            for idx, text in enumerate(sel.locator("option").all_text_contents()):
                if "94976" in text:
                    sel.select_option(index=idx)
                    break
        page.wait_for_timeout(3000)

        captured.clear()
        nav.get_by_text("Reports", exact=True).first.click()
        page.wait_for_timeout(2500)

        report_fr = get_frame(page, "report")
        if report_fr:
            ais_row = report_fr.get_by_text("AIS Performance Report", exact=True)
            if ais_row.count() > 0:
                ais_row.first.click()
                page.wait_for_timeout(1500)
                # Click visible Visualisation button inside report frame
                vis_btns = report_fr.locator("button:has-text('Visualisation'):visible")
                if vis_btns.count() > 0:
                    vis_btns.first.click()
                    page.wait_for_timeout(3500)

        print("=== CAPTURED REPORT ENDPOINTS ===")
        for m, st, u in captured:
            print(f"  {m} {st} {u}")

        browser.close()


if __name__ == "__main__":
    main()
