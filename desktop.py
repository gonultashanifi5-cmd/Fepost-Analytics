"""Native Qt desktop dashboard for restaurant sales and demand forecasts."""
import os
import shutil
import sys
from pathlib import Path
from PySide6.QtCore import Qt, QRectF, QPointF
from PySide6.QtGui import QColor, QFont, QFontDatabase, QPainter, QPainterPath, QPen
from PySide6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QFrame, QLabel, QPushButton,
    QComboBox, QHBoxLayout, QVBoxLayout, QGridLayout, QStackedWidget,
    QTableWidget, QTableWidgetItem, QHeaderView, QFileDialog, QMessageBox,
    QSizePolicy, QScrollArea,
)
from analytics import analyze

DEMO = Path(__file__).resolve().parent / "data" / "demo_sales.csv"
BLUE, INK, MUTED, GRID = "#3867e8", "#172236", "#65758b", "#e9edf4"
STYLE = """
QWidget { font-family: 'Segoe UI'; font-size: 13px; color: #172236; }
QMainWindow, QWidget#workspace, QWidget#page { background: #f5f7fb; }
QFrame#sidebar { background: #111b30; }
QLabel#brand { color: white; font-size: 24px; font-weight: 750; }
QLabel#sideCaption { color: #8190ab; font-size: 11px; font-weight: 600; }
QLabel#sideFooter { color: #a5b2c8; }
QPushButton#nav { color: #aab7cd; background: transparent; border: none; border-radius: 9px; text-align: left; padding: 13px 15px; font-size: 13px; font-weight: 600; }
QPushButton#nav:hover { background: #23314c; color: white; }
QPushButton#nav:checked { background: #304c91; color: white; }
QLabel#heading { font-size: 27px; font-weight: 700; color: #172236; }
QLabel#muted { color: #65758b; }
QLabel#section { font-size: 16px; font-weight: 650; }
QLabel#amount { color: #172236; font-size: 28px; font-weight: 700; }
QLabel#metricLabel { color: #65758b; font-size: 12px; font-weight: 600; }
QLabel#badge { background: #e7f3ed; color: #237756; padding: 4px 9px; border-radius: 7px; font-weight: 600; }
QFrame#card { background: white; border: 1px solid #e4e9f1; border-radius: 14px; }
QPushButton { background: white; border: 1px solid #dce3ec; border-radius: 9px; padding: 9px 13px; font-weight: 600; }
QPushButton:hover { background: #edf2ff; border-color: #b7c9ff; }
QPushButton#primary { background: #3867e8; border-color: #3867e8; color: white; }
QPushButton#primary:hover { background: #2d55cd; }
QComboBox { background: white; border: 1px solid #dce3ec; border-radius: 9px; padding: 8px 10px; min-width: 155px; }
QComboBox::drop-down { border: none; width: 28px; }
QComboBox QAbstractItemView { background: white; selection-background-color: #e9efff; selection-color: #172236; border: 1px solid #dce3ec; }
QTableWidget { border: none; background: white; gridline-color: #edf0f5; selection-background-color: #edf2ff; selection-color: #172236; }
QHeaderView::section { background: #f5f7fb; color: #65758b; border: none; padding: 11px 8px; font-weight: 600; }
QScrollArea { border: none; background: #f5f7fb; }
QScrollBar:vertical { background: #f0f3f8; width: 9px; margin: 0; }
QScrollBar::handle:vertical { background: #c7d1e2; border-radius: 4px; min-height: 28px; }
QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical { height: 0; }
"""

def fmt(value):
    return f"{value:,.2f}".rstrip("0").rstrip(".").replace(",", "_").replace(".", ",").replace("_", ".")

def label(text="", role=""):
    widget = QLabel(text)
    if role:
        widget.setObjectName(role)
    return widget

def card():
    frame = QFrame()
    frame.setObjectName("card")
    layout = QVBoxLayout(frame)
    layout.setContentsMargins(20, 18, 20, 18)
    layout.setSpacing(10)
    return frame, layout

def table(columns):
    widget = QTableWidget(0, len(columns))
    widget.setHorizontalHeaderLabels(columns)
    widget.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
    widget.verticalHeader().hide()
    widget.setShowGrid(False)
    widget.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
    widget.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
    widget.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
    return widget

def fill(widget, rows):
    widget.setRowCount(len(rows))
    for row, values in enumerate(rows):
        widget.setRowHeight(row, 37)
        for column, value in enumerate(values):
            item = QTableWidgetItem(str(value))
            item.setTextAlignment(Qt.AlignmentFlag.AlignLeft if column == 0 else Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
            widget.setItem(row, column, item)

class Chart(QWidget):
    def __init__(self, mode="line"):
        super().__init__()
        self.mode, self.rows = mode, []
        self.setMinimumHeight(185)
        self.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)

    def set_rows(self, rows):
        self.rows = rows
        self.update()

    def paintEvent(self, event):
        if not self.rows:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        left, top, right, bottom = 54, 18, self.width()-12, self.height()-28
        maximum = max(1, max(value for _, value in self.rows))
        painter.setFont(QFont("Segoe UI", 9))
        for fraction in (0, .25, .5, .75, 1):
            y = bottom - (bottom-top)*fraction
            painter.setPen(QPen(QColor(GRID), 1))
            painter.drawLine(QPointF(left,y), QPointF(right,y))
            value = maximum*fraction
            axis = fmt(value/1000)+"K" if value >= 1000 else fmt(value)
            painter.setPen(QColor(MUTED))
            painter.drawText(QRectF(0,y-9,left-7,18), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, axis)
        slot = (right-left)/len(self.rows)
        step = 1 if len(self.rows) <= 7 else (len(self.rows)+5)//6
        points=[]
        for i, (name, value) in enumerate(self.rows):
            x = left+slot*(i+.5)
            y = bottom-(bottom-top)*value/maximum
            points.append(QPointF(x,y))
            if self.mode == "bar":
                width=min(42,slot*.62)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(QColor(BLUE if value == maximum else "#aabdf8"))
                painter.drawRoundedRect(QRectF(x-width/2,y,width,max(1,bottom-y)), 4, 4)
            if i % step == 0 or i == len(self.rows)-1:
                painter.setPen(QColor(MUTED))
                painter.drawText(QRectF(x-34,bottom+6,68,20), Qt.AlignmentFlag.AlignHCenter, name)
        if self.mode == "line":
            path=QPainterPath(points[0])
            for point in points[1:]:
                path.lineTo(point)
            area=QPainterPath(path)
            area.lineTo(points[-1].x(),bottom)
            area.lineTo(points[0].x(),bottom)
            area.closeSubpath()
            painter.fillPath(area,QColor("#e9efff"))
            painter.setPen(QPen(QColor(BLUE),2.8))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.drawPath(path)
            painter.setBrush(QColor(BLUE))
            painter.drawEllipse(points[-1],4,4)
        painter.end()

class Ranking(QWidget):
    def __init__(self):
        super().__init__()
        self.rows=[]
        self.setMinimumHeight(210)

    def set_rows(self, rows):
        self.rows=rows
        self.update()

    def paintEvent(self, event):
        if not self.rows:
            return
        p=QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        maximum=max(1,max(value for _,value in self.rows))
        step=min(39,max(28,(self.height()-4)/len(self.rows)))
        for i,(name,value) in enumerate(self.rows):
            y=i*step
            p.setFont(QFont("Segoe UI",10))
            p.setPen(QColor(INK))
            p.drawText(QRectF(0,y,self.width()-70,19),Qt.AlignmentFlag.AlignLeft,name)
            p.setPen(QColor(MUTED))
            p.drawText(QRectF(self.width()-70,y,70,19),Qt.AlignmentFlag.AlignRight,fmt(value))
            p.setPen(Qt.PenStyle.NoPen)
            p.setBrush(QColor("#edf1f7"))
            p.drawRoundedRect(QRectF(0,y+22,self.width(),5),2,2)
            p.setBrush(QColor(BLUE))
            p.drawRoundedRect(QRectF(0,y+22,self.width()*value/maximum,5),2,2)
        p.end()

class Window(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("FEPOST Analytics")
        self.resize(1440, 920)
        self.setMinimumSize(1080,740)
        self.text=DEMO.read_text(encoding="utf-8")
        self.source="Kurgusal örnek veri"
        self.result=None
        shell=QWidget()
        self.setCentralWidget(shell)
        base=QHBoxLayout(shell)
        base.setContentsMargins(0,0,0,0)
        base.setSpacing(0)
        sidebar=QFrame()
        sidebar.setObjectName("sidebar")
        sidebar.setFixedWidth(218)
        side=QVBoxLayout(sidebar)
        side.setContentsMargins(18,24,18,24)
        side.setSpacing(8)
        side.addWidget(label("FEPOST", "brand"))
        side.addWidget(label("ANALYTICS", "sideCaption"))
        side.addSpacing(32)
        side.addWidget(label("ÇALIŞMA ALANI","sideCaption"))
        self.nav=[]
        for i,title in enumerate(("Genel bakış","Talep tahmini","Veri kalitesi")):
            button=QPushButton(title)
            button.setObjectName("nav")
            button.setCheckable(True)
            button.clicked.connect(lambda checked,index=i:self.show_page(index))
            side.addWidget(button)
            self.nav.append(button)
        side.addStretch()
        side.addWidget(label("●  Yerel veri analizi","sideFooter"))
        side.addWidget(label("Sistem Analizi ve Tasarımı","sideFooter"))
        base.addWidget(sidebar)
        work=QWidget()
        work.setObjectName("workspace")
        base.addWidget(work,1)
        outer=QVBoxLayout(work)
        outer.setContentsMargins(28,22,28,18)
        outer.setSpacing(16)
        toolbar=QHBoxLayout()
        titlecol=QVBoxLayout()
        self.heading=label("Genel bakış","heading")
        self.source_label=label("","muted")
        titlecol.addWidget(self.heading)
        titlecol.addWidget(self.source_label)
        toolbar.addLayout(titlecol,1)
        self.product=QComboBox()
        self.product.currentIndexChanged.connect(self.select)
        toolbar.addWidget(self.product)
        for name, callback, primary in (("Örnek veri",self.load_demo,False),("CSV yükle",self.open_csv,True)):
            button=QPushButton(name)
            if primary: button.setObjectName("primary")
            button.clicked.connect(callback)
            toolbar.addWidget(button)
        outer.addLayout(toolbar)
        self.stack=QStackedWidget()
        outer.addWidget(self.stack,1)
        self.status=label("Analiz hazırlanıyor…","muted")
        footer=QHBoxLayout()
        footer.addWidget(self.status,1)
        sample=QPushButton("Örnek CSV kaydet")
        sample.clicked.connect(self.save_sample)
        footer.addWidget(sample)
        outer.addLayout(footer)
        self.build_sales()
        self.build_forecast()
        self.build_quality()
        self.show_page(0)
        self.refresh()

    def page(self):
        scroll=QScrollArea()
        scroll.setWidgetResizable(True)
        page=QWidget()
        page.setObjectName("page")
        layout=QVBoxLayout(page)
        layout.setContentsMargins(0,0,0,0)
        layout.setSpacing(14)
        scroll.setWidget(page)
        self.stack.addWidget(scroll)
        return layout

    def metric_card(self, title, subtitle):
        frame, box=card()
        box.addWidget(label(title,"metricLabel"))
        value=label("—","amount")
        box.addWidget(value)
        box.addWidget(label(subtitle,"muted"))
        return frame,value

    def build_sales(self):
        page=self.page()
        kpis=QHBoxLayout()
        kpis.setSpacing(12)
        self.kpis={}
        for key,title,sub in (("revenue","TOPLAM CİRO","Satış dönemi"),("quantity","SATILAN ÜRÜN","Toplam adet"),("daily_average","GÜNLÜK ORTALAMA","Adet / gün"),("product_count","ÜRÜN ÇEŞİDİ","Kayıtlı ürünler")):
            frame,value=self.metric_card(title,sub)
            self.kpis[key]=value
            kpis.addWidget(frame,1)
        page.addLayout(kpis)
        top=QHBoxLayout()
        top.setSpacing(14)
        frame,box=card()
        box.addWidget(label("Ciro eğilimi","section"))
        box.addWidget(label("Son 30 gün · Türk lirası","muted"))
        self.revenue=Chart()
        box.addWidget(self.revenue,1)
        top.addWidget(frame,3)
        frame,box=card()
        box.addWidget(label("En çok satan ürünler","section"))
        box.addWidget(label("Toplam satış adedi","muted"))
        self.ranking=Ranking()
        box.addWidget(self.ranking,1)
        top.addWidget(frame,2)
        page.addLayout(top,1)
        lower=QHBoxLayout()
        lower.setSpacing(14)
        frame,box=card()
        box.addWidget(label("Haftanın günlerine göre satış","section"))
        self.weekdays=Chart("bar")
        box.addWidget(self.weekdays,1)
        lower.addWidget(frame,2)
        frame,box=card()
        box.addWidget(label("Ürün performansı","section"))
        self.products=table(("Ürün","Adet","Ciro"))
        self.products.setMinimumHeight(190)
        box.addWidget(self.products,1)
        lower.addWidget(frame,3)
        page.addLayout(lower,1)

    def build_forecast(self):
        page=self.page()
        top=QHBoxLayout()
        frame,self.forecast_total=self.metric_card("7 GÜNLÜK TAHMİN","Önerilen adet")
        top.addWidget(frame,1)
        frame,self.model_name=self.metric_card("SEÇİLEN YÖNTEM","Düşük test hatasına göre")
        self.model_name.setStyleSheet("font-size:21px")
        top.addWidget(frame,1)
        frame,self.mae=self.metric_card("ORTALAMA MUTLAK HATA","Test verisi · adet")
        top.addWidget(frame,1)
        page.addLayout(top)
        frame,box=card()
        box.addWidget(label("Gelecek hafta talebi","section"))
        self.forecast_chart=Chart("bar")
        box.addWidget(self.forecast_chart,1)
        page.addWidget(frame,1)
        frame,box=card()
        box.addWidget(label("Günlük tahmin karşılaştırması","section"))
        self.future=table(("Tarih","Random Forest","Geçen hafta","Önerilen adet"))
        self.future.setMinimumHeight(270)
        box.addWidget(self.future,1)
        page.addWidget(frame,1)

    def build_quality(self):
        page=self.page()
        top=QHBoxLayout()
        self.quality_values={}
        for key,title in (("raw","HAM KAYIT"),("valid","GEÇERLİ"),("invalid","GEÇERSİZ"),("duplicates","TEKRAR / ÇAKIŞMA")):
            frame,value=self.metric_card(title,"Satış kayıtları")
            self.quality_values[key]=value
            top.addWidget(frame,1)
        page.addLayout(top)
        scores=QHBoxLayout()
        frame,box=card()
        box.addWidget(label("Model değerlendirme","section"))
        self.scores=table(("Yöntem","MAE","RMSE"))
        self.scores.setMinimumHeight(110)
        box.addWidget(self.scores)
        self.missing=label("","muted")
        box.addWidget(self.missing)
        scores.addWidget(frame,2)
        frame,box=card()
        box.addWidget(label("Modelin kullandığı özellikler","section"))
        self.importance=Ranking()
        box.addWidget(self.importance)
        scores.addWidget(frame,2)
        page.addLayout(scores)
        frame,box=card()
        box.addWidget(label("14 günlük geçmiş test","section"))
        self.holdout=table(("Tarih","Gerçek","Random Forest","Geçen hafta"))
        self.holdout.setMinimumHeight(270)
        box.addWidget(self.holdout,1)
        page.addWidget(frame,1)

    def show_page(self,index):
        self.stack.setCurrentIndex(index)
        self.heading.setText(("Genel bakış","Talep tahmini","Veri kalitesi ve model testi")[index])
        for i,button in enumerate(self.nav):
            button.setChecked(i==index)

    def refresh(self, product=None, result=None):
        self.status.setText("Veri hazırlanıyor ve model hesaplanıyor…")
        QApplication.processEvents()
        result=result if result is not None else analyze(self.text,product)
        self.result=result
        m,q,f=result["metrics"],result["quality"],result["forecast"]
        self.product.blockSignals(True)
        self.product.clear()
        self.product.addItem("Tüm ürünler",None)
        for row in result["products"]: self.product.addItem(row["name"],row["name"])
        self.product.setCurrentIndex(0 if product is None else self.product.findData(product))
        self.product.blockSignals(False)
        self.source_label.setText(f"{self.source}  •  {m['start']} – {m['end']}  •  {m['days']} gün")
        for key,value in self.kpis.items(): value.setText(("₺" if key=="revenue" else "")+fmt(m[key]))
        self.revenue.set_rows([(r["date"][5:],r["revenue"]) for r in result["daily"][-30:]])
        self.ranking.set_rows([(r["name"],r["quantity"]) for r in result["products"][:6]])
        self.weekdays.set_rows([(name,r["quantity"]) for name,r in zip(("Pzt","Sal","Çar","Per","Cum","Cmt","Paz"),result["weekdays"])])
        fill(self.products,[(r["name"],fmt(r["quantity"]),"₺"+fmt(r["revenue"])) for r in result["products"]])
        for key,value in self.quality_values.items(): value.setText(fmt(q[key]+(q["conflicts"] if key=="duplicates" else 0)))
        self.missing.setText(f"Eksik gün: {m['missing_days']} · Sıfır satış kabul edilir.")
        if f["available"]:
            winner=f["winner"]
            self.forecast_total.setText(fmt(sum(r["amount"] for r in f["future"])))
            self.model_name.setText("Random Forest" if winner=="random_forest" else "Geçen hafta")
            self.mae.setText(fmt(f["model" if winner=="random_forest" else "baseline"]["mae"]))
            self.forecast_chart.set_rows([(r["date"][5:],r["amount"]) for r in f["future"]])
            fill(self.future,[(r["date"],fmt(r["model"]),fmt(r["baseline"]),r["amount"]) for r in f["future"]])
            fill(self.scores,[("Random Forest",fmt(f["model"]["mae"]),fmt(f["model"]["rmse"])),("Geçen hafta",fmt(f["baseline"]["mae"]),fmt(f["baseline"]["rmse"]))])
            self.importance.set_rows([(r["name"],r["value"]) for r in f["importance"][:5]])
            fill(self.holdout,[(r["date"],fmt(r["actual"]),fmt(r["model"]),fmt(r["baseline"])) for r in f["holdout"]])
        else:
            self.forecast_total.setText("—")
            self.model_name.setText("Yetersiz veri")
            self.mae.setText("—")
            self.forecast_chart.set_rows([])
            self.importance.set_rows([])
            for widget in (self.future,self.scores,self.holdout): fill(widget,[])
            self.missing.setText(f["message"])
        self.status.setText("●  Analiz tamamlandı" if f["available"] else f["message"])

    def select(self,index):
        if index>=0: self.refresh(self.product.currentData())

    def load_demo(self):
        self.text,self.source=DEMO.read_text(encoding="utf-8"),"Kurgusal örnek veri"
        self.refresh()

    def open_csv(self):
        name,_=QFileDialog.getOpenFileName(self,"Satış dosyası seç","","CSV dosyası (*.csv)")
        if not name: return
        try:
            path=Path(name)
            if path.stat().st_size>8_000_000: raise ValueError("CSV dosyası en fazla 8 MB olabilir.")
            text=path.read_text(encoding="utf-8-sig")
            result=analyze(text)
        except (OSError,UnicodeError,ValueError) as error:
            QMessageBox.warning(self,"Dosya hatası",str(error))
            return
        self.text,self.source=text,path.name
        self.refresh(result=result)

    def save_sample(self):
        name,_=QFileDialog.getSaveFileName(self,"Örnek CSV kaydet","fepost-demo-satis.csv","CSV dosyası (*.csv)")
        if name:
            try: shutil.copyfile(DEMO,name)
            except OSError as error: QMessageBox.warning(self,"Dosya hatası",str(error))

def load_fonts():
    font_dir = Path(os.environ.get("WINDIR", "C:/Windows")) / "Fonts"
    for filename in ("segoeui.ttf", "segoeuib.ttf", "seguisb.ttf"):
        if (font_dir / filename).is_file():
            QFontDatabase.addApplicationFont(str(font_dir / filename))


def main():
    app=QApplication(sys.argv)
    load_fonts()
    app.setStyle("Fusion")
    app.setStyleSheet(STYLE)
    window=Window()
    window.show()
    sys.exit(app.exec())
