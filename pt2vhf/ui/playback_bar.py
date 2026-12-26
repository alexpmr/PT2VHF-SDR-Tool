"""Linha do tempo da fonte Arquivo IQ: pausa, salto e horário original da gravação."""
from __future__ import annotations

import time

from PySide6.QtCore import Qt, Signal
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton, QSlider, QStyle, QWidget

STEPS = 10_000


def hms(seconds: float) -> str:
    s = max(0, int(seconds))
    return f"{s // 3600:d}:{s // 60 % 60:02d}:{s % 60:02d}"


class SeekSlider(QSlider):
    """Clicar em qualquer ponto salta direto para ele, em vez de andar uma página."""

    def mousePressEvent(self, ev):  # noqa: N802 (Qt)
        if ev.button() == Qt.LeftButton:
            self.setSliderDown(True)
            self._move(ev)
            ev.accept()
            return
        super().mousePressEvent(ev)

    def mouseMoveEvent(self, ev):  # noqa: N802
        if self.isSliderDown():
            self._move(ev)

    def mouseReleaseEvent(self, ev):  # noqa: N802
        if self.isSliderDown():
            self._move(ev)
            self.setSliderDown(False)

    def _move(self, ev):
        self.setSliderPosition(QStyle.sliderValueFromPosition(
            self.minimum(), self.maximum(), int(ev.position().x()), max(1, self.width())))


class PlaybackBar(QWidget):
    loopChanged = Signal(bool)

    def __init__(self, loop: bool = True, parent=None):
        super().__init__(parent)
        self.src = None
        lay = QHBoxLayout(self)
        lay.setContentsMargins(4, 0, 4, 0)
        self.play = QPushButton("⏸")
        self.play.setFixedWidth(38)
        self.play.setToolTip("Pausar ou continuar a reprodução")
        self.back = QPushButton("⏪ 10 s")
        self.fwd = QPushButton("10 s ⏩")
        self.slider = SeekSlider(Qt.Horizontal)
        self.slider.setRange(0, STEPS)
        self.slider.setToolTip("Arraste ou clique para saltar para qualquer ponto da gravação")
        self.label = QLabel()
        self.label.setObjectName("infoLabel")
        self.loop = QCheckBox("Repetir")
        self.loop.setChecked(loop)
        self.loop.setToolTip("Recomeçar a gravação ao chegar ao fim")
        for w in (self.play, self.back):
            lay.addWidget(w)
        lay.addWidget(self.slider, 1)
        for w in (self.fwd, self.label, self.loop):
            lay.addWidget(w)
        self.play.clicked.connect(self._toggle)
        self.back.clicked.connect(lambda: self._skip(-10))
        self.fwd.clicked.connect(lambda: self._skip(10))
        self.slider.sliderReleased.connect(self._seek)
        self.slider.sliderMoved.connect(self._preview)
        self.loop.toggled.connect(self._loop)
        self.hide()

    def attach(self, src):
        """Liga a barra a uma fonte de reprodução (None ou fonte ao vivo: some)."""
        self.src = src if getattr(src, "is_playback", False) else None
        self.setVisible(self.src is not None)
        self.refresh()

    def _toggle(self):
        if self.src is not None:
            self.src.set_paused(not self.src.paused)
            self.refresh()

    def _skip(self, seconds: float):
        if self.src is not None:
            self.src.seek(self.src.pos + int(seconds * self.src.sample_rate))
            self.refresh()

    def _seek(self):
        if self.src is not None:
            self.src.seek(self.slider.value() * self.src.total // STEPS)
            self.refresh()

    def _loop(self, on: bool):
        if self.src is not None:
            self.src.loop = bool(on)
        self.loopChanged.emit(bool(on))

    def _preview(self, value: int):
        if self.src is not None:
            self._show(value * self.src.total // STEPS)

    def _show(self, pos: int):
        src = self.src
        text = f"{hms(pos / src.sample_rate)} / {hms(src.total / src.sample_rate)}"
        when = src.reader.time_at(min(pos, src.total - 1))
        if when is not None:
            text = time.strftime("%d/%m/%Y %H:%M:%S", time.localtime(when)) + "  ·  " + text
        self.label.setText(text)

    def refresh(self):
        src = self.src
        if src is None:
            return
        self.play.setText("▶" if src.paused else "⏸")
        if not self.slider.isSliderDown():
            self.slider.setValue(src.pos * STEPS // max(1, src.total))
            self._show(src.pos)
