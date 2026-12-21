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


def find_clickable(page, text, frame_names=("content", "tech", "monitor")):
    for name in frame_names:
        fr = get_frame(page, name)
        if not fr:
            continue
        loc = fr.get_by_text(text, exact=True)
        if loc.count() > 0:
            return fr, loc.first
    # Fallback: search all frames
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
    out_dir = os.path.join(base_dir, "scada_harita")
    os.makedirs(out_dir, exist_ok=True)

    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]
    username = env["SCADA_USERNAME"]
    password = env["SCADA_PASSWORD"]

    results = {}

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
                    print("Selected turbine:", text)
                    break
        page.wait_for_timeout(4000)

        # Open Tech.
        nav.get_by_text("Tech.", exact=True).first.click()
        page.wait_for_timeout(3000)
        tech = get_frame(page, "tech")
        if not tech:
            print("ERROR: tech frame not found")
            browser.close()
            return

        # 1. Tech. -> AIS
        print("\n=== Tech. -> AIS ===")
        try:
            _, loc = find_clickable(page, "AIS")
            if loc:
                loc.click()
                page.wait_for_timeout(2500)
                page.screenshot(path=os.path.join(out_dir, "tech_ais.png"))
                tech = get_frame(page, "tech") or tech
                ais_txt = tech.inner_text("body")
                results["Tech. -> AIS"] = [l.strip() for l in ais_txt.splitlines() if l.strip()]
                print(f"Saved tech_ais.png ({len(results['Tech. -> AIS'])} lines)")
            else:
                print("AIS tab not found in any frame!")
        except Exception as e:
            print("AIS error:", e)

        # 2. Tech. -> Digital I/O (6 sub-tabs)
        print("\n=== Tech. -> Digital I/O ===")
        dio_subtabs = ["Bottombox", "Topbox (DI)", "Topbox (DO)", "Topbox (SIS)", "Pitch Hub", "WSM"]
        try:
            _, dloc = find_clickable(page, "Digital I/O")
            if dloc:
                dloc.click()
                page.wait_for_timeout(2000)
                for si, st in enumerate(dio_subtabs):
                    _, loc = find_clickable(page, st)
                    if not loc:
                        print(f"  Subtab not found: {st}")
                        continue
                    loc.click()
                    page.wait_for_timeout(1500)
                    fname = f"tech_dio_{si+1}_{safe_name(st)}.png"
                    page.screenshot(path=os.path.join(out_dir, fname))
                    tech = get_frame(page, "tech") or tech
                    txt = tech.inner_text("body")
                    lines = [l.strip() for l in txt.splitlines() if l.strip()]
                    hits = [l for l in lines if any(k in l.lower() for k in ("ais", "ice", "heat", "htr", "temp", "humid", "dew", "rbl", "vib", "met"))]
                    results[f"Tech. -> Digital I/O -> {st}"] = {
                        "screenshot": fname,
                        "total_lines": len(lines),
                        "ice_ais_hits": hits,
                    }
                    print(f"  Saved {fname} ({len(lines)} lines, {len(hits)} AIS/ice hits)")
            else:
                print("Digital I/O tab not found!")
        except Exception as e:
            print("Digital I/O error:", e)

        # 3. Tech. -> RBL and VIB
        for tab in ("RBL", "VIB"):
            print(f"\n=== Tech. -> {tab} ===")
            try:
                _, loc = find_clickable(page, tab)
                if loc:
                    loc.click()
                    page.wait_for_timeout(2000)
                    fname = f"tech_{safe_name(tab)}.png"
                    page.screenshot(path=os.path.join(out_dir, fname))
                    tech = get_frame(page, "tech") or tech
                    lines = [l.strip() for l in tech.inner_text("body").splitlines() if l.strip()]
                    results[f"Tech. -> {tab}"] = {"screenshot": fname, "lines_preview": lines[:60]}
                    print(f"  Saved {fname} ({len(lines)} lines)")
            except Exception as e:
                print(f"  {tab} error:", e)

        # 4. Tech. -> Analog I/O (scan pages 1-14 for AIS/Ice/Temp/Humid/Dew/RBL/VIB keywords)
        print("\n=== Tech. -> Analog I/O (Pages 1-14) ===")
        try:
            _, aloc = find_clickable(page, "Analog I/O")
            if aloc:
                aloc.click()
                page.wait_for_timeout(2000)
                analog_map = {}
                for pg in range(1, 15):
                    _, ploc = find_clickable(page, f"Page {pg}")
                    if not ploc:
                        continue
                    ploc.click()
                    page.wait_for_timeout(1200)
                    tech = get_frame(page, "tech") or tech
                    lines = [l.strip() for l in tech.inner_text("body").splitlines() if l.strip()]
                    hits = [l for l in lines if any(k in l.lower() for k in ("ais", "ice", "icing", "heat", "htr", "temp", "humid", "dew", "rbl", "vib", "ana", "uzt", "mdl", "bha"))]
                    if hits:
                        analog_map[f"Page {pg}"] = hits
                        print(f"  Page {pg}: {len(hits)} relevant signals")
                results["Tech. -> Analog I/O (AIS/Ice/Sensor Map)"] = analog_map
        except Exception as e:
            print("Analog I/O error:", e)

        with open(os.path.join(out_dir, "ais_sinyal_haritasi.json"), "w", encoding="utf-8") as f:
            json.dump(results, f, ensure_ascii=False, indent=2)

        browser.close()
    print("\nAIS targeted scan completed!")


if __name__ == "__main__":
    main()
