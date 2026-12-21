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
    return re.sub(r"[^a-zA-Z0-9_]+", "_", s.strip().lower()).strip("_")[:50]


def get_frame(page, name):
    for f in page.frames:
        if f.name == name:
            return f
    return None


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "scada_harita")
    os.makedirs(out_dir, exist_ok=True)

    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]
    username = env["SCADA_USERNAME"]
    password = env["SCADA_PASSWORD"]

    # Track everything we discover
    inventory = {}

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

        # Wait for nav & header frames using wait_for_timeout (doesn't block event loop!)
        nav = header = None
        for _ in range(30):
            nav = get_frame(page, "nav")
            header = get_frame(page, "header")
            if nav and header:
                break
            page.wait_for_timeout(1000)
        page.wait_for_timeout(4000)

        if not nav or not header:
            print("ERROR: nav or header frame missing!")
            browser.close()
            return

        # Switch first dropdown from GROUPS to TURBINES (if present), then pick 94976 N163d
        header_selects = header.locator("select").all()
        if len(header_selects) >= 1:
            first_opts = header_selects[0].locator("option").all_text_contents()
            print("Header select 0 options:", first_opts)
            for idx, text in enumerate(first_opts):
                if text.strip().upper() == "WEA":
                    header_selects[0].select_option(index=idx)
                    print("Switched select 0 to:", text)
                    page.wait_for_timeout(2000)
                    break

        selected = False
        for sel in header.locator("select").all():
            opts = sel.locator("option").all_text_contents()
            for idx, text in enumerate(opts):
                if "94976" in text:
                    sel.select_option(index=idx)
                    print("Selected turbine:", text)
                    selected = True
                    break
            if selected:
                break

        if not selected:
            for i, sel in enumerate(header.locator("select").all()):
                print(f"Header select {i}:", sel.locator("option").all_text_contents()[:15])
            browser.close()
            return

        page.wait_for_timeout(4000)

        # Inspect left menu buttons
        nav_text = nav.inner_text("body")
        print("Left menu buttons after selecting turbine:", [l.strip() for l in nav_text.splitlines() if l.strip()])

        def capture_frame_tabs(menu_label, frame_name, capture_subtabs_for=None):
            print(f"\n=== {menu_label} (frame={frame_name}) ===")
            inventory[menu_label] = {}
            btn = nav.get_by_text(menu_label, exact=True)
            if btn.count() == 0:
                print(f"  Button '{menu_label}' not found in nav")
                return
            btn.first.click()
            page.wait_for_timeout(3000)

            fr = get_frame(page, frame_name)
            if not fr:
                print(f"  Frame '{frame_name}' not found")
                return

            # Take overview screenshot
            shot_file = f"{safe_name(menu_label)}_00_default.png"
            page.screenshot(path=os.path.join(out_dir, shot_file))

            # Discover top-level tabs inside the frame
            # Nordex NC2 uses <td>/<div>/<a> elements with class containing 'tab'
            tab_info = fr.evaluate(
                """() => {
                    const out = [];
                    const els = document.querySelectorAll('.tab, .tabSelected, .tabActive, .tabInactive, td[class*="tab"], div[class*="tab"], li[class*="tab"]');
                    for (const el of els) {
                        const t = (el.innerText || '').trim();
                        if (t && t.length < 40 && !t.includes('\\n')) {
                            out.push({text: t, cls: el.className, y: Math.round(el.getBoundingClientRect().top)});
                        }
                    }
                    return out;
                }"""
            )
            # Deduplicate by text preserving order, keep only top row (lowest y band)
            seen = set()
            top_tabs = []
            for item in tab_info:
                if item["text"] not in seen and item["y"] < 60:
                    seen.add(item["text"])
                    top_tabs.append(item["text"])

            print(f"  Top tabs found ({len(top_tabs)}):", top_tabs)
            inventory[menu_label]["_tabs"] = top_tabs
            inventory[menu_label]["pages"] = {}

            for ti, tab_name in enumerate(top_tabs):
                try:
                    tloc = fr.get_by_text(tab_name, exact=True)
                    if tloc.count() == 0:
                        continue
                    tloc.first.click()
                    page.wait_for_timeout(2000)

                    fname = f"{safe_name(menu_label)}_{ti+1:02d}_{safe_name(tab_name)}.png"
                    page.screenshot(path=os.path.join(out_dir, fname))

                    # Extract visible text summary
                    body_txt = fr.inner_text("body")
                    lines = [l.strip() for l in body_txt.splitlines() if l.strip()]

                    page_entry = {
                        "screenshot": fname,
                        "line_count": len(lines),
                        "lines_preview": lines[:120],
                        "subtabs": {},
                    }

                    # Check for AIS/Ice keywords
                    ice_hits = [l for l in lines if any(k in l.lower() for k in ("ais", "ice", "icing", "buz", "heater", "heating", "ambient", "temp", "humid", "dew", "rbl", "vib", "ana", "uzt", "mdl", "bha"))]
                    page_entry["ice_hits"] = ice_hits[:80]

                    # If this tab has second-row subtabs (like Digital I/O), capture them too
                    if capture_subtabs_for and tab_name in capture_subtabs_for:
                        sub_info = fr.evaluate(
                            """() => {
                                const out = [];
                                const els = document.querySelectorAll('.tab, .tabSelected, .tabActive, .tabInactive, td[class*="tab"], div[class*="tab"], li[class*="tab"]');
                                for (const el of els) {
                                    const t = (el.innerText || '').trim();
                                    const y = Math.round(el.getBoundingClientRect().top);
                                    if (t && t.length < 40 && !t.includes('\\n') && y >= 22 && y < 120) {
                                        out.push(t);
                                    }
                                }
                                return [...new Set(out)];
                            }"""
                        )
                        sub_tabs = [s for s in sub_info if s not in top_tabs]
                        print(f"    Subtabs under '{tab_name}' ({len(sub_tabs)}):", sub_tabs)
                        for si, st_name in enumerate(sub_tabs):
                            try:
                                sloc = fr.get_by_text(st_name, exact=True)
                                if sloc.count() == 0:
                                    continue
                                sloc.first.click()
                                page.wait_for_timeout(1500)
                                sfname = f"{safe_name(menu_label)}_{ti+1:02d}_{safe_name(tab_name)}_{si+1:02d}_{safe_name(st_name)}.png"
                                page.screenshot(path=os.path.join(out_dir, sfname))
                                stxt = fr.inner_text("body")
                                slines = [l.strip() for l in stxt.splitlines() if l.strip()]
                                s_ice = [l for l in slines if any(k in l.lower() for k in ("ais", "ice", "icing", "heater", "heating", "ambient", "temp", "humid", "dew", "rbl", "vib", "ana", "uzt", "mdl", "bha"))]
                                page_entry["subtabs"][st_name] = {
                                    "screenshot": sfname,
                                    "line_count": len(slines),
                                    "ice_hits": s_ice[:80],
                                }
                                print(f"      Saved {sfname} ({len(slines)} lines, {len(s_ice)} AIS/ice hits)")
                            except Exception as se:
                                print(f"      Subtab '{st_name}' error:", se)

                    inventory[menu_label]["pages"][tab_name] = page_entry
                    print(f"  Saved {fname} ({len(lines)} lines, {len(ice_hits)} AIS/ice hits)")
                except Exception as e:
                    print(f"  Tab '{tab_name}' error:", e)

        # Crawl key turbine menus read-only
        capture_frame_tabs("Monitor", "monitor", capture_subtabs_for={"Options", "Temperature"})
        capture_frame_tabs("Tech.", "tech", capture_subtabs_for={"Digital I/O", "Analog I/O", "AIS"})
        capture_frame_tabs("Logs", "log")
        capture_frame_tabs("Reports", "report")

        # Save JSON map
        with open(os.path.join(out_dir, "menu_haritasi.json"), "w", encoding="utf-8") as f:
            json.dump(inventory, f, ensure_ascii=False, indent=2)

        browser.close()
    print("\nDeep crawl completed!")


if __name__ == "__main__":
    main()
