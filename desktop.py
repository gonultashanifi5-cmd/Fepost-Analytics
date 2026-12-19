"""Native desktop interface for FEPOST Analytics."""
import shutil
import tkinter as tk
from pathlib import Path
from tkinter import filedialog, messagebox, ttk

from analytics import analyze

DEMO = Path(__file__).resolve().parent / "data" / "demo_sales.csv"
BG, GREEN, INK = "#eef1e9", "#143f34", "#192c26"

def fmt(value):
    return f"{value:,.2f}".rstrip("0").rstrip(".").replace(",", "_").replace(".", ",").replace("_", ".")

class Chart(tk.Canvas):
    def __init__(self, parent, title):
        super().__init__(parent, bg="white", height=195, highlightthickness=0)
        self.title, self.rows = title, []
        self.bind("<Configure>", self.draw)

    def set_rows(self, rows):
        self.rows = rows
        self.draw()

    def draw(self, event=None):
        self.delete("all")
        self.create_text(14, 12, anchor="nw", text=self.title, fill=INK, font=("Segoe UI", 12, "bold"))
        if not self.rows or self.winfo_width() < 100:
            return
        left, top, right, bottom = 65, 40, self.winfo_width()-16, self.winfo_height()-32
        maximum = max(1, max(value for _, value in self.rows))
        for fraction in (0, .5, 1):
            y = bottom - (bottom-top)*fraction
            self.create_line(left, y, right, y, fill="#d8e0d2")
            self.create_text(left-6, y, anchor="e", text=fmt(maximum*fraction), fill="#526b5e", font=("Segoe UI", 9))
        slot = (right-left)/len(self.rows)
        step = max(1, (len(self.rows)+6)//7)
        for i, (name, value) in enumerate(self.rows):
            x = left + slot*(i+.5)
            half = min(24, slot*.33)
            self.create_rectangle(x-half, bottom-(bottom-top)*value/maximum, x+half, bottom, fill="#40795d", outline="")
            if i % step == 0 or i == len(self.rows)-1:
                self.create_text(x, bottom+8, anchor="n", text=name, fill="#526b5e", font=("Segoe UI", 9))

class AnalyticsWindow:
    def __init__(self, root):
        self.root = root
        self.text = DEMO.read_text(encoding="utf-8")
        self.source = "Kurgusal örnek veri"
        root.title("FEPOST Analytics | Satış analizi ve talep tahmini")
        root.geometry("1120x780")
        root.minsize(850, 640)
        root.configure(bg=BG)
        style = ttk.Style(root)
        style.theme_use("clam")
        style.configure("TFrame", background=BG)
        style.configure("TLabel", background=BG, foreground=INK, font=("Segoe UI", 10))
        style.configure("TButton", font=("Segoe UI", 10), padding=(12, 6))
        style.configure("TNotebook", background=BG)
        style.configure("TNotebook.Tab", font=("Segoe UI", 10, "bold"), padding=(14, 8))
        style.configure("Treeview", rowheight=27, font=("Segoe UI", 10), background="white", fieldbackground="white")
        style.configure("Treeview.Heading", font=("Segoe UI", 10, "bold"))
        header = tk.Frame(root, bg=GREEN, padx=24, pady=16)
        header.pack(fill="x")
        tk.Label(header, text="FEPOST / ANALYTICS", bg=GREEN, fg="#d5e9b5", font=("Segoe UI", 10, "bold")).pack(anchor="w")
        tk.Label(header, text="Satış analizi ve talep tahmini", bg=GREEN, fg="white", font=("Segoe UI", 23, "bold")).pack(anchor="w")
        toolbar = ttk.Frame(root, padding=(20, 10))
        toolbar.pack(fill="x")
        for title, command in (("CSV yükle", self.open_csv), ("Örnek veri", self.demo), ("Örnek CSV kaydet", self.save_sample)):
            ttk.Button(toolbar, text=title, command=command).pack(side="left", padx=(0, 7))
        self.product = ttk.Combobox(toolbar, state="readonly", width=24)
        self.product.pack(side="right")
        ttk.Label(toolbar, text="Ürün").pack(side="right", padx=8)
        self.product.bind("<<ComboboxSelected>>", self.select_product)
        self.status = ttk.Label(root, padding=(20, 6))
        self.status.pack(side="bottom", fill="x")
        tabs = ttk.Notebook(root)
        tabs.pack(fill="both", expand=True, padx=20, pady=(0, 8))
        sales, future, quality = [ttk.Frame(tabs, padding=12) for _ in range(3)]
        for tab, name in ((sales, "Satış analizi"), (future, "Talep tahmini"), (quality, "Veri kalitesi ve model testi")):
            tabs.add(tab, text=name)
        self.period = ttk.Label(sales)
        self.period.pack(anchor="w", pady=(0, 8))
        cards = ttk.Frame(sales)
        cards.pack(fill="x", pady=(0, 10))
        self.cards = {}
        for key, label in (("revenue", "Toplam ciro"), ("quantity", "Satış adedi"), ("daily_average", "Günlük ortalama"), ("product_count", "Ürün çeşidi")):
            card = tk.Frame(cards, bg="white", padx=14, pady=10)
            card.pack(side="left", fill="both", expand=True, padx=(0, 8))
            tk.Label(card, text=label, bg="white", fg="#526b5e", font=("Segoe UI", 10)).pack(anchor="w")
            self.cards[key] = tk.Label(card, text="—", bg="white", fg=INK, font=("Segoe UI", 20, "bold"))
            self.cards[key].pack(anchor="w")
        self.revenue = Chart(sales, "Son 30 günün cirosu (₺)")
        self.revenue.pack(fill="x", pady=(0, 8))
        bottom = ttk.Frame(sales)
        bottom.pack(fill="both", expand=True)
        self.products = self.table(bottom, ("Ürün", "Adet", "Ciro (₺)"), 6)
        self.products.pack(side="left", fill="both", expand=True, padx=(0, 8))
        self.weekdays = Chart(bottom, "Haftanın günlerine göre ortalama satış")
        self.weekdays.pack(side="left", fill="both", expand=True)
        self.winner = ttk.Label(future, font=("Segoe UI", 12, "bold"))
        self.winner.pack(anchor="w", pady=(0, 8))
        self.future_chart = Chart(future, "Gelecek 7 günün önerilen ürün adedi")
        self.future_chart.pack(fill="x", pady=(0, 8))
        self.future = self.table(future, ("Tarih", "Random Forest", "Geçen hafta", "Önerilen adet"), 7)
        self.future.pack(fill="both", expand=True)
        self.quality = ttk.Label(quality, font=("Segoe UI", 12))
        self.quality.pack(anchor="w", pady=(0, 10))
        self.scores = ttk.Label(quality, font=("Segoe UI", 11))
        self.scores.pack(anchor="w", pady=(0, 10))
        self.holdout = self.table(quality, ("Tarih", "Gerçek satış", "Random Forest", "Geçen hafta"), 14)
        self.holdout.pack(fill="both", expand=True)
        root.after(50, self.refresh)

    @staticmethod
    def table(parent, columns, height):
        table = ttk.Treeview(parent, columns=columns, show="headings", height=height)
        for column in columns:
            table.heading(column, text=column)
            table.column(column, width=108, minwidth=65, anchor="center")
        return table

    @staticmethod
    def fill(table, rows):
        table.delete(*table.get_children())
        for row in rows:
            table.insert("", "end", values=row)

    def refresh(self, product=None, result=None):
        self.status.config(text="Model hesaplanıyor…")
        self.root.update_idletasks()
        if result is None:
            result = analyze(self.text, product)
        m, q, f = result["metrics"], result["quality"], result["forecast"]
        self.names = [r["name"] for r in result["products"]]
        self.product.configure(values=["Tüm ürünler", *self.names])
        self.product.current(0 if product is None else self.names.index(product)+1)
        self.period.config(text=f"{self.source}  •  {m['start']} – {m['end']}  •  {m['days']} gün")
        for key, widget in self.cards.items():
            widget.config(text=("₺ " if key == "revenue" else "") + fmt(m[key]))
        self.revenue.set_rows([(r["date"][5:], r["revenue"]) for r in result["daily"][-30:]])
        self.fill(self.products, [(r["name"], fmt(r["quantity"]), fmt(r["revenue"])) for r in result["products"][:10]])
        self.weekdays.set_rows([(r["name"][:3], r["quantity"]) for r in result["weekdays"]])
        self.quality.config(text=f"Ham kayıt {q['raw']}  •  Geçerli {q['valid']}  •  Geçersiz {q['invalid']}  •  Tekrar {q['duplicates']}  •  Çakışma {q['conflicts']}\nEksik gün: {m['missing_days']} (sıfır satış kabul edilir)")
        if f["available"]:
            winner = "Random Forest" if f["winner"] == "random_forest" else "Geçen hafta yöntemi"
            self.winner.config(text=f"{product or 'Tüm ürünler'}  •  Önerilen model: {winner}  •  Toplam {sum(r['amount'] for r in f['future'])} adet")
            self.future_chart.set_rows([(r["date"][5:], r["amount"]) for r in f["future"]])
            self.fill(self.future, [(r["date"], fmt(r["model"]), fmt(r["baseline"]), r["amount"]) for r in f["future"]])
            self.scores.config(text=f"Random Forest MAE {fmt(f['model']['mae'])} / RMSE {fmt(f['model']['rmse'])}\nGeçen hafta MAE {fmt(f['baseline']['mae'])} / RMSE {fmt(f['baseline']['rmse'])}  •  Test: {f['test_days']} gün")
            self.fill(self.holdout, [(r["date"], fmt(r["actual"]), fmt(r["model"]), fmt(r["baseline"])) for r in f["holdout"]])
        else:
            self.winner.config(text=f["message"])
            self.scores.config(text=f["message"])
            self.future_chart.set_rows([])
            self.fill(self.future, [])
            self.fill(self.holdout, [])
        self.status.config(text="Analiz tamamlandı.  •  Veriler yalnızca bu oturumda işlenir.")

    def select_product(self, _event):
        index = self.product.current()
        self.refresh(None if index <= 0 else self.names[index-1])

    def demo(self):
        self.text, self.source = DEMO.read_text(encoding="utf-8"), "Kurgusal örnek veri"
        self.refresh()

    def open_csv(self):
        path = filedialog.askopenfilename(title="Satış dosyası seç", filetypes=[("CSV dosyası", "*.csv")])
        if not path:
            return
        try:
            file = Path(path)
            if file.stat().st_size > 8_000_000:
                raise ValueError("CSV dosyası en fazla 8 MB olabilir.")
            text = file.read_text(encoding="utf-8-sig")
            result = analyze(text)
        except (OSError, UnicodeError, ValueError) as error:
            messagebox.showerror("Dosya hatası", str(error), parent=self.root)
            return
        self.text, self.source = text, file.name
        self.refresh(result=result)

    def save_sample(self):
        path = filedialog.asksaveasfilename(title="Örnek CSV kaydet", initialfile="fepost-demo-satis.csv", defaultextension=".csv", filetypes=[("CSV dosyası", "*.csv")])
        if path:
            try:
                shutil.copyfile(DEMO, path)
            except OSError as error:
                messagebox.showerror("Dosya hatası", str(error), parent=self.root)

def main():
    root = tk.Tk()
    AnalyticsWindow(root)
    root.mainloop()
