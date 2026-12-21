import json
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


def get_visible_nav_buttons(nav):
    try:
        return nav.evaluate(
            """() => {
                const out = [];
                for (const el of document.querySelectorAll('button, a, div, td')) {
                    const style = window.getComputedStyle(el);
                    if (style.display === 'none' || style.visibility === 'hidden') continue;
                    const rect = el.getBoundingClientRect();
                    if (rect.width === 0 || rect.height === 0) continue;
                    if (el.tagName === 'BUTTON') {
                        const t = (el.innerText || '').trim();
                        if (t && !out.includes(t)) out.push(t);
                    }
                }
                return out;
            }"""
        )
    except Exception:
        return []


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "scada_tam_analiz", "01_mod_karsilastirma")
    os.makedirs(out_dir, exist_ok=True)

    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]

    summary = {}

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

        modes = ["MULTIPLE", "GROUPS", "UNITS", "CWE", "MFR", "WEA"]

        for mode in modes:
            print(f"\n=== MODE: {mode} ===")
            selects = header.locator("select").all()
            if len(selects) < 2:
                continue
            opts0 = selects[0].locator("option").all_text_contents()
            matched_idx = None
            for i, t in enumerate(opts0):
                if t.strip().upper() == mode:
                    matched_idx = i
                    break
            if matched_idx is None:
                print(f"  Mode {mode} not found in {opts0}")
                continue

            selects[0].select_option(index=matched_idx)
            page.wait_for_timeout(2500)

            # Read units in second dropdown
            selects = header.locator("select").all()
            units = selects[1].locator("option").all_text_contents() if len(selects) > 1 else []
            # For WEA, specifically pick T2 (02/94977)
            selected_unit = units[0] if units else ""
            if mode == "WEA":
                for ui, ut in enumerate(units):
                    if "94977" in ut:
                        selects[1].select_option(index=ui)
                        selected_unit = ut
                        page.wait_for_timeout(3000)
                        break

            nav_btns = get_visible_nav_buttons(nav)
            shot = f"mod_{safe_name(mode)}.png"
            page.screenshot(path=os.path.join(out_dir, shot))

            summary[mode] = {
                "selected_unit": selected_unit,
                "unit_count": len([u for u in units if u.strip() and not u.startswith("---")]),
                "units": units,
                "visible_nav_buttons": nav_btns,
                "screenshot": shot,
            }
            print(f"  Units ({summary[mode]['unit_count']}): {units[:8]}{'...' if len(units) > 8 else ''}")
            print(f"  Selected: {selected_unit}")
            print(f"  Nav buttons: {nav_btns}")

        with open(os.path.join(out_dir, "mod_ozet.json"), "w", encoding="utf-8") as f:
            json.dump(summary, f, ensure_ascii=False, indent=2)

        browser.close()
    print("\nPhase 1 completed!")


if __name__ == "__main__":
    main()
