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
    out_dir = os.path.join(base_dir, "scada_harita", "logs_canli")
    os.makedirs(out_dir, exist_ok=True)

    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]
    username = env["SCADA_USERNAME"]
    password = env["SCADA_PASSWORD"]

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
                "userName": username,
                "pw": password,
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

        # Switch to WEA -> 01/94976 N163d
        header_selects = header.locator("select").all()
        for idx, text in enumerate(header_selects[0].locator("option").all_text_contents()):
            if text.strip().upper() == "WEA":
                header_selects[0].select_option(index=idx)
                page.wait_for_timeout(2000)
                break
        for sel in header.locator("select").all():
            for idx, text in enumerate(sel.locator("option").all_text_contents()):
                if "94976" in text:
                    sel.select_option(index=idx)
                    break
        page.wait_for_timeout(4000)

        # Click Logs in turbine (WEA) mode
        nav.get_by_text("Logs", exact=True).first.click()
        page.wait_for_timeout(3500)
        page.screenshot(path=os.path.join(out_dir, "wea_logs_00_default.png"))
        print("Saved wea_logs_00_default.png")

        # Also click Reports in turbine (WEA) mode
        nav.get_by_text("Reports", exact=True).first.click()
        page.wait_for_timeout(3000)
        page.screenshot(path=os.path.join(out_dir, "wea_reports_00_default.png"))
        print("Saved wea_reports_00_default.png")

        browser.close()


if __name__ == "__main__":
    main()
