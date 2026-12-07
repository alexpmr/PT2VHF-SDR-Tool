"""v1.0.13: blocos do painel lateral encolhíveis e coração vermelho do "Apoie o projeto"."""
import pytest


@pytest.fixture
def window(monkeypatch, tmp_path, qt_lifecycle):
    from PySide6.QtWidgets import QApplication
    from pt2vhf.ui import main_window as mw
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    win = mw.MainWindow()
    yield win
    win.close()
    win.deleteLater()
    QApplication.processEvents()


SIDE_BLOCKS = ("Volume / Squelch", "AGC / Ruído", "Equalizador", "Saída / Gravação", "Voltar no tempo")


def _groups(win):
    from PySide6.QtWidgets import QGroupBox
    return {g.property("collapsible_key"): g for g in win.audio_panel.findChildren(QGroupBox)}


def test_every_side_panel_block_is_collapsible(window):
    groups = _groups(window)
    for title in SIDE_BLOCKS:
        assert title in groups, title
    assert len(window.side_collapsers) == len(groups)
    for g in groups.values():
        assert g._collapser.button.parent() is g


def test_collapse_hides_body_and_restores_child_visibility(window):
    from PySide6.QtCore import QPoint, Qt
    from PySide6.QtTest import QTest
    window.show()
    ap = window.audio_panel
    g = _groups(window)["Volume / Squelch"]
    c = g._collapser
    assert ap.volume.isVisibleTo(window) and not c.is_collapsed()
    ap.sq_label.setVisible(False)                       # estado próprio de um controle deve sobreviver
    c.button.click()
    assert c.is_collapsed() and not ap.volume.isVisibleTo(window)
    assert g.sizeHint().height() < 60 and c.button.text() == "▸"
    QTest.mouseClick(g, Qt.LeftButton, pos=QPoint(30, 5))  # clique no título expande
    assert not c.is_collapsed() and ap.volume.isVisibleTo(window)
    assert not ap.sq_label.isVisibleTo(window) and c.button.text() == "▾"
    QTest.mouseClick(g, Qt.LeftButton, pos=QPoint(30, g.height() - 5))  # clique no conteúdo não encolhe
    assert not c.is_collapsed()


def test_collapsed_state_is_saved_and_restored(monkeypatch, tmp_path, qt_lifecycle):
    from PySide6.QtWidgets import QApplication
    from pt2vhf.ui import main_window as mw
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    win = mw.MainWindow()
    _groups(win)["Equalizador"]._collapser.toggle()
    _groups(win)["Voltar no tempo"]._collapser.toggle()
    assert sorted(win.cfg["collapsed_panels"]) == ["Equalizador", "Voltar no tempo"]
    win.close(); win.deleteLater(); QApplication.processEvents()
    win2 = mw.MainWindow()
    groups = _groups(win2)
    assert groups["Equalizador"]._collapser.is_collapsed()
    assert groups["Voltar no tempo"]._collapser.is_collapsed()
    assert not groups["Volume / Squelch"]._collapser.is_collapsed()
    win2.close(); win2.deleteLater(); QApplication.processEvents()


def test_interface_level_and_translation_still_find_blocks(window):
    groups = _groups(window)
    from pt2vhf.i18n import apply_language
    apply_language(window, "en")
    assert groups["Saída / Gravação"].title() != ""            # título continua no QGroupBox
    apply_language(window, "pt")
    assert groups["Saída / Gravação"].title() == "Saída / Gravação"


def test_support_heart_is_red(window):
    from PySide6.QtGui import QColor
    from pt2vhf.ui.heart import HEART_RED
    assert "♥" not in window.support_btn.text()
    img = window.support_btn.icon().pixmap(32, 32).toImage()
    px = [QColor.fromRgba(img.pixel(x, y)) for x in range(32) for y in range(32)]
    reds = [c for c in px if c.alpha() == 255]
    assert reds, "ícone vazio"
    assert all(c.red() > 180 and c.green() < 90 and c.blue() < 140 for c in reds)
    assert QColor(HEART_RED).red() > 200 and QColor(HEART_RED).green() < 80
