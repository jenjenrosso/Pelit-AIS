import os
import re
import openpyxl
from openpyxl.styles import Font, PatternFill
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


def extract_table_rows_all_frames(page):
    """Extract all <tr> rows from visible tables inside content/tech frames."""
    rows = []
    for fr in page.frames:
        if fr.name in ("nav", "header", "footer", "debug", "activity", "receiving"):
            continue
        try:
            data = fr.evaluate(
                """() => {
                    const out = [];
                    for (const tr of document.querySelectorAll('tr')) {
                        const cells = Array.from(tr.querySelectorAll('th, td')).map(c => (c.innerText || '').trim().replace(/\\s+/g, ' '));
                        if (cells.length >= 2 && cells.some(c => c.length > 0)) {
                            out.push(cells);
                        }
                    }
                    return out;
                }"""
            )
            rows.extend(data)
        except Exception:
            pass
    return rows


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "scada_tam_analiz", "02_tech_ekranlar")
    os.makedirs(out_dir, exist_ok=True)
    xlsx_path = os.path.join(base_dir, "scada_tam_analiz", "SCADA_TECH_ENVANTER.xlsx")

    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]

    analog_rows = []
    digital_rows = []
    param_rows = []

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
                    print("Selected T2:", text)
                    break
        page.wait_for_timeout(3500)

        # Open Tech.
        nav.get_by_text("Tech.", exact=True).first.click()
        page.wait_for_timeout(2500)

        # 1. Analog I/O (all pages 1..16)
        print("\n=== Scanning Analog I/O ===")
        _, aloc = find_clickable(page, "Analog I/O")
        if aloc:
            aloc.click()
            page.wait_for_timeout(2000)
            for pg in range(1, 17):
                _, ploc = find_clickable(page, f"Page {pg}")
                if not ploc:
                    continue
                ploc.click()
                page.wait_for_timeout(1000)
                if pg == 1:
                    page.screenshot(path=os.path.join(out_dir, "t2_analog_io_p01.png"))
                rows = extract_table_rows_all_frames(page)
                for r in rows:
                    if len(r) in (3, 6):
                        if len(r) == 3 and r[2] and r[2] != "Parameter":
                            analog_rows.append([f"Page {pg}", r[0], r[1], r[2]])
                        elif len(r) == 6:
                            if r[2] and r[2] != "Parameter":
                                analog_rows.append([f"Page {pg}", r[0], r[1], r[2]])
                            if r[5] and r[5] != "Parameter":
                                analog_rows.append([f"Page {pg}", r[3], r[4], r[5]])
                print(f"  Page {pg}: total collected = {len(analog_rows)}")

        # 2. Digital I/O (6 sub-tabs)
        print("\n=== Scanning Digital I/O ===")
        _, dloc = find_clickable(page, "Digital I/O")
        if dloc:
            dloc.click()
            page.wait_for_timeout(2000)
            for st in ("Bottombox", "Topbox (DI)", "Topbox (DO)", "Topbox (SIS)", "Pitch Hub", "WSM"):
                _, sloc = find_clickable(page, st)
                if not sloc:
                    continue
                sloc.click()
                page.wait_for_timeout(1200)
                safe_st = re.sub(r"[^a-zA-Z0-9_]+", "_", st.lower()).strip("_")
                page.screenshot(path=os.path.join(out_dir, f"t2_dio_{safe_st}.png"))
                rows = extract_table_rows_all_frames(page)
                for r in rows:
                    if len(r) >= 3 and r[0] not in ("Term.", "") and len(r[0]) <= 10:
                        digital_rows.append([st, r[0], r[1], r[2]])
                print(f"  {st}: total collected = {len(digital_rows)}")

        # 3. Parameters
        print("\n=== Scanning Parameters ===")
        _, ploc = find_clickable(page, "Parameters")
        if ploc:
            ploc.click()
            page.wait_for_timeout(2000)
            page.screenshot(path=os.path.join(out_dir, "t2_parameters.png"))
            rows = extract_table_rows_all_frames(page)
            for r in rows:
                if any(re.match(r"^P\s*\d+\.\d+", c) for c in r):
                    param_rows.append(r[:4])
            print(f"  Parameters collected: {len(param_rows)}")

        browser.close()

    # Build Excel workbook
    wb = openpyxl.Workbook()
    header_fill = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    def write_sheet(ws, headers, data):
        ws.append(headers)
        for col in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col)
            cell.fill = header_fill
            cell.font = header_font
        for row in data:
            ws.append(row)
        ws.freeze_panes = "A2"

    ws1 = wb.active
    ws1.title = "Analog_IO"
    write_sheet(ws1, ["Sayfa", "Anlık Değer", "30s Ort.", "Parametre Adı"], analog_rows)

    ws2 = wb.create_sheet("Digital_IO")
    write_sheet(ws2, ["Alt Sekme", "Terminal", "Durum", "Sinyal Adı"], digital_rows)

    ws3 = wb.create_sheet("Parameters")
    write_sheet(ws3, ["Kolon 1", "Kolon 2", "Kolon 3", "Kolon 4"], param_rows)

    wb.save(xlsx_path)
    print(f"\nSaved Excel: {xlsx_path}")
    print(f"  Analog_IO rows: {len(analog_rows)}")
    print(f"  Digital_IO rows: {len(digital_rows)}")
    print(f"  Parameters rows: {len(param_rows)}")


if __name__ == "__main__":
    main()
