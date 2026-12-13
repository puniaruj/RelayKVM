from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QLinearGradient, QRadialGradient
from PySide6.QtWidgets import QWidget, QLabel, QPushButton, QFrame, QVBoxLayout, QCheckBox

STYLE = """
QWidget { color:#132940; font-size:14px; }
QLabel {background:transparent;}
QLabel#brand {font-size:23px;font-weight:700;letter-spacing:-1px}
QLabel#heading {font-size:19px;font-weight:650}
QLabel#muted {color:#415976;font-size:13px}
QLabel#caption {font-size:13px;font-weight:600}
QLabel#state {font-size:13px; color:#1b5269;font-weight:600}
QFrame#glass {border-radius:22px;background:rgba(255,255,255,143);border:1px solid rgba(255,255,255,225)}
QPushButton {font-weight:550; border-radius:13px;padding:9px 14px;
             border:1px solid rgba(255,255,255,214);background:rgba(255,255,255,132)}
QPushButton:hover {background:#f8fcff}
QPushButton:pressed {background:#ccdfee}
QPushButton:disabled {color:#62768a;background:rgba(220,230,240,120)}
QPushButton#nav {background:transparent; border:0; padding:7px 15px;color:#435a78}
QPushButton#nav:checked {background:rgba(255,255,255,214);color:#132940}
QPushButton#primary {background:#163e60;color:white;border:1px solid #2c577c;
                      font-weight:600;padding:12px; border-radius:15px}
QPushButton#primary:hover {background:#225378}
QPushButton#primary:disabled {background:#66829c}
QPushButton#link {background:transparent;color:#225779;border:none;padding:6px}
QPushButton#link:hover {color:#091b35}
QLineEdit,QComboBox {padding:10px 12px;border-radius:12px;
  border:1px solid rgba(130,163,186,94);background:rgba(255,255,255,180);
  selection-background-color:#215878;selection-color:white}
QLineEdit:focus,QComboBox:focus,QPushButton:focus {border:1px solid #4284bd}
QLineEdit:disabled,QComboBox:disabled {color:#3e5470}
QComboBox::drop-down {width:28px;border:none}
QComboBox QAbstractItemView {background:white;color:#163e60;selection-background-color:#bee7fb}
QCheckBox {font-weight:550; spacing:10px; padding:6px 0}
QCheckBox::indicator {width:34px;height:20px;border-radius:10px;background:#a5b6c9}
QCheckBox::indicator:checked {background:#13678b}
QMenu {background:#f3f9ff;color:#102640;}
QMenu::item:selected {background:#cdeafd}
"""

class Toggle(QCheckBox):
    def paintEvent(self,event):
        super().paintEvent(event)
        painter = QPainter(self)
        painter.setRenderHint(QPainter.Antialiasing)
        painter.setPen(Qt.NoPen)
        painter.setBrush(QColor("white"))
        painter.drawEllipse(QPointF(24 if self.isChecked() else 10,self.height()/2),7,7)
        painter.end()

class Surface(QWidget):
    def paintEvent(self,event):
        p = QPainter(self)
        p.fillRect(self.rect(),QColor("#e9f1fb"))
        for x,y,r,color in ((.06,.28,350,"#95dafa"),(.98,.1,330,"#bcbcf5"),
                             (.9,.95,400,"#99e4dc"),(.08,.89,300,"#ced4fc")):
            g = QRadialGradient(self.width()*x,self.height()*y,r)
            c = QColor(color)
            g.setColorAt(0,c)
            c.setAlpha(0)
            g.setColorAt(1,c)
            p.fillRect(self.rect(),g)
        p.end()

class Devices(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(108)
        self.active = ""
    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        mid = self.width()/2
        p.setPen(Qt.NoPen)
        for i in range(-4,5):
            p.setBrush(QColor("#148797" if self.active else "#9eb5cb"))
            p.drawEllipse(QPointF(mid+11*i,43),2.2,2.2)
        for offset,title in [(-112,"Windows"),(112,"Mac")]:
            x = mid+offset
            p.setPen(QPen(QColor("#ffffff"),1.5))
            p.setBrush(QColor(255,255,255,170))
            p.drawRoundedRect(QRectF(x-43,13,86,55),9,9)
            g = QLinearGradient(x-40,15,x+40,70)
            g.setColorAt(0,QColor("#337ace" if offset<0 else "#5154be"))
            g.setColorAt(1,QColor("#84e4ed" if offset<0 else "#ffaacb"))
            p.setPen(Qt.NoPen)
            p.setBrush(g)
            p.drawRoundedRect(QRectF(x-39,17,78,47),6,6)
            p.setBrush(QColor("#ffffff"))
            if offset<0:
                for i in [-9,1]:
                    for j in [32,42]:
                        p.drawRect(QRectF(x+i,j,8,8))
                p.drawRoundedRect(QRectF(x-6,67,12,6),1,1)
                p.drawRoundedRect(QRectF(x-18,72,36,3),1,1)
            else:
                p.drawRoundedRect(QRectF(x-50,69,100,5),2,2)
                p.setPen(QPen(QColor("#ffffff"),2))
                p.drawLine(QPointF(x-6,33),QPointF(x+1,40))
                p.drawLine(QPointF(x+1,40),QPointF(x-6,47))
                p.drawLine(QPointF(x+3,47),QPointF(x+10,47))
            p.setPen(QColor("#15324c"))
            p.drawText(QRectF(x-54,80,108,25),Qt.AlignCenter,title)
            if self.active==title:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#058875"))
                p.drawEllipse(QPointF(x-39,93),4,4)
        p.end()

def label(text,name="muted"):
    w = QLabel(text)
    w.setTextFormat(Qt.PlainText)
    w.setObjectName(name)
    return w

def button(text,callback,name=""):
    w = QPushButton(text)
    w.setObjectName(name)
    w.setCursor(Qt.PointingHandCursor)
    w.clicked.connect(callback)
    return w

def panel(layout):
    w = QFrame()
    w.setObjectName("glass")
    box = QVBoxLayout(w)
    box.setContentsMargins(21,17,21,18)
    box.setSpacing(10)
    layout.addWidget(w)
    return box
