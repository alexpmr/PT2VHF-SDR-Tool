"""Coração vermelho do "Apoie o projeto" (botão do cabeçalho, menu Ajuda e janela Sobre).

O texto de um QPushButton/QAction não aceita cor por trecho; o coração vira um ícone vermelho
desenhado em vetor e o texto do botão fica sem o caractere "♥", com a cor do tema.
"""
from __future__ import annotations

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QColor, QIcon, QPainter, QPainterPath, QPixmap

HEART_RED = "#e0245e"


def _heart_pixmap(size: int, color: str = HEART_RED) -> QPixmap:
    pix = QPixmap(size, size)
    pix.fill(Qt.transparent)
    p = QPainter(pix)
    p.setRenderHint(QPainter.Antialiasing)
    s = size / 16.0
    path = QPainterPath(QPointF(8 * s, 14.2 * s))
    path.cubicTo(QPointF(-1.5 * s, 7.5 * s), QPointF(2.0 * s, -0.5 * s), QPointF(8 * s, 4.2 * s))
    path.cubicTo(QPointF(14.0 * s, -0.5 * s), QPointF(17.5 * s, 7.5 * s), QPointF(8 * s, 14.2 * s))
    path.closeSubpath()
    p.setPen(Qt.NoPen)
    p.setBrush(QColor(color))
    p.drawPath(path)
    p.end()
    return pix


def heart_icon(color: str = HEART_RED) -> QIcon:
    icon = QIcon()
    for size in (16, 20, 24, 32, 48, 64):
        icon.addPixmap(_heart_pixmap(size, color))
    return icon
