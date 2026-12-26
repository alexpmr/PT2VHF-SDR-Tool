"""Interface dos recursos da v0.3: assistente de sintonia, voltar no tempo, receptores extras
e atualização pelo site oficial."""
from __future__ import annotations

import os
import threading
import time

from PySide6.QtCore import QObject, Qt, QTimer, Signal
from PySide6.QtWidgets import (QCheckBox, QComboBox, QDoubleSpinBox, QGridLayout, QGroupBox,
                               QHBoxLayout, QLabel, QMessageBox, QProgressDialog, QPushButton,
                               QSlider, QVBoxLayout, QWidget)

from .. import __version__, updater
from ..dsp.receiver import MODES


class AssistBox(QGroupBox):
    """Assistente de sintonia (age no VFO e no filtro, não no áudio)."""

    autotuneRequested = Signal()
    detectRequested = Signal()
    filterRequested = Signal()

    def __init__(self, parent=None):
        super().__init__("Assistente de sintonia", parent)
        lay = QVBoxLayout(self)
        row = QHBoxLayout()
        self.b_tune = QPushButton("Auto-sintonia SSB")
        self.b_tune.setToolTip("Analisa ~4 s de fonia e corrige o VFO pelos harmônicos da voz (USB/LSB)")
        self.b_mode = QPushButton("Detectar modo")
        self.b_mode.setToolTip("Identifica WFM, NFM, AM, USB/LSB ou CW e ajusta modo, filtro e sintonia")
        self.b_filter = QPushButton("Ajustar filtro")
        self.b_filter.setToolTip("Ajusta as bordas do passband à largura real do sinal")
        for b in (self.b_tune, self.b_mode, self.b_filter):
            row.addWidget(b)
        lay.addLayout(row)
        self.cont = QCheckBox("Auto-sintonia contínua em SSB (a cada 10 s com voz)")
        lay.addWidget(self.cont)
        self.result = QLabel("")
        self.result.setWordWrap(True)
        self.result.setObjectName("infoLabel")
        lay.addWidget(self.result)
        self.b_tune.clicked.connect(self.autotuneRequested)
        self.b_mode.clicked.connect(self.detectRequested)
        self.b_filter.clicked.connect(self.filterRequested)

    def busy(self, text: str):
        for b in (self.b_tune, self.b_mode, self.b_filter):
            b.setEnabled(False)
        self.result.setText(text)

    def done(self, text: str):
        for b in (self.b_tune, self.b_mode, self.b_filter):
            b.setEnabled(True)
        self.result.setText(text)


class TimeShiftBox(QGroupBox):
    """Voltar no tempo: reouvir os últimos segundos de qualquer frequência da faixa."""

    bufferChanged = Signal(float)
    replayRequested = Signal(float)
    liveRequested = Signal()
    saveRequested = Signal()

    def __init__(self, seconds: float, parent=None):
        super().__init__("Voltar no tempo", parent)
        lay = QGridLayout(self)
        self.size = QComboBox()
        for label, v in (("Desligado", 0), ("10 s", 10), ("20 s", 20), ("30 s", 30), ("60 s", 60)):
            self.size.addItem(label, v)
        i = self.size.findData(int(seconds))
        self.size.setCurrentIndex(i if i >= 0 else 2)
        self.size.setToolTip("Memória usada: ~2 bytes por amostra (ex.: 20 s a 1,2 MS/s ≈ 48 MB)")
        lay.addWidget(QLabel("Buffer:"), 0, 0)
        lay.addWidget(self.size, 0, 1, 1, 3)
        self.b10 = QPushButton("⏪ 10 s")
        self.b30 = QPushButton("⏪ 30 s")
        self.blive = QPushButton("● Ao vivo")
        lay.addWidget(self.b10, 1, 0)
        lay.addWidget(self.b30, 1, 1)
        lay.addWidget(self.blive, 1, 2, 1, 2)
        self.status = QLabel("Ao vivo")
        self.status.setObjectName("infoLabel")
        lay.addWidget(self.status, 2, 0, 1, 4)
        self.save = QPushButton("Salvar em arquivo")
        self.save.setToolTip("Grava em disco tudo o que está no buffer, para abrir depois em Arquivo IQ")
        self.save.clicked.connect(self.saveRequested)
        lay.addWidget(self.save, 3, 0, 1, 4)
        self.size.currentIndexChanged.connect(lambda _: self.bufferChanged.emit(float(self.size.currentData())))
        self.b10.clicked.connect(lambda: self.replayRequested.emit(10.0))
        self.b30.clicked.connect(lambda: self.replayRequested.emit(30.0))
        self.blive.clicked.connect(self.liveRequested)


class ExtrasPanel(QWidget):
    """Até 4 receptores extras ouvidos junto com o principal (mesma faixa)."""

    addRequested = Signal()
    changed = Signal(object)          # ExtraReceiver alterado
    removeRequested = Signal(object)
    tuneMainRequested = Signal(float, str)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.lay = QVBoxLayout(self)
        top = QHBoxLayout()
        self.add = QPushButton("+ Adicionar receptor na frequência atual")
        self.add.clicked.connect(self.addRequested)
        top.addWidget(self.add)
        hint = QLabel("Ouça até 4 canais da mesma faixa ao mesmo tempo (ex.: torre e solo do aeroporto).")
        hint.setObjectName("hintLabel")
        top.addWidget(hint, 1)
        self.lay.addLayout(top)
        self.grid = QGridLayout()
        for c, h in enumerate(["Ativo", "Frequência", "Modo", "Volume", "Squelch", "Nível", ""]):
            lab = QLabel(f"<b>{h}</b>")
            self.grid.addWidget(lab, 0, c)
        self.grid.setColumnStretch(7, 1)
        self.lay.addLayout(self.grid)
        self.lay.addStretch(1)
        self.rows: list[dict] = []

    def add_row(self, ex):
        r = len(self.rows) + 1
        on = QCheckBox()
        on.setChecked(ex.enabled)
        f = QDoubleSpinBox()
        f.setRange(0.024, 1766)
        f.setDecimals(5)
        f.setSuffix(" MHz")
        f.setValue(ex.freq / 1e6)
        f.setKeyboardTracking(False)
        mode = QComboBox()
        mode.addItems([m for m in MODES if m != "RAW"])
        mode.setCurrentText(ex.rx.mode)
        vol = QSlider(Qt.Horizontal)
        vol.setMaximumWidth(160)
        vol.setRange(0, 100)
        vol.setValue(int(ex.rx.volume * 100))
        sq = QSlider(Qt.Horizontal)
        sq.setMaximumWidth(160)
        sq.setRange(-150, 0)
        sq.setValue(int(ex.rx.squelch.threshold_db))
        level = QLabel("—")
        level.setMinimumWidth(90)
        btns = QHBoxLayout()
        go = QPushButton("Ouvir no principal")
        rm = QPushButton("✕")
        rm.setFixedWidth(28)
        btns.addWidget(go)
        btns.addWidget(rm)
        bw = QWidget()
        bw.setLayout(btns)
        for c, w in enumerate((on, f, mode, vol, sq, level, bw)):
            self.grid.addWidget(w, r, c)
        row = {"ex": ex, "widgets": (on, f, mode, vol, sq, level, bw), "level": level}
        self.rows.append(row)

        def upd(*_):
            ex.enabled = on.isChecked()
            ex.freq = f.value() * 1e6
            if mode.currentText() != ex.rx.mode:
                ex.rx.set_mode(mode.currentText())
            ex.rx.volume = vol.value() / 100
            ex.rx.squelch.threshold_db = float(sq.value())
            self.changed.emit(ex)
        for w, sig in ((on, on.toggled), (f, f.valueChanged), (mode, mode.currentTextChanged),
                       (vol, vol.valueChanged), (sq, sq.valueChanged)):
            sig.connect(upd)
        go.clicked.connect(lambda: self.tuneMainRequested.emit(ex.freq, ex.rx.mode))
        rm.clicked.connect(lambda: self.removeRequested.emit(ex))
        self.add.setEnabled(len(self.rows) < 4)

    def remove_row(self, ex):
        for row in list(self.rows):
            if row["ex"] is ex:
                for w in row["widgets"]:
                    self.grid.removeWidget(w)
                    w.deleteLater()
                self.rows.remove(row)
        # reorganiza as linhas restantes
        for i, row in enumerate(self.rows, 1):
            for c, w in enumerate(row["widgets"]):
                self.grid.addWidget(w, i, c)
        self.add.setEnabled(len(self.rows) < 4)

    def refresh_levels(self):
        for row in self.rows:
            ex = row["ex"]
            if not ex.in_span:
                row["level"].setText("fora da faixa")
            elif not ex.enabled:
                row["level"].setText("desligado")
            else:
                db = ex.rx.signal_db
                row["level"].setText(f"{db:5.0f} dBFS" + (" ●" if ex.rx.squelch.is_open and
                                                          ex.rx.squelch.threshold_db > -150 else ""))


class UpdateController(QObject):
    """OTA no padrão dos programas PT2VHF (Sat Tool): verificação automática, instalação automática
    quando o programa está livre (opção padrão) ou pergunta "Atualizar agora / Depois" (adia 24 h)."""

    RETRY_FAIL_S = 6 * 3600
    SNOOZE_S = 24 * 3600
    BUSY_RETRY_MS = 60_000
    NEW_VERSION_STYLE = "background:#ae6616;color:white;border:1px solid #eda847"
    _checked = Signal(object, str, bool)
    _progress = Signal(int, int)
    _downloaded = Signal(object, str)
    _helper_ack = Signal(str)  # thread-safe handshake result; UI remains responsive
    _probe_finished = Signal(bool, str)  # native probe, no installation

    def __init__(self, window, button: QPushButton):
        super().__init__(window)
        self.win = window
        self.btn = button
        self.kind = updater.install_kind()
        self.available = None
        self._dlg = None
        self._busy_download = False
        self._prompted = ""
        self._silent = False
        self._probe_running = False
        self._retry_armed = False
        self._checked.connect(self._on_checked)
        self._progress.connect(self._on_progress)
        self._downloaded.connect(self._on_downloaded)
        self._helper_ack.connect(self._on_helper_ack)
        self._probe_finished.connect(self._on_probe_finished)
        self.btn.setText("Verificar atualizações")
        self.btn.setToolTip(f"Versão instalada {__version__} · verificar versões em www.pt2vhf.com e atualizar")
        self.btn.clicked.connect(self.on_button)

    # ------------------------------------------------------------ consulta
    def check(self, manual: bool = False):
        if self._busy_download or (self.kind == "source" and not manual):
            return
        # A busca manual funciona sempre; check_updates só liga/desliga a automática.
        if not manual and not self._cfg().get("check_updates", True):
            return
        self._show("Verificando…")

        def run():
            try:
                info = updater.check(self.kind if self.kind != "source" else "installer")
                self._checked.emit(info, "", manual)
            except updater.UpdateError as e:
                self._checked.emit(None, str(e), manual)
        threading.Thread(target=run, daemon=True).start()

    def _show(self, text: str, new: bool = False):
        """Texto do botão de versão: laranja quando há versão nova, verde (estilo padrão) nos demais casos."""
        self.btn.setText(text)
        self.btn.setStyleSheet(self.NEW_VERSION_STYLE if new else "")

    def _failed(self, version: str):
        """Registra a falha: a mesma versão só é tentada sozinha de novo depois de 6 h."""
        self._cfg()["update_failed"] = {"version": version, "at": time.time()}
        self._cfg().save()
        self._show("Atualização automática falhou · clique para tentar", new=True)

    def on_button(self):
        """O clique já é a autorização: baixa e instala sem outra confirmação."""
        if self.available is not None and self.kind == "manual":
            self._open_download_page()
        elif self.available is not None and self.available.file is not None and self.kind != "source":
            self.start(silent=False)
        else:
            self.check(manual=True)

    def _cfg(self):
        return self.win.cfg

    def _on_checked(self, info, err, manual):
        if err:
            self._show("Verificação indisponível")
            if manual:
                QMessageBox.warning(self.win, "Atualizações", err)
            return
        self.available = info
        if info is None:
            self._show("Última versão")
            if manual:
                QMessageBox.information(self.win, "Atualizações",
                                        f"Você já está na versão mais recente ({__version__}).")
            return
        if self.kind in ("source", "manual"):
            self._show(f"Versão {info.version} disponível · atualização manual", new=True)
            self.btn.setToolTip("Linux/macOS ou código-fonte: atualização manual pela plataforma correta.")
            if manual and self.kind == "manual":
                self._open_download_page()
            elif manual:
                QMessageBox.information(self.win, "Atualização manual",
                                        f"Nova versão {info.version} disponível. "
                                        "Esta execução usa código-fonte; atualize pelo gerenciador de versões.")
            return
        if info.file is None:
            # IMPORTANT: never silently launch the browser as an OTA substitute.
            # This is exactly how older releases with a mismatched site manifest
            # appeared to 'update' while performing no download at all.
            reason = info.unavailable_reason or "Nenhum pacote compatível foi selecionado."
            message = (f"A versão {info.version} foi detectada, mas o instalador OTA "
                       f"não pôde ser selecionado.\n\nMotivo: {reason}\n\n"
                       "O aplicativo atual não será fechado nem modificado. "
                       "Para uma versão antiga incompatível, faça uma atualização manual única "
                       "pelo site oficial e tente o OTA nas versões seguintes.")
            self._show(f"Versão {info.version} · OTA indisponível", new=True)
            self.btn.setToolTip(reason)
            if manual:
                QMessageBox.warning(self.win, "Atualização automática indisponível", message)
            return
        self._show(f"Nova versão {info.version} · instalar", new=True)
        if manual:
            self.start(silent=False)
        elif self._cfg().get("auto_update", True):
            self.try_auto()
        else:
            self.maybe_prompt()

    def _open_download_page(self):
        """Linux/macOS: sem instalação automática; abre a página oficial de download."""
        from PySide6.QtCore import QUrl
        from PySide6.QtGui import QDesktopServices
        QDesktopServices.openUrl(QUrl(updater.WEB_URL))

    # ------------------------------------------------------------ automático / pergunta
    def try_auto(self):
        info = self.available
        if info is None or self._busy_download or not self._cfg().get("auto_update", True):
            return
        failed = self._cfg().get("update_failed") or {}
        if failed.get("version") == info.version and time.time() - float(failed.get("at") or 0) < self.RETRY_FAIL_S:
            self._show("Atualização automática falhou · clique para tentar", new=True)
            return
        busy = self.win.operation_busy()
        if busy:
            self._show(f"Nova versão {info.version} · instala ao ficar livre", new=True)
            self.btn.setToolTip("Atualização automática adiada: " + busy)
            if not self._retry_armed:  # uma espera só, mesmo com novas consultas no intervalo
                self._retry_armed = True
                QTimer.singleShot(self.BUSY_RETRY_MS, self._retry_auto)
            return
        self.start(silent=True)

    def _retry_auto(self):
        self._retry_armed = False
        self.try_auto()

    def maybe_prompt(self):
        info = self.available
        if info is None or self._busy_download or self._prompted == info.version:
            return
        snooze = self._cfg().get("update_prompt_snooze") or {}
        if snooze.get("version") == info.version and time.time() - float(snooze.get("at") or 0) < self.SNOOZE_S:
            return
        from PySide6.QtWidgets import QApplication
        if QApplication.activeModalWidget() is not None:
            QTimer.singleShot(5000, self.maybe_prompt)
            return
        self._prompted = info.version
        box = QMessageBox(self.win)
        box.setIcon(QMessageBox.Question)
        box.setWindowTitle("Nova versão disponível")
        box.setText(f"PT2VHF SDR Tool {info.version} está disponível (instalada: {__version__}).\n\n"
                    "Deseja atualizar agora?")
        now = box.addButton("Atualizar agora", QMessageBox.AcceptRole)
        box.addButton("Depois", QMessageBox.RejectRole)
        box.exec()
        if box.clickedButton() is now:
            self.start(silent=False)
        else:
            self._cfg()["update_prompt_snooze"] = {"version": info.version, "at": time.time()}
            self._cfg().save()

    # ------------------------------------------------------------ download e instalação
    def start(self, silent: bool):
        info = self.available
        if info is None or info.file is None or self._busy_download:
            return
        self._busy_download, self._silent = True, silent
        if not silent:
            self._dlg = QProgressDialog("Baixando e verificando atualização de www.pt2vhf.com…", None, 0, 100, self.win)
            self._dlg.setWindowModality(Qt.WindowModal)
            self._dlg.setMinimumDuration(0)
            self._dlg.show()
        self.btn.setText("Atualização em andamento…")

        def run():
            try:
                p = updater.download(info, progress=lambda a, b: self._progress.emit(a, b))
                self._downloaded.emit(p, "")
            except updater.UpdateError as e:
                self._downloaded.emit(None, str(e))
        threading.Thread(target=run, daemon=True).start()

    def _on_progress(self, got, total):
        pct = min(99, int(got * 100 / max(total, 1)))
        if self._dlg:
            self._dlg.setValue(pct)
        if self.available is not None:
            self.btn.setText(f"Atualizando para {self.available.version}… {pct}%")

    def _on_downloaded(self, path, err):
        if self._dlg:
            self._dlg.close()
            self._dlg = None
        if err:
            self._busy_download = False
            self._failed(self.available.version)
            if not self._silent:
                QMessageBox.warning(self.win, "Atualização", err)
            return
        self.btn.setText("Instalador baixado · iniciando auxiliar OTA…")
        # PowerShell may require several seconds for Defender to scan it.
        # Never block the Qt event loop while waiting for the helper ACK.
        version = self.available.version

        def start_helper():
            try:
                updater.apply(path, self.kind, version)
            except (updater.UpdateError, OSError) as exc:
                self._helper_ack.emit(str(exc))
            else:
                self._helper_ack.emit("")

        threading.Thread(target=start_helper, name="sdr-ota-helper", daemon=True).start()

    def _on_helper_ack(self, error: str):
        if error:
            self._busy_download = False
            self._failed(self.available.version if self.available else "")
            QMessageBox.critical(self.win, "Atualização não aplicada", error)
            return
        # This Qt slot only executes after PowerShell wrote READY to the
        # unique acknowledgement file; never close on mere Popen success.
        updater.mark_update_pending(self.available.version if self.available else "")
        self.win.quit_for_update()

    def selftest_ota(self):
        """Só para o CI: aplica o Setup de PT2VHF_SELFTEST_OTA pelo mesmo caminho do OTA.

        As variáveis saem do ambiente antes, para o programa reaberto não repetir o teste.
        """
        from pathlib import Path
        package = os.environ.pop("PT2VHF_SELFTEST_OTA", "")
        version = os.environ.pop("PT2VHF_SELFTEST_OTA_VERSION", __version__)
        os.environ.pop("PT2VHF_SELFTEST_OTA_DELAY_MS", None)
        if not package:
            return
        self.available = updater.UpdateInfo(version, "", "", updater.WEB_URL, {})
        self._on_downloaded(Path(package), "")

    def probe_helper(self):
        """Native, no-install OTA health check; never closes the SDR UI.

        The real bundled helper runs with -ProbeOnly and a throwaway EXE
        placeholder in TEMP. This checks Windows PowerShell and file access,
        not a future full update between versions.
        """
        if self._probe_running:
            return
        if self.kind not in ("installer", "portable"):
            QMessageBox.information(
                self.win, "Diagnóstico OTA",
                "O teste do auxiliar OTA é disponibilizado somente nos executáveis Windows.")
            return
        self._probe_running = True
        self.win.statusBar().showMessage("Testando auxiliar OTA sem instalar arquivos…", 20000)

        def run():
            from pathlib import Path
            import tempfile
            try:
                with tempfile.TemporaryDirectory(prefix="pt2vhf_ota_ui_probe_") as root:
                    pkg = Path(root) / "probe-package.exe"
                    pkg.write_bytes(b"OTA readiness probe - do not execute")
                    updater.apply(pkg, self.kind, "diagnostic", probe_only=True)
            except Exception as exc:
                self._probe_finished.emit(False, str(exc))
            else:
                self._probe_finished.emit(True, "PowerShell confirmou READY e encerrou normalmente.")

        threading.Thread(target=run, daemon=True, name="sdr-ota-ui-probe").start()

    def _on_probe_finished(self, success: bool, detail: str):
        from pathlib import Path
        import tempfile
        self._probe_running = False
        log = str(Path(tempfile.gettempdir()) / updater.HELPER_OUTPUT)
        message = (
            detail
            + "\n\nDiagnóstico: " + log
            + "\n\nEste teste não instala versões nem comprova uma atualização OTA completa."
        )
        self.win.statusBar().showMessage(
            "Diagnóstico OTA: " + ("PowerShell iniciado" if success else "falha"), 15000)
        if success:
            QMessageBox.information(self.win, "Auxiliar OTA: teste aprovado", message)
        else:
            QMessageBox.warning(self.win, "Auxiliar OTA: falha", message)

    # ------------------------------------------------------------ resultado da anterior
    def show_last_result(self):
        res = updater.read_update_result()
        pending = updater.check_pending_update()
        if not res:
            if pending:  # o atualizador foi aberto, mas não deixou resultado
                target, lines = pending
                self._failed(target)
                tail = "\n".join(lines) or "-"
                QMessageBox.warning(self.win, "Atualização não concluída",
                                    f"A atualização para a versão {target} não terminou e o programa continua na "
                                    f"versão {__version__}.\n\nÚltimas linhas do atualizador:\n{tail}")
            return
        status, version, detail = res
        if status == "ok":
            QMessageBox.information(self.win, "Atualização concluída",
                                    f"PT2VHF SDR Tool atualizado para a versão {version or __version__}.")
        else:
            from html import escape
            self._failed(version)
            box = QMessageBox(QMessageBox.Warning, "Atualização não concluída",
                              f"A atualização não terminou: {escape(detail)}<br><br>Baixe a versão nova em "
                              f"<a href='{updater.WEB_URL}'>www.pt2vhf.com/sdr</a> "
                              "ou tente de novo pelo botão de versão.", parent=self.win)
            box.setTextFormat(Qt.RichText)
            box.setTextInteractionFlags(Qt.TextBrowserInteraction)
            box.exec()


def show_welcome(parent, on_close=None):
    """Display PT2VHF banner splash (same as Sat Tool) keeping the startup policy."""
    from .welcome import show_welcome as show_splash
    return show_splash(parent, on_close=on_close)

