import os
import re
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


def safe_name(s: str) -> str:
    return re.sub(r"[^a-zA-Z0-9_]+", "_", s.strip().lower()).strip("_")


def get_frame(page, name):
    for f in page.frames:
        if f.name == name:
            return f
    return None


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "scada_kilavuz")
    os.makedirs(out_dir, exist_ok=True)

    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]
    username = env["SCADA_USERNAME"]
    password = env["SCADA_PASSWORD"]

    report_lines = []
    idx = 1

    def shot(page, label):
        nonlocal idx
        fname = f"{idx:02d}_{safe_name(label)}.png"
        page.screenshot(path=os.path.join(out_dir, fname))
        print(f"Saved: {fname}")
        report_lines.append(f"- `{fname}` — {label}")
        idx += 1
        return fname

    with sync_playwright() as p:
        browser = p.chromium.launch(headless=True)
        context = browser.new_context(
            ignore_https_errors=True,
            viewport={"width": 1440, "height": 900},
        )
        page = context.new_page()

        page.goto(url, wait_until="networkidle", timeout=30000)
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
        page.goto(client_url, wait_until="load", timeout=30000)
        nav = None
        for _ in range(30):
            nav = get_frame(page, "nav")
            if nav:
                break
            page.wait_for_timeout(1000)
        page.wait_for_timeout(4000)
        if not nav:
            page.screenshot(path=os.path.join(out_dir, "debug_no_nav.png"))
            print("ERROR: nav frame not found! URL:", page.url, "Frames:", [f.name for f in page.frames])
            browser.close()
            return

        # 1. Start -> Login (default) & Options
        shot(page, "Start - Login")
        start_frame = get_frame(page, "start")
        if start_frame:
            try:
                opt = start_frame.get_by_text("Options", exact=True)
                if opt.count() > 0:
                    opt.first.click()
                    time.sleep(2)
                    shot(page, "Start - Options")
            except Exception as e:
                print("Start->Options error:", e)

        # 2. Top-level menu items in nav frame
        menu_items = [
            ("Farm", "farm"),
            ("Group", "group"),
            ("Logs", "log"),
            ("Reports", "report"),
        ]
        for label, frame_name in menu_items:
            print(f"\n=== Menu: {label} ===")
            try:
                btn = nav.get_by_text(label, exact=True)
                if btn.count() == 0:
                    print(f"  Button '{label}' not found in nav")
                    continue
                btn.first.click()
                time.sleep(4)
                shot(page, label)

                fr = get_frame(page, frame_name)
                if fr:
                    try:
                        # Log visible tab/button text for documentation
                        txt = fr.inner_text("body")
                        snippet = " | ".join(
                            [line.strip() for line in txt.splitlines() if line.strip()][:25]
                        )
                        report_lines.append(f"  - İçerik özeti: {snippet[:400]}")
                    except Exception:
                        pass
            except Exception as e:
                print(f"  Error on {label}: {e}")

        with open(os.path.join(out_dir, "menu_structure.txt"), "w", encoding="utf-8") as f:
            f.write("\n".join(report_lines))

        browser.close()
    print("\nDone! Captured", idx - 1, "screenshots.")


if __name__ == "__main__":
    main()
