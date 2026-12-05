"""Aba ISM: dispositivos 315/433/868/915 MHz (rtl_433) e alerta de possível jammer."""
from __future__ import annotations

import csv
import json
import time

from PySide6.QtCore import Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (QAbstractItemView, QComboBox, QFileDialog, QGroupBox, QHBoxLayout,
                               QLabel, QMessageBox, QPushButton, QSpinBox, QTableWidget,
                               QTableWidgetItem, QVBoxLayout, QWidget)

from ..ism_rx import ISM_BANDS, IsmDeviceTable


class IsmPanel(QWidget):
    startRequested = Signal()
    stopRequested = Signal()
    COLUMNS = ("Último", "Modelo", "ID", "Canal", "Leitura", "Vezes", "RSSI dB", "SNR dB", "Novo")

    def __init__(self, cfg=None, parent=None):
        super().__init__(parent)
        self.cfg = cfg if cfg is not None else {}
        self.table_data = IsmDeviceTable()
        self.history: list[dict] = []
        self._rows: dict[tuple, int] = {}
        lay = QVBoxLayout(self)
        box = QGroupBox("Recepção RF pelo SDR atual (um modo por vez, somente recepção)")
        bl = QVBoxLayout(box)
        row = QHBoxLayout()
        row.addWidget(QLabel("Faixa:"))
        self.band = QComboBox()
        for key, band in ISM_BANDS.items():
            self.band.addItem(band.label, key)
        idx = self.band.findData(self.cfg.get("ism_band", "433"))
        self.band.setCurrentIndex(max(0, idx))
        self.band.currentIndexChanged.connect(
            lambda _i: self._save("ism_band", self.band.currentData()))
        row.addWidget(self.band, 1)
        row.addWidget(QLabel("Alerta de jammer acima do normal:"))
        self.threshold = QSpinBox()
        self.threshold.setRange(6, 40)
        self.threshold.setSuffix(" dB")
        self.threshold.setValue(int(self.cfg.get("ism_jam_threshold_db", 12)))
        self.threshold.valueChanged.connect(lambda v: self._save("ism_jam_threshold_db", int(v)))
        row.addWidget(self.threshold)
        bl.addLayout(row)
        row = QHBoxLayout()
        self.start = QPushButton("Receber ISM (rtl_433)")
        self.stop = QPushButton("Parar")
        self.stop.setEnabled(False)
        self.start.clicked.connect(self.startRequested.emit)
        self.stop.clicked.connect(self.stopRequested.emit)
        export = QPushButton("Exportar CSV")
        export.clicked.connect(self._export)
        clear = QPushButton("Limpar")
        clear.clicked.connect(self.clear)
        for w in (self.start, self.stop, export, clear):
            row.addWidget(w)
        row.addStretch(1)
        bl.addLayout(row)
        self.noise = QLabel("Piso de ruído: —")
        self.noise.setObjectName("ismNoise")
        bl.addWidget(self.noise)
        self.status = QLabel(
            "Sensores meteorológicos, TPMS, campainhas, controles e medidores Wireless M-Bus "
            "decodificados pelo rtl_433 embarcado. O piso de ruído da faixa é aprendido nos "
            "primeiros 30 s; se ficar muito acima do normal por 5 s, aparece o alerta de "
            "possível jammer. Use ganho fixo (sem AGC) para o alerta ser confiável.")
        self.status.setWordWrap(True)
        self.status.setObjectName("hintLabel")
        bl.addWidget(self.status)
        lay.addWidget(box)
        self.table = QTableWidget(0, len(self.COLUMNS))
        self.table.setHorizontalHeaderLabels(self.COLUMNS)
        self.table.setEditTriggers(QAbstractItemView.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectRows)
        self.table.verticalHeader().setVisible(False)
        self.table.horizontalHeader().setStretchLastSection(True)
        lay.addWidget(self.table, 1)

    def _save(self, key, value):
        self.cfg[key] = value
        save = getattr(self.cfg, "save", None)
        if callable(save):
            save()

    def band_key(self) -> str:
        return self.band.currentData()

    def running(self, on: bool):
        self.start.setEnabled(not on)
        self.stop.setEnabled(on)
        self.band.setEnabled(not on)
        if on:
            self.table_data = IsmDeviceTable()
            self._rows.clear()
            self.table.setRowCount(0)

    def add_event(self, event: dict):
        ts = float(event.get("_timestamp", time.time()))
        dev = self.table_data.ingest(event, ts)
        self.history.insert(0, event)
        del self.history[5000:]
        key = (dev.model, dev.dev_id, dev.channel)
        row = self._rows.get(key)
        if row is None:
            row = self.table.rowCount()
            self.table.insertRow(row)
            self._rows[key] = row
        fmt = lambda v: "" if v is None else f"{float(v):.1f}"  # noqa: E731
        values = (time.strftime("%H:%M:%S", time.localtime(dev.last_seen)), dev.model, dev.dev_id,
                  dev.channel, dev.summary, dev.count, fmt(dev.rssi), fmt(dev.snr),
                  "sim" if dev.new else "")
        for col, value in enumerate(values):
            item = QTableWidgetItem(str(value))
            if dev.new:
                item.setForeground(QColor("#ffb000"))
            self.table.setItem(row, col, item)
        n_new = sum(1 for d in self.table_data.devices.values() if d.new)
        self.status.setText(f"{len(self.table_data.devices)} dispositivo(s), {len(self.history)} "
                            f"leitura(s); {n_new} novo(s) após os primeiros 2 min")

    def set_noise(self, snap: dict):
        state = snap.get("state")
        floor = snap.get("floor_db")
        if state == "learning":
            pct = int(100 * snap.get("learn_progress", 0))
            text = f"Piso de ruído: aprendendo o normal da faixa ({pct} %)"
            style = ""
        else:
            base, excess = snap.get("baseline_db"), snap.get("excess_db") or 0.0
            text = (f"Piso de ruído: {floor:.1f} dBFS (normal {base:.1f}, {excess:+.1f} dB)"
                    if floor is not None and base is not None else "Piso de ruído: —")
            if state == "jammer":
                text = "⚠ POSSÍVEL JAMMER: faixa bloqueada acima do normal. " + text
                style = "color: #ff4040; font-weight: bold;"
            else:
                style = "color: #40c040;"
            if snap.get("alerts"):
                text += f" · alertas na sessão: {snap['alerts']}"
        self.noise.setText(text)
        self.noise.setStyleSheet(style)

    def clear(self):
        self.history.clear()
        self.table_data = IsmDeviceTable()
        self._rows.clear()
        self.table.setRowCount(0)

    def _export(self):
        if not self.history:
            QMessageBox.information(self, "ISM", "Nenhuma leitura para exportar.")
            return
        path, _ = QFileDialog.getSaveFileName(self, "Salvar CSV", "ism_rtl433.csv", "CSV (*.csv)")
        if not path:
            return
        with open(path, "w", newline="", encoding="utf-8") as fh:
            w = csv.writer(fh)
            w.writerow(("timestamp", "faixa", "model", "id", "channel", "rssi", "snr", "json"))
            for ev in reversed(self.history):
                w.writerow((ev.get("_timestamp", ""), ev.get("_band", ""), ev.get("model", ""),
                            ev.get("id", ""), ev.get("channel", ""), ev.get("rssi", ""),
                            ev.get("snr", ""), json.dumps(ev, ensure_ascii=False)))
        self.status.setText(f"Exportado: {path}")

