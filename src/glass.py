# Copyright (C) 2026 Aruj Punia
# SPDX-License-Identifier: GPL-3.0-only
from PySide6.QtCore import Qt, QPointF, QRectF
from PySide6.QtGui import QColor, QPainter, QPen, QLinearGradient, QRadialGradient
from PySide6.QtWidgets import QWidget, QLabel, QPushButton, QFrame, QVBoxLayout, QCheckBox

from PySide6.QtGui import QIcon,QPixmap,QPainterPath
import sys

STYLE = """
QWidget { color:#eef5ff; font-size:14px; }
QLabel {background:transparent;}
QLabel#brand {font-size:22px;font-weight:700;letter-spacing:-1px}
QLabel#heading {font-size:18px;font-weight:650}
QLabel#muted {color:#b6c6dc;font-size:13px}
QLabel#caption {font-size:13px;font-weight:600;color:#deeafb}
QLabel#state {font-size:14px; color:#c1f8f0;font-weight:600}
QFrame#glass {border-radius:22px;background:rgba(18,26,48,132);border:1px solid rgba(211,231,255,42)}
QPushButton {font-weight:550; border-radius:12px;padding:9px 13px;
             border:1px solid rgba(210,238,255,46);background:rgba(200,231,255,20)}
QPushButton:hover {background:rgba(189,226,255,42)}
QPushButton:pressed {background:#293957}
QPushButton:disabled {color:#8594ae;background:rgba(110,130,164,26)}
QPushButton#nav,QPushButton#chrome {background:transparent; border:0;padding:7px 10px;color:#bdc9df}
QPushButton#chrome {font-size:19px;padding:2px 5px;}
QPushButton#chrome:hover,QPushButton#nav:hover {background:rgba(255,255,255,22);color:white}
QPushButton#nav:checked {background:rgba(215,231,255,32);color:white}
QPushButton#role {border:1px solid rgba(255,255,255,24);background:rgba(5,9,25,92);color:#b5c5df}
QPushButton#role:hover {background:rgba(127,187,247,36)}
QPushButton#role:checked {background:rgba(89,231,217,35);color:#96fcec;border:1px solid rgba(121,247,233,112)}
QPushButton#primary {background:qlineargradient(x1:0,y1:0,x2:1,y2:0,stop:0 #77efd4,stop:1 #8bcdfd);color:#071b2b;
                      border:1px solid #a3efff;font-weight:700;padding:12px; border-radius:14px}
QPushButton#primary:hover {background:#aaf5f0}
QPushButton#primary:disabled {background:#58728b}
QPushButton#link {background:transparent;color:#92d9fc;border:none;padding:5px}
QPushButton#link:hover {color:white}
QLineEdit,QComboBox {padding:10px 12px;border-radius:12px;
  border:1px solid rgba(176,206,244,46);background:rgba(3,10,27,148);
  selection-background-color:#275878;selection-color:white}
QLineEdit:focus,QComboBox:focus,QPushButton:focus {border:1px solid #73cec4}
QLineEdit:disabled,QComboBox:disabled {color:#adbfdb}
QComboBox::drop-down {width:28px;border:none}
QComboBox QAbstractItemView {background:#142039;color:white;selection-background-color:#31648a}
QCheckBox {font-weight:550; spacing:10px; padding:5px 0}
QCheckBox:disabled {color:#8b9bb7}
QCheckBox::indicator {width:34px;height:20px;border-radius:10px;background:#50617c}
QCheckBox::indicator:checked {background:#108778}
QMenu,QMessageBox,QToolTip {background:#18253d;color:#f0f9ff}
QMenu::item:selected {background:#2c5270}
"""

def status_icon(connected):
    image = QPixmap(64,64)
    image.fill(Qt.transparent)
    p = QPainter(image)
    p.setRenderHint(QPainter.Antialiasing)
    p.setBrush(QColor("#31e599" if connected else "#98a0ae"))
    p.setPen(Qt.NoPen)
    p.drawRoundedRect(QRectF(2,2,60,60),17,17)
    pen = QPen(QColor("#0c1927"),5)
    pen.setCapStyle(Qt.RoundCap)
    p.setPen(pen)
    for y,d in [(23,1),(41,-1)]:
        point = QPointF(32+d*16,y)
        p.drawLine(QPointF(32-d*16,y),point)
        for dy in (-8,8):
            p.drawLine(point,QPointF(32+d*8,y+dy))
    p.end()
    icon = QIcon(image)
    icon.setIsMask(False)
    return icon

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
    def mousePressEvent(self,event):
        if event.button()==Qt.LeftButton and event.position().y()<64:
            self.windowHandle().startSystemMove()

    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        path = QPainterPath()
        path.addRoundedRect(QRectF(self.rect()).adjusted(1,1,-1,-1),26,26)
        p.setClipPath(path)
        p.fillPath(path,QColor(7,12,26,218))
        for x,y,r,color,alpha in ((.05,.16,280,"#0aa1b5",83),(.93,.08,360,"#7955eb",93),
                                   (1,.85,315,"#087989",68),(.05,.93,275,"#504ebb",52)):
            g = QRadialGradient(self.width()*x,self.height()*y,r)
            c = QColor(color)
            c.setAlpha(alpha)
            g.setColorAt(0,c)
            c.setAlpha(0)
            g.setColorAt(1,c)
            p.fillRect(self.rect(),g)
        p.setClipping(False)
        p.setPen(QPen(QColor(222,248,255,55),1))
        p.drawPath(path)
        p.end()

class Devices(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(106)
        self.server = False
        self.active = ""
    def paintEvent(self,event):
        p = QPainter(self)
        p.setRenderHint(QPainter.Antialiasing)
        mid = self.width()/2
        p.setPen(Qt.NoPen)
        for i in range(-4,5):
            if abs(i)<2: continue
            p.setBrush(QColor("#73eed9" if self.active else "#9eb5cb"))
            p.drawEllipse(QPointF(mid+11*i,43),2.2,2.2)
        d = 1 if (sys.platform=="win32") != self.server else -1
        p.setPen(QPen(QColor("#7df5d9" if self.active else "#bbd7fa"),2))
        for dy in (-6,6):
            p.drawLine(QPointF(mid-3*d,43+dy),QPointF(mid+4*d,43))
        spread = min(112,mid-55)
        for offset,title in [(-spread,"Windows"),(spread,"Mac")]:
            x = mid+offset
            p.setPen(QPen(QColor("#ffffff"),1.5))
            p.setBrush(QColor(255,255,255,170))
            p.drawRoundedRect(QRectF(x-43,13,86,55),9,9)
            g = QLinearGradient(x-40,15,x+40,70)
            g.setColorAt(0,QColor("#337ace" if offset<0 else "#5154be"))
            g.setColorAt(1,QColor("#84e4ed" if offset<0 else "#bd8dfd"))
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
            p.setPen(QColor("#e1eaf9"))
            p.drawText(QRectF(x-54,80,108,25),Qt.AlignCenter,title)
            if self.active==title:
                p.setPen(Qt.NoPen)
                p.setBrush(QColor("#3af5ac"))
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
