"""Tradução completa da interface nos 7 idiomas (revisão após o vídeo da v1.0.14)."""
import re

import pytest

LANGS = ("en", "es", "fr", "de", "it", "zh")


def test_catalog_shape_and_placeholders():
    from pt2vhf.i18n import LANGUAGES, WORDS
    assert [code for code, *_ in LANGUAGES] == ["pt", *LANGS]
    for key, values in WORDS.items():
        assert len(values) == 6, key
        assert all(isinstance(v, str) and v for v in values), key
        holes = key.count("{}")
        for v in values:
            assert len(re.findall(r"\{\d?\}", v)) == holes, (key, v)


def test_runtime_phrases_and_fallback():
    from pt2vhf.i18n import translate
    assert translate("Nova versão {} · atualizar".replace("{}", "1.0.15"), "en") == "New version 1.0.15 · update"
    assert translate("Aba Memórias / Varredura", "de") == "Registerkarte Speicher / Suchlauf"
    assert translate("Aviação (VHF)  (108–137 MHz)", "fr") == "Aviation (VHF)  (108–137 MHz)"
    assert translate("{} canais da região '{}' carregados.".format(12, "Porto Alegre"), "zh") == "已加载地区“Porto Alegre”的 12 个信道。"
    assert translate("texto que não existe", "it") == "texto que não existe"
    assert translate("Receptor", "pt") == "Receptor"


def _visible_texts(w):
    from PySide6.QtWidgets import QAbstractButton, QComboBox, QGroupBox, QLabel, QTabWidget
    from pt2vhf import i18n
    for x in w.findChildren(QLabel):
        if not x.property("_i18n_skip"):
            yield x.text()
    for x in w.findChildren(QAbstractButton):
        yield x.text()
    for x in w.findChildren(QGroupBox):
        yield x.title()
    for x in w.findChildren(QTabWidget):
        yield from (x.tabText(i) for i in range(x.count()))
    for x in w.findChildren(QComboBox):
        if not x.isEditable():
            yield from (i18n._ORIG["QComboBox.itemText"](x, i) for i in range(x.count()))


@pytest.mark.parametrize("code", LANGS)
def test_main_window_has_no_portuguese_left(code, monkeypatch, tmp_path, qt_lifecycle):
    from pt2vhf.i18n import WORDS, LANG_INDEX
    from pt2vhf.ui.main_window import MainWindow
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    w = MainWindow()
    try:
        w.language_combo.setCurrentIndex(w.language_combo.findData(code))
        leftovers = {t for t in _visible_texts(w)
                     if t in WORDS and WORDS[t][LANG_INDEX[code] - 1] != t}
        assert not leftovers, sorted(leftovers)[:20]
        w.language_combo.setCurrentIndex(w.language_combo.findData("pt"))
        assert w.tabs.tabText(0) == "Receptor"
    finally:
        w.close()


def test_dynamic_texts_and_logic_keep_portuguese(monkeypatch, tmp_path, qt_lifecycle):
    from pt2vhf.i18n import source_text
    from pt2vhf.ui.main_window import MainWindow
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    w = MainWindow()
    try:
        w.language_combo.setCurrentIndex(w.language_combo.findData("en"))
        # texto trocado depois que o idioma já está aplicado
        w._sync_sidebar_button(False)
        assert w.sidebar_btn.text() == "▶ Show panel"
        w._sync_sidebar_button(True)
        assert w.sidebar_btn.text() == "◀ Hide panel"
        w.statusBar().showMessage("Ligue o receptor primeiro.")
        assert w.statusBar().currentMessage() == "Turn on the receiver first."
        # combos exibem inglês, mas a lógica continua lendo o português
        assert w.rx_panel.source.currentText() in ("RTL-SDR", "Simulador", "rtl_tcp", "SoapySDR",
                                                   "Arquivo IQ", "Áudio do computador",
                                                   "Rádio físico (CAT + áudio)", "SDRplay / MSi-SDR (RSP)")
        w.rx_panel.source.setCurrentText("Simulador")
        assert w.rx_panel.source.currentText() == "Simulador"
        assert w.rx_panel.source.itemData(w.rx_panel.source.currentIndex(), 0x0100 + 0x5054) == "Simulador"
        w.level_combo.setCurrentText("Essencial")
        assert w.cfg["ui_level"] == "Essencial"
        assert any(source_text(a) == "Essencial" and a.isChecked() for a in w._level_actions)
        w.level_combo.setCurrentText("Avançado")
        assert w.cfg["ui_level"] == "Avançado"
        # de volta ao português, inclusive o texto alterado em inglês
        w.language_combo.setCurrentIndex(w.language_combo.findData("pt"))
        assert w.sidebar_btn.text() == "◀ Ocultar painel"
        assert w.rx_panel.source.currentText() == "Simulador"
    finally:
        w.close()


def test_dialog_translated_on_show(monkeypatch, tmp_path, qt_lifecycle):
    from PySide6.QtWidgets import QApplication, QLabel, QMessageBox
    from pt2vhf import i18n
    i18n.install()
    i18n.set_language("es")
    try:
        box = QMessageBox(QMessageBox.Information, "Atualizações", "Ligue o receptor antes de varrer.")
        box.show()
        QApplication.processEvents()
        assert box.windowTitle() == "Actualizaciones"
        assert "Encienda el receptor antes de barrer." in [l.text() for l in box.findChildren(QLabel)]
        box.close()
    finally:
        i18n.set_language("pt")
