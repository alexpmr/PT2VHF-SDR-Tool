"""Painel CAT: rádio físico por Hamlib rigctld ou serial/USB nativo, sem PTT.

A comunicação com o rádio roda na thread de ``CatSync``; este painel só
troca mensagens por fila num temporizador da thread principal.
"""
from __future__ import annotations

import queue

from PySide6.QtCore import QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QFormLayout, QGroupBox, QHBoxLayout,
                               QLabel, QLineEdit, QPushButton, QSpinBox, QVBoxLayout, QWidget)

from ..cat import (BACKENDS, DIRECTIONS, ICOM_ADDRESSES, SERIAL_BAUDS, CatSync,
                   list_serial_ports, make_backend)


class RigCtlPanel(QWidget):
    # Pedido de sintonia do SDR vindo do rádio (frequência Hz, modo SDR ou "").
    readReceived = Signal(float, str)

    def __init__(self, cfg, current_sdr_tuning, parent=None):
        super().__init__(parent)
        self.cfg = cfg
        self.current_sdr_tuning = current_sdr_tuning
        self.sync: CatSync | None = None
        self._sync_key = None
        self.forced_by_source = False
        layout = QVBoxLayout(self)
        config = QGroupBox("Rádio físico por CAT — somente recepção (nunca aciona PTT)")
        form = QFormLayout(config)

        self.backend = QComboBox()
        for key, label in BACKENDS.items():
            self.backend.addItem(label, key)
        idx = self.backend.findData(cfg.get("cat_backend", "rigctld"))
        self.backend.setCurrentIndex(max(idx, 0))
        form.addRow("Conexão:", self.backend)

        self.host = QLineEdit(str(cfg.get("cat_host", "127.0.0.1")))
        self.host.setMaximumWidth(260)
        self.port = QSpinBox()
        self.port.setRange(1, 65535)
        self.port.setValue(int(cfg.get("cat_port", 4532)))
        self.port.setMaximumWidth(110)
        self.host_label, self.port_label = QLabel("Host rigctld:"), QLabel("Porta TCP:")
        form.addRow(self.host_label, self.host)
        form.addRow(self.port_label, self.port)

        self.serial_port = QComboBox()
        self.serial_port.setEditable(True)
        self.serial_port.setMinimumWidth(220)
        self.serial_refresh = QPushButton("↻")
        self.serial_refresh.setFixedWidth(30)
        self.serial_refresh.setToolTip("Procurar portas seriais/USB")
        row = QHBoxLayout()
        row.addWidget(self.serial_port, 1)
        row.addWidget(self.serial_refresh)
        self.serial_label = QLabel("Porta serial/USB:")
        form.addRow(self.serial_label, row)
        self.baud = QComboBox()
        for b in SERIAL_BAUDS:
            self.baud.addItem(f"{b} bps", b)
        bidx = self.baud.findData(int(cfg.get("cat_baud", 9600)))
        self.baud.setCurrentIndex(bidx if bidx >= 0 else 1)
        self.baud_label = QLabel("Velocidade:")
        form.addRow(self.baud_label, self.baud)

        self.civ_model = QComboBox()
        self.civ_model.addItem("Outro (endereço manual)", None)
        for model, addr in ICOM_ADDRESSES.items():
            self.civ_model.addItem(f"{model} ({addr:02X}h)", addr)
        self.civ = QSpinBox()
        self.civ.setRange(1, 0xDF)
        self.civ.setDisplayIntegerBase(16)
        self.civ.setPrefix("0x")
        self.civ.setValue(int(cfg.get("cat_civ_address", 0x94)))
        civ_row = QHBoxLayout()
        civ_row.addWidget(self.civ_model, 1)
        civ_row.addWidget(self.civ)
        self.civ_label = QLabel("Endereço CI-V:")
        form.addRow(self.civ_label, civ_row)

        self.direction = QComboBox()
        for key, label in DIRECTIONS.items():
            self.direction.addItem(label, key)
        didx = self.direction.findData(cfg.get("cat_direction", "both"))
        self.direction.setCurrentIndex(max(didx, 0))
        form.addRow("Sincronizar:", self.direction)
        self.sync_mode = QCheckBox("Sincronizar também o modo (FM, AM, USB, LSB, CW)")
        self.sync_mode.setChecked(bool(cfg.get("cat_sync_mode", True)))
        form.addRow(self.sync_mode)
        self.auto = QCheckBox("Sincronização contínua ligada")
        self.auto.setChecked(bool(cfg.get("cat_sync_enabled", False)))
        self.auto.setToolTip("Lê o rádio a cada 0,5 s. Girou o dial do rádio: o SDR acompanha. "
                             "Sintonizou no SDR: o rádio acompanha (conforme a direção escolhida). "
                             "Nunca aciona PTT.")
        form.addRow(self.auto)
        layout.addWidget(config)

        buttons = QHBoxLayout()
        self.get_btn = QPushButton("Ler rádio → SDR")
        self.set_btn = QPushButton("Enviar SDR → rádio")
        self.get_btn.setToolTip("Lê frequência/modo e sintoniza o SDR uma vez; não altera o rádio.")
        self.set_btn.setToolTip("Envia frequência/modo do SDR ao rádio uma vez, sem PTT.")
        buttons.addWidget(self.get_btn)
        buttons.addWidget(self.set_btn)
        buttons.addStretch(1)
        layout.addLayout(buttons)
        self.radio_label = QLabel("Rádio: —")
        self.radio_label.setObjectName("catRadioLabel")
        layout.addWidget(self.radio_label)
        self.status = QLabel("Escolha a conexão do rádio. O CAT é independente do SDR.")
        self.status.setWordWrap(True)
        layout.addWidget(self.status)
        info = QLabel(
            "Serial/USB nativo: ative o CAT no menu do rádio e use a mesma velocidade aqui. "
            "A porta é aberta com RTS e DTR desligados para não acionar PTT/CW por essas linhas, "
            "e só são enviados comandos de frequência e modo. Outros rádios: use o Hamlib "
            "rigctld (ex.: rigctld -m <modelo> -r COM3 -s 9600). Não exponha a porta CAT à Internet. "
            "Para ouvir o próprio rádio, escolha a fonte \"Rádio físico (CAT + áudio)\" na aba Receptor.")
        info.setWordWrap(True)
        info.setObjectName("hintLabel")
        layout.addWidget(info)
        layout.addStretch(1)

        self.backend.currentIndexChanged.connect(self._backend_changed)
        self.serial_refresh.clicked.connect(self.refresh_ports)
        self.civ_model.currentIndexChanged.connect(self._civ_model_changed)
        self.get_btn.clicked.connect(lambda: self._manual("read"))
        self.set_btn.clicked.connect(lambda: self._manual("write"))
        for w in (self.host,):
            w.editingFinished.connect(self._persist)
        self.serial_port.currentTextChanged.connect(self._persist)
        for w in (self.port, self.civ):
            w.valueChanged.connect(self._persist)
        for w in (self.baud, self.direction):
            w.currentIndexChanged.connect(self._persist)
        self.sync_mode.toggled.connect(self._persist)
        self.auto.toggled.connect(self._auto_toggled)
        self.refresh_ports()
        self._backend_changed()
        self.timer = QTimer(self)
        self.timer.setInterval(200)
        self.timer.timeout.connect(self._poll)
        self.timer.start()
        if self.auto.isChecked():
            self._apply_sync()

    # ------------------------------------------------------------ opções
    def options(self) -> dict:
        return {"backend": self.backend.currentData(), "host": self.host.text().strip(),
                "port": int(self.port.value()), "serial_port": self.serial_port.currentText().split(" — ")[0].strip(),
                "baud": int(self.baud.currentData()), "civ_address": int(self.civ.value())}

    def refresh_ports(self):
        current = str(self.cfg.get("cat_serial_port", "")) or self.serial_port.currentText()
        self.serial_port.blockSignals(True)
        self.serial_port.clear()
        ports = list_serial_ports()
        for dev, label in ports:
            self.serial_port.addItem(label, dev)
        if current:
            idx = self.serial_port.findData(current)
            if idx >= 0:
                self.serial_port.setCurrentIndex(idx)
            else:
                self.serial_port.setEditText(current)
        self.serial_port.blockSignals(False)

    def _backend_changed(self, *_):
        kind = self.backend.currentData()
        tcp, serial_, icom = kind == "rigctld", kind != "rigctld", kind == "icom"
        for w in (self.host, self.port, self.host_label, self.port_label):
            w.setVisible(tcp)
        for w in (self.serial_port, self.serial_refresh, self.serial_label, self.baud, self.baud_label):
            w.setVisible(serial_)
        for w in (self.civ_model, self.civ, self.civ_label):
            w.setVisible(icom)
        self._persist()

    def _civ_model_changed(self, *_):
        addr = self.civ_model.currentData()
        if addr is not None:
            self.civ.setValue(int(addr))

    def _persist(self, *_):
        o = self.options()
        self.cfg["cat_backend"] = o["backend"]
        self.cfg["cat_host"] = o["host"]
        self.cfg["cat_port"] = o["port"]
        self.cfg["cat_serial_port"] = o["serial_port"]
        self.cfg["cat_baud"] = o["baud"]
        self.cfg["cat_civ_address"] = o["civ_address"]
        self.cfg["cat_direction"] = self.direction.currentData()
        self.cfg["cat_sync_mode"] = self.sync_mode.isChecked()
        self.cfg["cat_sync_enabled"] = self.auto.isChecked()
        self.cfg["cat_auto_sync"] = False
        self.cfg.save()
        if self.sync is not None:
            self._apply_sync()

    # ------------------------------------------------------------ sincronização
    def _key(self):
        o = self.options()
        return (tuple(sorted(o.items())), self.direction.currentData(),
                self.sync_mode.isChecked(), self.auto.isChecked())

    def _apply_sync(self):
        """(Re)cria o CatSync quando a configuração muda."""
        key = self._key()
        if self.sync is not None and key == self._sync_key:
            return
        self._stop_sync()
        opts = self.options()
        try:
            sync = CatSync(lambda: make_backend(opts), self.direction.currentData(),
                           self.sync_mode.isChecked())
        except ValueError as exc:
            self.status.setText("CAT: " + str(exc))
            return
        sync.auto = self.auto.isChecked()
        self.sync, self._sync_key = sync, key
        self._push_sdr()
        sync.start()
        if sync.auto:
            self.status.setText("Sincronização CAT ligada: " + self.direction.currentText())

    def _stop_sync(self):
        if self.sync is not None:
            self.sync.stop(wait=0.5)
            self._drain()
        self.sync, self._sync_key = None, None

    def _auto_toggled(self, on: bool):
        if not on:
            self.forced_by_source = False
        self._persist()
        if on:
            self._apply_sync()
        elif self.sync is not None:
            self._stop_sync()
            self.status.setText("Sincronização CAT desligada.")

    def _manual(self, action: str):
        if self.sync is None:
            self._apply_sync()
        if self.sync is not None:
            self._push_sdr()
            self.sync.request(action)
            self.status.setText("Comunicação CAT em andamento…")

    def start_for_radio_source(self):
        """Fonte "Rádio físico": liga a sincronização bidirecional se estiver desligada."""
        if self.auto.isChecked():
            return
        self.forced_by_source = True
        bidx = self.direction.findData("both")
        self.direction.blockSignals(True)
        self.direction.setCurrentIndex(bidx)
        self.direction.blockSignals(False)
        self.auto.setChecked(True)

    def release_radio_source(self):
        if self.forced_by_source:
            self.auto.setChecked(False)
        self.forced_by_source = False

    def _push_sdr(self):
        if self.sync is None:
            return
        try:
            hz, mode = self.current_sdr_tuning()
        except Exception:  # noqa: BLE001
            return
        self.sync.update_sdr(hz, mode)

    def _drain(self):
        sync = self.sync
        if sync is None:
            return
        while True:
            try:
                ev = sync.events.get_nowait()
            except queue.Empty:
                break
            kind = ev[0]
            if kind == "tune":
                self.readReceived.emit(float(ev[1]), str(ev[2]))
                self._push_sdr()
            elif kind == "radio":
                self.radio_label.setText(f"Rádio: {ev[1] / 1e6:.6f} MHz · {ev[2] or 'modo não reconhecido'}")
            elif kind == "status":
                self.status.setText(ev[1])
            elif kind == "error":
                self.status.setText("CAT: " + ev[1] + (" — nova tentativa em 2 s" if sync.auto else ""))

    def _poll(self):
        self._push_sdr()
        self._drain()
        if self.sync is not None and not self.sync.auto and self.sync._manual.empty() \
                and self.sync.events.empty() and not self.sync.busy:
            # Uso manual concluído: libera a porta serial para outros programas.
            self._stop_sync()

    def closeEvent(self, event):
        self.stop()
        super().closeEvent(event)

    def stop(self):
        self.timer.stop()
        self._stop_sync()
