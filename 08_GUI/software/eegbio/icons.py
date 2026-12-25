"""One family of icons for the whole program: a white drawing on a rounded colour tile. Drawn here, so no picture files are needed."""
from __future__ import annotations

from PyQt5.QtCore import QPointF, QRectF, Qt
from PyQt5.QtGui import QColor, QFont, QIcon, QPainter, QPainterPath, QPen, QPixmap

TEAL, VIOLET, BLUE, AMBER, RED, SLATE = "#0d9488", "#7c3aed", "#2563eb", "#d97706", "#dc2626", "#475569"
COLOR = {"glove": TEAL, "prosthesis": VIOLET, "en": BLUE, "ar": TEAL, "sun": AMBER, "moon": SLATE, "home": TEAL, "gear": TEAL,
         "expand": TEAL, "pulse": TEAL, "chip": BLUE, "play": TEAL, "stop": SLATE, "alert": RED, "doc": VIOLET, "help": SLATE}


def _line(p: QPainter, *xy) -> None:
    path = QPainterPath(QPointF(xy[0], xy[1]))
    for i in range(2, len(xy), 2):
        path.lineTo(xy[i], xy[i + 1])
    p.drawPath(path)


def _draw(p: QPainter, name: str, bg: QColor) -> None:
    white = QColor("white")
    if name in ("glove", "prosthesis"):                       # an open hand: four fingers, thumb, palm
        p.setPen(QPen(white, 6.5, Qt.SolidLine, Qt.RoundCap))
        for x, top in ((23, 19), (31, 13), (39, 15), (47, 22)):
            _line(p, x, 36, x, top)
        _line(p, 20, 44, 12, 34)
        p.setPen(Qt.NoPen)
        p.setBrush(white)
        p.drawRoundedRect(QRectF(19.5, 32, 31, 21), 8, 8)
        p.setPen(QPen(bg, 2.6, Qt.SolidLine, Qt.RoundCap))
        if name == "glove":                                   # cables on the back of the hand
            for x in (25, 33, 41):
                _line(p, x, 36, x + 1, 52)
        else:                                                 # joints of a mechanical hand
            p.setBrush(bg)
            for x in (27, 35, 43):
                p.drawEllipse(QPointF(x, 42), 2.4, 2.4)
            _line(p, 22, 49, 48, 49)
        return
    p.setPen(QPen(white, 4.6, Qt.SolidLine, Qt.RoundCap, Qt.RoundJoin))
    p.setBrush(Qt.NoBrush)
    if name in ("en", "ar"):
        f = QFont("Arial")
        f.setBold(True)
        f.setPixelSize(30 if name == "en" else 40)
        p.setFont(f)
        p.drawText(QRectF(0, 0, 64, 62 if name == "en" else 56), Qt.AlignCenter, "EN" if name == "en" else "\u0639")
    elif name == "sun":
        p.drawEllipse(QPointF(32, 32), 9, 9)
        for a, b, c, d in ((32, 10, 32, 15), (32, 49, 32, 54), (10, 32, 15, 32), (49, 32, 54, 32), (17, 17, 20, 20), (44, 44, 47, 47), (17, 47, 20, 44), (44, 20, 47, 17)):
            _line(p, a, b, c, d)
    elif name == "moon":
        a, b = QPainterPath(), QPainterPath()
        a.addEllipse(QPointF(30, 33), 19, 19)
        b.addEllipse(QPointF(41, 25), 17, 17)
        p.setPen(Qt.NoPen)
        p.setBrush(white)
        p.drawPath(a.subtracted(b))
    elif name == "home":
        _line(p, 12, 32, 32, 14, 52, 32)
        _line(p, 18, 30, 18, 50, 46, 50, 46, 30)
    elif name == "gear":                                      # three sliders
        for y, x in ((20, 40), (32, 24), (44, 36)):
            _line(p, 13, y, 51, y)
            p.setBrush(bg)
            p.drawEllipse(QPointF(x, y), 5.5, 5.5)
    elif name == "expand":
        for q in ((14, 24, 14, 14, 24, 14), (40, 14, 50, 14, 50, 24), (50, 40, 50, 50, 40, 50), (24, 50, 14, 50, 14, 40)):
            _line(p, *q)
    elif name == "pulse":                                     # "nabd" is Arabic for pulse
        _line(p, 8, 34, 19, 34, 25, 18, 34, 48, 41, 26, 45, 34, 56, 34)
    elif name == "chip":
        p.drawRoundedRect(QRectF(19, 19, 26, 26), 4, 4)
        for v in (26, 38):
            for q in ((v, 11, v, 19), (v, 45, v, 53), (11, v, 19, v), (45, v, 53, v)):
                _line(p, *q)
    elif name in ("play", "stop"):
        p.setBrush(white)
        if name == "play":
            _line(p, 24, 18, 47, 32, 24, 46, 24, 18)
        else:
            p.drawRoundedRect(QRectF(20, 20, 24, 24), 4, 4)
    elif name == "alert":
        _line(p, 32, 13, 53, 49, 11, 49, 32, 13)
        _line(p, 32, 27, 32, 36)
        _line(p, 32, 43, 32, 43.2)
    elif name == "doc":
        _line(p, 18, 12, 38, 12, 48, 22, 48, 52, 18, 52, 18, 12)
        _line(p, 26, 31, 40, 31)
        _line(p, 26, 41, 40, 41)
    else:                                                     # help
        path = QPainterPath(QPointF(23, 24))
        path.cubicTo(24, 9, 46, 12, 41, 26)
        path.cubicTo(39, 32, 32, 31, 32, 40)
        p.drawPath(path)
        _line(p, 32, 50, 32, 50.2)


def pixmap(name: str, size: int = 64, color: str | None = None) -> QPixmap:
    pm = QPixmap(size, size)
    pm.fill(Qt.transparent)
    p = QPainter(pm)
    p.setRenderHints(QPainter.Antialiasing | QPainter.TextAntialiasing)
    p.scale(size / 64, size / 64)
    bg = QColor(color or COLOR[name])
    p.setPen(Qt.NoPen)
    p.setBrush(bg)
    p.drawRoundedRect(QRectF(2, 2, 60, 60), 17, 17)
    _draw(p, name, bg)
    p.end()
    return pm


def icon(name: str, color: str | None = None) -> QIcon:
    return QIcon(pixmap(name, 96, color))
