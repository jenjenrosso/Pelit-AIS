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
    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]

    requests_log = []

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            viewport={"width": 1440, "height": 900},
        )
        page = context.new_page()

        def on_req(req):
            if "MessageService" in req.url:
                requests_log.append((req.method, req.url, req.post_data))

        page.on("request", on_req)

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
                    break
        page.wait_for_timeout(3000)

        nav.get_by_text("Logs", exact=True).first.click()
        page.wait_for_timeout(2500)

        requests_log.clear()
        _, loc = find_clickable(page, "10 min. Series")
        if loc:
            loc.click()
            page.wait_for_timeout(2500)

            # Check first signal checkbox (e.g., BHA10FE012 or first visible checkbox)
            log_fr = get_frame(page, "log")
            if log_fr:
                cbs = log_fr.locator("input[type='checkbox']:visible").all()
                if len(cbs) > 0:
                    cbs[0].check()
                    page.wait_for_timeout(800)
                vis_btns = log_fr.locator("button:has-text('Visualisation'):visible")
                if vis_btns.count() > 0:
                    vis_btns.first.click()
                    page.wait_for_timeout(3500)

        print(f"Captured {len(requests_log)} MessageService requests:")
        for i, (m, u, body) in enumerate(requests_log[-5:], 1):
            print(f"\n--- Request {i}: {m} {u} ---")
            print((body or "")[:1200])

        browser.close()


if __name__ == "__main__":
    main()
