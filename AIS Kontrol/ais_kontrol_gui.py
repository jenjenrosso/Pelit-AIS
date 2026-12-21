import csv
import datetime
import os
import threading
import tkinter as tk
from tkinter import messagebox, scrolledtext, ttk
from playwright.sync_api import sync_playwright

TURBINES = [
    ("WTG01", "94976", "01/94976 N163d"),
    ("WTG02", "94977", "02/94977 N163d"),
    ("WTG03", "94978", "03/94978 N163d"),
    ("WTG04", "94979", "04/94979 N163d"),
    ("WTG05", "94980", "05/94980 N163d"),
    ("WTG06", "94981", "06/94981 N163d"),
    ("WTG07", "94982", "07/94982 N163d"),
    ("WTG08", "94983", "08/94983 N163d"),
    ("WTG09", "94984", "09/94984 N163d"),
    ("WTG10", "94985", "10/94985 N163d"),
    ("WTG11", "94986", "11/94986 N163d"),
    ("WTG12", "94987", "12/94987 N163d"),
    ("WTG13", "94988", "13/94988 N163d"),
    ("WTG14", "94989", "14/94989 N163d"),
]

AIS_SIGNALS = [
    ("UZT10CT001", "MET Air Temp Outside Ch1 (°C)"),
    ("MDL10FS001", "MET Wind Speed (m/s)"),
    ("BHA10FE012", "GRD ActivePower (kW)"),
    ("ANA285", "MET Nacelle Ice Sensor Ice Level (%)"),
    ("ANA477", "AIS Heater Current Blade 1 (A)"),
    ("ANA478", "AIS Heater Current Blade 2 (A)"),
    ("ANA479", "AIS Heater Current Blade 3 (A)"),
    ("ANA486", "AIS Heating Power (kW)"),
    ("ANA457", "AIS SIS Operation Mode (0:Auto 1:Off 2:On)"),
    ("ANA581", "AIS System State (3:Operable 4:Error)"),
    ("ANA582", "AIS Operating State"),
    ("ANA490", "AIS WTG Operating Mode"),
    ("ANA523", "AIS Ice Detection Nacelle Timer (s)"),
    ("ANA524", "AIS Ice Detection WTG Timer (s)"),
]


def load_env(env_path):
    env = {}
    with open(env_path, "r", encoding="utf-8") as f:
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


def chunk_list(lst, n=8):
    return [lst[i : i + n] for i in range(0, len(lst), n)]


def month_chunks(start_dt, end_dt):
    chunks = []
    cur = start_dt
    while cur <= end_dt:
        if cur.month == 12:
            nxt_month = datetime.date(cur.year + 1, 1, 1)
        else:
            nxt_month = datetime.date(cur.year, cur.month + 1, 1)
        last_day = min(nxt_month - datetime.timedelta(days=1), end_dt)
        chunks.append((cur, last_day))
        cur = last_day + datetime.timedelta(days=1)
    return chunks


class AISKontrolApp:
    def __init__(self, root):
        self.root = root
        self.root.title("Pelit RES — AIS Kontrol & Salt-Okunur SCADA Veri Çekim Paneli")
        self.root.geometry("980x720")
        self.stop_flag = False
        self.running = False

        # Base paths
        self.app_dir = os.path.dirname(os.path.abspath(__file__))
        self.parent_dir = os.path.dirname(self.app_dir)
        self.env_path = os.path.join(self.parent_dir, ".env")
        if not os.path.exists(self.env_path):
            self.env_path = os.path.join(self.app_dir, ".env")

        self._build_ui()

    def _build_ui(self):
        top = ttk.Frame(self.root, padding=10)
        top.pack(fill="x")

        ttk.Label(
            top,
            text="Pelit RES — Nordex Control 23.9.20 Salt Okunur Veri Çekim Aracı (Read-Only)",
            font=("Segoe UI", 12, "bold"),
        ).pack(anchor="w")

        # Row 1: Category + Date Range
        row1 = ttk.LabelFrame(self.root, text="1. Kategori ve Tarih Aralığı", padding=8)
        row1.pack(fill="x", padx=10, pady=4)

        ttk.Label(row1, text="Kategori:").grid(row=0, column=0, sticky="w", padx=4)
        self.cat_var = tk.StringVar(value="AIS")
        cat_cb = ttk.Combobox(row1, textvariable=self.cat_var, values=["AIS", "Özel Seçim"], state="readonly", width=15)
        cat_cb.grid(row=0, column=1, padx=4)
        cat_cb.bind("<<ComboboxSelected>>", self._on_category_change)

        ttk.Label(row1, text="Başlangıç (GG.AA.YYYY):").grid(row=0, column=2, sticky="w", padx=(16, 4))
        self.from_var = tk.StringVar(value="01.01.2026")
        ttk.Entry(row1, textvariable=self.from_var, width=14).grid(row=0, column=3, padx=4)

        ttk.Label(row1, text="Bitiş (GG.AA.YYYY):").grid(row=0, column=4, sticky="w", padx=(16, 4))
        self.to_var = tk.StringVar(value="21.12.2026")
        ttk.Entry(row1, textvariable=self.to_var, width=14).grid(row=0, column=5, padx=4)

        # Row 2: Two columns — Turbines (left) & Signals (right)
        mid = ttk.Frame(self.root, padding=(10, 4))
        mid.pack(fill="both", expand=True)

        # Turbines
        tf = ttk.LabelFrame(mid, text="2. Türbin Seçimi (WEA)", padding=8)
        tf.pack(side="left", fill="both", expand=True, padx=(0, 6))

        tbtns = ttk.Frame(tf)
        tbtns.pack(fill="x", pady=(0, 4))
        ttk.Button(tbtns, text="Tümünü Seç", command=lambda: self._set_all(self.turb_vars, True)).pack(side="left", padx=2)
        ttk.Button(tbtns, text="Temizle", command=lambda: self._set_all(self.turb_vars, False)).pack(side="left", padx=2)

        tgrid = ttk.Frame(tf)
        tgrid.pack(fill="both", expand=True)
        self.turb_vars = {}
        for i, (code, serial, label) in enumerate(TURBINES):
            v = tk.BooleanVar(value=True)
            self.turb_vars[code] = (v, serial, label)
            ttk.Checkbutton(tgrid, text=f"{code} ({serial})", variable=v).grid(
                row=i % 7, column=i // 7, sticky="w", padx=6, pady=2
            )

        # Signals
        sf = ttk.LabelFrame(mid, text="3. AIS Sinyalleri (Otomatik 8'li Paketlere Bölünür)", padding=8)
        sf.pack(side="left", fill="both", expand=True, padx=(6, 0))

        sbtns = ttk.Frame(sf)
        sbtns.pack(fill="x", pady=(0, 4))
        ttk.Button(sbtns, text="Tüm AIS Seç", command=lambda: self._set_all(self.sig_vars, True)).pack(side="left", padx=2)
        ttk.Button(sbtns, text="Temizle", command=lambda: self._set_all(self.sig_vars, False)).pack(side="left", padx=2)

        sgrid = ttk.Frame(sf)
        sgrid.pack(fill="both", expand=True)
        self.sig_vars = {}
        for i, (sid, desc) in enumerate(AIS_SIGNALS):
            v = tk.BooleanVar(value=True)
            self.sig_vars[sid] = v
            ttk.Checkbutton(sgrid, text=f"{sid} — {desc}", variable=v).grid(
                row=i, column=0, sticky="w", padx=4, pady=1
            )

        # Row 3: Data types & Action buttons
        row3 = ttk.LabelFrame(self.root, text="4. Çekilecek Veri Türleri ve İşlem", padding=8)
        row3.pack(fill="x", padx=10, pady=4)

        self.opt_10min = tk.BooleanVar(value=True)
        self.opt_event = tk.BooleanVar(value=True)
        self.opt_st = tk.BooleanVar(value=True)

        ttk.Checkbutton(row3, text="10 dk AIS Serileri (10 min. Series)", variable=self.opt_10min).pack(side="left", padx=8)
        ttk.Checkbutton(row3, text="Event / Alarm Log (FM + FM0 + FE)", variable=self.opt_event).pack(side="left", padx=8)
        ttk.Checkbutton(row3, text="ST Logları (Active Alarms / Event History)", variable=self.opt_st).pack(side="left", padx=8)

        self.btn_start = ttk.Button(row3, text="VERİ ÇEK (Salt Okunur)", command=self.start_pull)
        self.btn_start.pack(side="right", padx=4)
        self.btn_stop = ttk.Button(row3, text="Durdur", command=self.request_stop, state="disabled")
        self.btn_stop.pack(side="right", padx=4)

        # Log panel
        lf = ttk.LabelFrame(self.root, text="Canlı İşlem Günlüğü", padding=6)
        lf.pack(fill="both", expand=True, padx=10, pady=(4, 10))
        self.log_box = scrolledtext.ScrolledText(lf, height=11, font=("Consolas", 9))
        self.log_box.pack(fill="both", expand=True)

    def _on_category_change(self, _evt=None):
        if self.cat_var.get() == "AIS":
            self._set_all(self.sig_vars, True)

    def _set_all(self, mapping, val):
        for v in mapping.values():
            if isinstance(v, tuple):
                v[0].set(val)
            else:
                v.set(val)

    def log(self, msg):
        ts = datetime.datetime.now().strftime("%H:%M:%S")
        self.root.after(0, lambda: (self.log_box.insert("end", f"[{ts}] {msg}\n"), self.log_box.see("end")))

    def request_stop(self):
        self.stop_flag = True
        self.log("Durdurma isteği alındı; mevcut işlem tamamlanınca duracak...")

    def start_pull(self):
        if self.running:
            return
        if not os.path.exists(self.env_path):
            messagebox.showerror("Hata", f".env dosyası bulunamadı:\n{self.env_path}")
            return

        try:
            d1 = datetime.datetime.strptime(self.from_var.get().strip(), "%d.%m.%Y").date()
            d2 = datetime.datetime.strptime(self.to_var.get().strip(), "%d.%m.%Y").date()
            if d1 > d2:
                raise ValueError("Başlangıç tarihi bitişten büyük olamaz.")
        except Exception as e:
            messagebox.showerror("Tarih Hatası", f"Tarih formatı GG.AA.YYYY olmalıdır.\n{e}")
            return

        sel_turbs = [(c, s, l) for c, (v, s, l) in self.turb_vars.items() if v.get()]
        sel_sigs = [sid for sid, v in self.sig_vars.items() if v.get()]
        if not sel_turbs:
            messagebox.showwarning("Uyarı", "En az bir türbin seçiniz.")
            return
        if self.opt_10min.get() and not sel_sigs:
            messagebox.showwarning("Uyarı", "10 dk seriler için en az bir AIS sinyali seçiniz.")
            return

        self.stop_flag = False
        self.running = True
        self.btn_start.config(state="disabled")
        self.btn_stop.config(state="normal")

        threading.Thread(
            target=self._worker,
            args=(d1, d2, sel_turbs, sel_sigs, self.opt_10min.get(), self.opt_event.get(), self.opt_st.get()),
            daemon=True,
        ).start()

    def _worker(self, d1, d2, sel_turbs, sel_sigs, do_10min, do_event, do_st):
        run_ts = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        out_dir = os.path.join(self.app_dir, "ciktilar", f"cek_{run_ts}")
        os.makedirs(out_dir, exist_ok=True)
        self.log(f"Çıktı klasörü: {out_dir}")
        self.log(f"Tarih aralığı: {d1.strftime('%d.%m.%Y')} -> {d2.strftime('%d.%m.%Y')}")
        self.log(f"Seçili türbin: {len(sel_turbs)} | Sinyal: {len(sel_sigs)}")

        env = load_env(self.env_path)
        url = env["SCADA_URL"]

        try:
            with sync_playwright() as p:
                browser = p.chromium.launch(headless=True)
                context = browser.new_context(ignore_https_errors=True, viewport={"width": 1440, "height": 900})
                page = context.new_page()

                self.log("SCADA'ya salt okunur giriş yapılıyor...")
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
                page.wait_for_timeout(3500)

                if not nav or not header:
                    self.log("HATA: SCADA arayüzü yüklenemedi.")
                    browser.close()
                    return

                # Switch dropdown 0 to WEA
                hs = header.locator("select").all()
                for idx, text in enumerate(hs[0].locator("option").all_text_contents()):
                    if text.strip().upper() == "WEA":
                        hs[0].select_option(index=idx)
                        page.wait_for_timeout(1500)
                        break

                sig_batches = chunk_list(sel_sigs, 8)
                m_chunks = month_chunks(d1, d2)

                for code, serial, label in sel_turbs:
                    if self.stop_flag:
                        break
                    self.log(f"--- {code} ({label}) seçiliyor ---")
                    for sel in header.locator("select").all():
                        for idx, text in enumerate(sel.locator("option").all_text_contents()):
                            if serial in text:
                                sel.select_option(index=idx)
                                break
                    page.wait_for_timeout(3000)

                    nav.get_by_text("Logs", exact=True).first.click()
                    page.wait_for_timeout(2000)

                    # 1) 10 min. Series (8-signal batches x monthly chunks)
                    if do_10min and not self.stop_flag:
                        _, loc = find_clickable(page, "10 min. Series")
                        if loc:
                            loc.click()
                            page.wait_for_timeout(2000)
                            tfr = next((f for f in page.frames if "tenMinTimeSeriesFrame" in f.name), None)
                            if tfr:
                                for bi, batch in enumerate(sig_batches, 1):
                                    if self.stop_flag:
                                        break
                                    self._select_signals(page, tfr, batch)
                                    all_rows = []
                                    hdr = []
                                    for c1, c2 in m_chunks:
                                        if self.stop_flag:
                                            break
                                        rows, h = self._pull_range(page, tfr, c1, c2)
                                        if h and not hdr:
                                            hdr = h
                                        all_rows.extend(rows)
                                        self.log(f"  {code} Paket-{bi} ({c1.strftime('%d.%m')}->{c2.strftime('%d.%m')}): {len(rows)} satır")
                                    out_csv = os.path.join(out_dir, f"{code}_10min_paket{bi}.csv")
                                    with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
                                        w = csv.writer(f)
                                        if hdr:
                                            w.writerow(hdr)
                                        w.writerows(all_rows)
                                    self.log(f"  Kaydedildi: {os.path.basename(out_csv)} ({len(all_rows)} satır)")

                    # 2) Event / Alarm Log
                    if do_event and not self.stop_flag:
                        for tab_name, suffix in [("Alarm Log", "alarm_log"), ("Event History", "event_history")]:
                            _, eloc = find_clickable(page, tab_name)
                            if eloc:
                                eloc.click()
                                page.wait_for_timeout(2200)
                                rows = self._scrape_largest_table(page)
                                out_csv = os.path.join(out_dir, f"{code}_{suffix}.csv")
                                with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
                                    csv.writer(f).writerows(rows)
                                self.log(f"  Kaydedildi: {os.path.basename(out_csv)} ({len(rows)} satır)")

                    # 3) ST Logları (Active Alarms — ST & FM)
                    if do_st and not self.stop_flag:
                        _, sloc = find_clickable(page, "Active Alarms")
                        if sloc:
                            sloc.click()
                            page.wait_for_timeout(2200)
                            rows = self._scrape_largest_table(page)
                            st_rows = [r for r in rows if any(c.startswith("ST") for c in r)]
                            out_csv = os.path.join(out_dir, f"{code}_st_log.csv")
                            with open(out_csv, "w", newline="", encoding="utf-8-sig") as f:
                                csv.writer(f).writerows(st_rows if st_rows else rows)
                            self.log(f"  Kaydedildi: {os.path.basename(out_csv)} ({len(st_rows)} ST satırı)")

                browser.close()
                self.log("TÜM İŞLEMLER TAMAMLANDI!")
        except Exception as e:
            self.log(f"HATA: {type(e).__name__}: {e}")
        finally:
            self.running = False
            self.root.after(0, lambda: (self.btn_start.config(state="normal"), self.btn_stop.config(state="disabled")))

    def _select_signals(self, page, tfr, batch):
        sel_btn = tfr.locator("button:has-text('Selection'):visible")
        if sel_btn.count() > 0:
            sel_btn.first.click()
            page.wait_for_timeout(300)
        clr = tfr.locator("button:has-text('Clear List'):visible")
        if clr.count() > 0:
            clr.first.click()
            page.wait_for_timeout(300)
        page_sel = tfr.locator("#pageSelect")
        remaining = set(batch)
        for pi in range(page_sel.locator("option").count()):
            if not remaining:
                break
            page_sel.select_option(index=pi)
            page.wait_for_timeout(500)
            for sid in list(remaining):
                found = tfr.evaluate(
                    """(sid) => {
                        for (const tr of document.querySelectorAll('tr')) {
                            const tds = tr.querySelectorAll('td');
                            if (tds.length >= 2 && (tds[1].innerText || '').trim() === sid) {
                                tds[0].click();
                                return true;
                            }
                        }
                        return false;
                    }""",
                    sid,
                )
                if found:
                    remaining.remove(sid)

    def _pull_range(self, page, tfr, d1, d2):
        sel_btn = tfr.locator("button:has-text('Selection'):visible")
        if sel_btn.count() > 0:
            sel_btn.first.click()
            page.wait_for_timeout(300)
        tfr.locator("#fromYear").select_option(value=str(d1.year))
        tfr.locator("#fromMonth").select_option(value=str(d1.month))
        page.wait_for_timeout(120)
        tfr.locator("#fromDay").select_option(value=str(d1.day))
        tfr.locator("#toYear").select_option(value=str(d2.year))
        tfr.locator("#toMonth").select_option(value=str(d2.month))
        page.wait_for_timeout(120)
        tfr.locator("#toDay").select_option(value=str(d2.day))
        page.wait_for_timeout(250)

        tfr.locator("button:has-text('Visualisation'):visible").first.click()
        for _ in range(20):
            page.wait_for_timeout(1500)
            res = tfr.evaluate(
                """() => {
                    const out = [];
                    let hdr = [];
                    for (const t of document.querySelectorAll('table')) {
                        const ths = Array.from(t.querySelectorAll('thead th, th')).map(c => (c.innerText || '').trim().replace(/\\s+/g, ' '));
                        if (ths.length >= 4 && ths[0].toLowerCase().includes('date')) hdr = ths;
                    }
                    for (const tr of document.querySelectorAll('tr')) {
                        const tds = Array.from(tr.querySelectorAll('td')).map(c => (c.innerText || '').trim());
                        if (tds.length >= 4 && /^\\d{2}\\.\\d{2}\\.\\d{4}\\s+\\d{2}:\\d{2}:\\d{2}$/.test(tds[0])) {
                            out.push(tds);
                        }
                    }
                    return {hdr, out};
                }"""
            )
            if res["out"]:
                return res["out"], res["hdr"]
        return [], []

    def _scrape_largest_table(self, page):
        best = []
        for fr in page.frames:
            if fr.name in ("nav", "header", "footer", "debug", "activity", "receiving"):
                continue
            try:
                rows = fr.evaluate(
                    """() => {
                        let b = [];
                        for (const tbl of document.querySelectorAll('table')) {
                            const trs = Array.from(tbl.querySelectorAll('tr'));
                            if (trs.length > b.length) {
                                b = trs.map(tr => Array.from(tr.querySelectorAll('th, td')).map(c => (c.innerText || '').trim().replace(/\\s+/g, ' ')));
                            }
                        }
                        return b.filter(r => r.some(c => c.length > 0));
                    }"""
                )
                if len(rows) > len(best):
                    best = rows
            except Exception:
                pass
        return best


if __name__ == "__main__":
    root = tk.Tk()
    AISKontrolApp(root)
    root.mainloop()
