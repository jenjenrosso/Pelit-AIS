import os
import re
import ssl
import urllib.parse
import urllib.request
import http.cookiejar
import xml.etree.ElementTree as ET
import openpyxl
from openpyxl.styles import Font, PatternFill
from openpyxl.utils import get_column_letter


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
    xml_dir = os.path.join(base_dir, "scada_tam_analiz", "resmi_xml")
    os.makedirs(xml_dir, exist_ok=True)
    xlsx_path = os.path.join(base_dir, "scada_tam_analiz", "T2_RESMI_KKS_KATALOGU.xlsx")

    env = load_env(os.path.join(base_dir, ".env"))
    ctx = ssl._create_unverified_context()
    cj = http.cookiejar.CookieJar()
    op = urllib.request.build_opener(
        urllib.request.HTTPSHandler(context=ctx),
        urllib.request.HTTPCookieProcessor(cj),
    )

    login_data = urllib.parse.urlencode(
        {
            "connection": "basic",
            "client": "nc2",
            "userName": env["SCADA_USERNAME"],
            "pw": env["SCADA_PASSWORD"],
            "language": "en",
        }
    ).encode("utf-8")
    op.open(
        urllib.request.Request(
            "https://10.231.77.228/23.9.20.83ddf14/nc2/services/login",
            data=login_data,
            method="POST",
        ),
        timeout=15,
    )

    unit_base = "https://10.231.77.228/23.9.20.83ddf14/nc2/conf/en/unit/1eafa03711ecac77115570c22cdeb611149d44/"
    files = ["description.xml", "visuals.xml", "reports.xml", "navigation.xml", "setpoints.xml"]

    for fn in files:
        out_p = os.path.join(xml_dir, fn)
        data = op.open(unit_base + fn, timeout=30).read()
        with open(out_p, "wb") as f:
            f.write(data)
        print(f"Downloaded {fn}: {len(data):,} bytes")

    # Parse description.xml
    desc_path = os.path.join(xml_dir, "description.xml")
    tree = ET.parse(desc_path)
    root = tree.getroot()

    all_params = []
    ais_rows = []
    st_rows = []
    fm_fe_rows = []
    p_rows = []

    ice_kws = ("ais", "ice", "icing", "defrost", "melt", "frost", "heater", "heating", "ambient", "humid", "dew", "labkotec", "wind speed")

    for group in root.findall(".//group"):
        gname = group.attrib.get("name", "")
        for p in group.findall("param"):
            name = p.attrib.get("name", "")
            disp = p.attrib.get("display", "")
            ptype = p.attrib.get("type", "")
            disabled = p.attrib.get("disabled", "false")
            row = [gname, name, disp, ptype, disabled]
            all_params.append(row)

            low = (name + " " + disp).lower()
            if any(k in low for k in ice_kws):
                ais_rows.append(row)
            if name.startswith("ST"):
                st_rows.append(row)
            elif name.startswith(("FM", "FE")):
                fm_fe_rows.append(row)
            elif re.match(r"^P\d+\.\d+", name):
                p_rows.append(row)

    # Build formatted Excel
    wb = openpyxl.Workbook()
    header_fill = PatternFill(start_color="1F3864", end_color="1F3864", fill_type="solid")
    header_font = Font(color="FFFFFF", bold=True)
    headers = ["Grup", "KKS / Kod", "Tam Ad (Kesintisiz)", "Tip / Birim", "Disabled"]

    def add_sheet(ws, title, data):
        ws.title = title
        ws.append(headers)
        for ci in range(1, len(headers) + 1):
            c = ws.cell(row=1, column=ci)
            c.fill = header_fill
            c.font = header_font
        for r in data:
            ws.append(r)
        ws.freeze_panes = "A2"
        ws.auto_filter.ref = f"A1:{get_column_letter(len(headers))}{max(1, len(data)+1)}"
        for ci, h in enumerate(headers, 1):
            ml = len(h)
            for r in data[:300]:
                ml = max(ml, len(str(r[ci - 1] or "")))
            ws.column_dimensions[get_column_letter(ci)].width = min(ml + 4, 65)

    add_sheet(wb.active, "KKS_Tumu", all_params)
    add_sheet(wb.create_sheet(), "AIS_Buzlanma", ais_rows)
    add_sheet(wb.create_sheet(), "ST_Kodlari", st_rows)
    add_sheet(wb.create_sheet(), "FM_FE_Kodlari", fm_fe_rows)
    add_sheet(wb.create_sheet(), "Parametre_Tanimlari", p_rows)

    wb.save(xlsx_path)
    print(f"\nSaved Master Excel: {xlsx_path}")
    print(f"  KKS_Tumu:            {len(all_params)}")
    print(f"  AIS_Buzlanma:        {len(ais_rows)}")
    print(f"  ST_Kodlari:          {len(st_rows)}")
    print(f"  FM_FE_Kodlari:       {len(fm_fe_rows)}")
    print(f"  Parametre_Tanimlari: {len(p_rows)}")


if __name__ == "__main__":
    main()
