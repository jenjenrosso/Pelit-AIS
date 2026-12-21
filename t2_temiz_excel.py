import os
import re
import openpyxl
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter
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


def get_largest_table_rows(page, min_cols=3):
    """Return rows from the single largest visible table across content/tech frames."""
    best = []
    for fr in page.frames:
        if fr.name in ("nav", "header", "footer", "debug", "activity", "receiving"):
            continue
        try:
            data = fr.evaluate(
                """(minCols) => {
                    let best = [];
                    for (const tbl of document.querySelectorAll('table')) {
                        const rect = tbl.getBoundingClientRect();
                        if (rect.width === 0 || rect.height === 0) continue;
                        const trs = Array.from(tbl.querySelectorAll('tr'));
                        const rows = [];
                        for (const tr of trs) {
                            const cells = Array.from(tr.querySelectorAll('th, td')).map(c => (c.innerText || '').trim().replace(/\\s+/g, ' '));
                            if (cells.length >= minCols && cells.some(c => c.length > 0)) {
                                rows.push(cells);
                            }
                        }
                        if (rows.length > best.length) best = rows;
                    }
                    return best;
                }""",
                min_cols,
            )
            if len(data) > len(best):
                best = data
        except Exception:
            pass
    return best


def get_param_page_select(page):
    """Find the Page dropdown inside Tech. -> Parameters."""
    for fr in page.frames:
        if fr.name in ("nav", "header", "footer", "debug", "activity", "receiving"):
            continue
        try:
            sels = fr.locator("select:visible").all()
            for sel in sels:
                opts = sel.locator("option").all_text_contents()
                if any("P01" in o or "(P" in o for o in opts):
                    return sel, opts
        except Exception:
            pass
    return None, []


def main():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    out_dir = os.path.join(base_dir, "scada_tam_analiz")
    os.makedirs(out_dir, exist_ok=True)
    xlsx_path = os.path.join(out_dir, "T2_SCADA_TECH_ENVANTER_TEMIZ.xlsx")

    env = load_env(os.path.join(base_dir, ".env"))
    url = env["SCADA_URL"]

    analog_seen = set()
    analog_rows = []
    digital_seen = set()
    digital_rows = []
    param_seen = set()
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

        # Strictly WEA -> T2 (02/94977 N163d)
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

        # --- 1. PARAMETERS (ALL PAGES, EXACT 7 COLUMNS) ---
        print("\n=== Scanning Tech. -> Parameters (ALL pages) ===")
        _, ploc = find_clickable(page, "Parameters")
        if ploc:
            ploc.click()
            page.wait_for_timeout(2500)

            sel, opts = get_param_page_select(page)
            print(f"Found {len(opts)} parameter pages:", opts[:5], "..." if len(opts) > 5 else "")
            if sel and opts:
                for pi in range(len(opts)):
                    try:
                        sel.select_option(index=pi)
                        page.wait_for_timeout(800)
                    except Exception:
                        pass
                    rows = get_largest_table_rows(page, min_cols=7)
                    for r in rows:
                        pid = r[0].strip()
                        if re.match(r"^P\d+\.\d+$", pid) and pid not in param_seen:
                            param_seen.add(pid)
                            param_rows.append(r[:7])
                    if (pi + 1) % 10 == 0 or pi == len(opts) - 1:
                        print(f"  Page {pi+1}/{len(opts)} -> unique params: {len(param_rows)}")
            else:
                rows = get_largest_table_rows(page, min_cols=7)
                for r in rows:
                    pid = r[0].strip()
                    if re.match(r"^P\d+\.\d+$", pid) and pid not in param_seen:
                        param_seen.add(pid)
                        param_rows.append(r[:7])
                print(f"  Single page unique params: {len(param_rows)}")

        # --- 2. ANALOG I/O (DEDUPLICATED) ---
        print("\n=== Scanning Tech. -> Analog I/O ===")
        _, aloc = find_clickable(page, "Analog I/O")
        if aloc:
            aloc.click()
            page.wait_for_timeout(2000)
            for pg in range(1, 17):
                _, pgloc = find_clickable(page, f"Page {pg}")
                if not pgloc:
                    continue
                pgloc.click()
                page.wait_for_timeout(900)
                rows = get_largest_table_rows(page, min_cols=3)
                for r in rows:
                    if len(r) == 3 and r[2] and r[2] != "Parameter":
                        key = (pg, r[2])
                        if key not in analog_seen:
                            analog_seen.add(key)
                            analog_rows.append([f"Page {pg}", r[0], r[1], r[2]])
                    elif len(r) >= 6:
                        if r[2] and r[2] != "Parameter":
                            key = (pg, r[2])
                            if key not in analog_seen:
                                analog_seen.add(key)
                                analog_rows.append([f"Page {pg}", r[0], r[1], r[2]])
                        if r[5] and r[5] != "Parameter":
                            key = (pg, r[5])
                            if key not in analog_seen:
                                analog_seen.add(key)
                                analog_rows.append([f"Page {pg}", r[3], r[4], r[5]])
            print(f"  Unique Analog_IO rows: {len(analog_rows)}")

        # --- 3. DIGITAL I/O (6 SUB-TABS, DEDUPLICATED) ---
        print("\n=== Scanning Tech. -> Digital I/O ===")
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
                rows = get_largest_table_rows(page, min_cols=3)
                for r in rows:
                    if r[0] not in ("Term.", "") and len(r[0]) <= 12 and r[2] and r[2] != "Name":
                        key = (st, r[0], r[2])
                        if key not in digital_seen:
                            digital_seen.add(key)
                            digital_rows.append([st, r[0], r[1], r[2]])
            print(f"  Unique Digital_IO rows: {len(digital_rows)}")

        browser.close()

    # Build clean, formatted Excel workbook
    wb = openpyxl.Workbook()
    header_fill = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)

    def write_sheet(ws, headers, data):
        ws.append(headers)
        for col_idx in range(1, len(headers) + 1):
            cell = ws.cell(row=1, column=col_idx)
            cell.fill = header_fill
            cell.font = header_font
        for row in data:
            ws.append(row)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(1, len(data)+1)}"
        for col_idx, h in enumerate(headers, 1):
            max_len = len(h)
            for row in data[:200]:
                if col_idx - 1 < len(row):
                    max_len = max(max_len, len(str(row[col_idx - 1])))
            ws.column_dimensions[get_column_letter(col_idx)].width = min(max_len + 4, 60)

    ws1 = wb.active
    ws1.title = "Parameters"
    write_sheet(
        ws1,
        ["Id", "Current value", "Default", "Minimum", "Maximum", "Access level", "Parameter name"],
        param_rows,
    )

    ws2 = wb.create_sheet("Analog_IO")
    write_sheet(ws2, ["Sayfa", "Anlık Değer", "30s Ort.", "Parametre Adı"], analog_rows)

    ws3 = wb.create_sheet("Digital_IO")
    write_sheet(ws3, ["Alt Sekme", "Terminal", "Durum", "Sinyal Adı"], digital_rows)

    wb.save(xlsx_path)
    print(f"\nSaved CLEAN Excel: {xlsx_path}")
    print(f"  Parameters (unique, 7 cols): {len(param_rows)}")
    print(f"  Analog_IO (unique):          {len(analog_rows)}")
    print(f"  Digital_IO (unique):         {len(digital_rows)}")


if __name__ == "__main__":
    main()
