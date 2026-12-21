import os
import time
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


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "scada_kilavuz")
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

        print("Opening login page...")
        page.goto(url, wait_until="networkidle", timeout=30000)
        page.screenshot(path=os.path.join(out_dir, "00_giris.png"))

        # Log in directly via POST inside the browser context so NC2SESSIONID cookie is set in Chromium
        resp = page.request.post(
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
        print("Login status:", resp.status)

        client_url = "https://10.231.77.228/23.9.20.83ddf14/nc2/client/en_47c36601/client.nc2/index_re.html"
        print("Opening client:", client_url)
        page.goto(client_url, wait_until="load", timeout=30000)
        time.sleep(5)
        page.screenshot(path=os.path.join(out_dir, "01_ana_ekran.png"))

        print("Title:", page.title())
        print("Frames:", [(f.name, f.url) for f in page.frames])
        body_text = page.inner_text("body")
        print("Body text preview (first 1000 chars):")
        print(body_text[:1000])

        browser.close()


if __name__ == "__main__":
    main()
