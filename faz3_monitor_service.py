import os
import re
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


def safe_name(s: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_]+", "_", s.strip().lower()).strip("_")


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
    out_dir = os.path.join(base_dir, "scada_tam_analiz", "03_monitor_service_ekranlar")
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
                    break
        page.wait_for_timeout(3500)

        # Monitor
        print("=== Monitor ===")
        nav.get_by_text("Monitor", exact=True).first.click()
        page.wait_for_timeout(2500)
        for tab in ("Overview", "Temperature", "Press./Sys.", "Yaw", "Pitch", "Grid", "Options"):
            _, loc = find_clickable(page, tab)
            if loc:
                try:
                    loc.click()
                    page.wait_for_timeout(1500)
                    fn = f"monitor_{safe_name(tab)}.png"
                    page.screenshot(path=os.path.join(out_dir, fn))
                    print("  Saved", fn)
                except Exception as e:
                    print("  Skip", tab, e)

        # Monitor2
        print("=== Monitor2 ===")
        nav.get_by_text("Monitor2", exact=True).first.click()
        page.wait_for_timeout(2500)
        page.screenshot(path=os.path.join(out_dir, "monitor2_default.png"))
        print("  Saved monitor2_default.png")

        # Service (read-only!)
        print("=== Service ===")
        nav.get_by_text("Service", exact=True).first.click()
        page.wait_for_timeout(2500)
        for tab in ("Limitations", "Turbine", "Cooling", "Options"):
            _, loc = find_clickable(page, tab)
            if loc:
                try:
                    loc.click()
                    page.wait_for_timeout(1500)
                    fn = f"service_{safe_name(tab)}.png"
                    page.screenshot(path=os.path.join(out_dir, fn))
                    print("  Saved", fn)
                except Exception as e:
                    print("  Skip", tab, e)

        browser.close()
    print("Phase 3 completed!")


if __name__ == "__main__":
    main()
