"""Decisões do mantenedor (28/11/2026): órfãos removidos, check_updates e marcadores de fechamento."""
from __future__ import annotations

import importlib
import io

import pytest

from pt2vhf import crash_diagnostics as diag
from pt2vhf import updater


@pytest.mark.parametrize("module", ["pt2vhf.aprs_igate", "pt2vhf.ui.igate_panel",
                                    "pt2vhf.ui.satellite_panel"])
def test_orphan_modules_removed(module):
    with pytest.raises(ModuleNotFoundError):
        importlib.import_module(module)


def test_traffic_feeds_panel_removed_and_orbital_library_kept():
    from pt2vhf.ui import traffic_panel
    assert not hasattr(traffic_panel, "TrafficFeedsPanel")
    assert hasattr(traffic_panel, "SourceTab")
    from pt2vhf.satellites import parse_tles  # biblioteca orbital preservada
    assert callable(parse_tles)


def test_update_keys_have_defaults():
    from pt2vhf.config import DEFAULTS
    assert DEFAULTS["check_updates"] is True
    assert DEFAULTS["auto_update"] is True


def _controller(monkeypatch, cfg):
    from PySide6.QtWidgets import QPushButton, QWidget
    from pt2vhf.ui import assist_panels
    parent = QWidget()
    parent.cfg = cfg
    controller = assist_panels.UpdateController(parent, QPushButton(parent))
    controller.kind = "installer"
    calls = []
    monkeypatch.setattr(updater, "check", lambda kind: calls.append(kind) or None)

    class SyncThread:
        def __init__(self, target, daemon=None):
            self.target = target

        def start(self):
            self.target()
    monkeypatch.setattr(assist_panels.threading, "Thread", SyncThread)
    monkeypatch.setattr(controller, "_on_checked", lambda *a: None)
    return parent, controller, calls


def test_check_updates_false_disables_only_automatic_check(qt_lifecycle, monkeypatch):
    parent, controller, calls = _controller(monkeypatch, {"check_updates": False})
    try:
        controller.check(manual=False)
        assert calls == []
        controller.check(manual=True)  # "Verificar agora" funciona sempre
        assert calls == ["installer"]
    finally:
        parent.close()


def test_check_updates_true_keeps_automatic_check(qt_lifecycle, monkeypatch):
    parent, controller, calls = _controller(monkeypatch, {})
    try:
        controller.check(manual=False)
        assert calls == ["installer"]
    finally:
        parent.close()


def test_settings_exposes_check_updates(qt_lifecycle):
    from pt2vhf.ui.lcd import THEMES
    from pt2vhf.ui.main_window import LEVELS
    from pt2vhf.ui.settings_panel import SettingsPanel
    emitted = []
    panel = SettingsPanel({"check_updates": True}, LEVELS, list(THEMES))
    try:
        panel.changed.connect(lambda k, v: emitted.append((k, v)))
        assert panel.check_updates.isChecked()
        panel.check_updates.setChecked(False)
        assert ("check_updates", False) in emitted
    finally:
        panel.close()


def _window(monkeypatch, tmp_path):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    from pt2vhf.ui.main_window import MainWindow
    return MainWindow()


def test_close_event_writes_all_phases(qt_lifecycle, monkeypatch, tmp_path):
    out = io.StringIO()
    monkeypatch.setattr(diag, "_handle", out)
    w = _window(monkeypatch, tmp_path)
    w.close()
    data = out.getvalue()
    stages = [line.split("stage=")[1].split()[0] for line in data.splitlines() if "WINDOW-CLOSE" in line]
    assert stages == ["begin", "engine-stopped", "audio-stopped", "end"]
    assert "ota=1" not in data
    assert "UPDATE-EXIT" not in data


def test_quit_for_update_marks_ota_exit(qt_lifecycle, monkeypatch, tmp_path):
    import threading
    from PySide6.QtWidgets import QApplication
    out = io.StringIO()
    monkeypatch.setattr(diag, "_handle", out)

    class NoTimer:
        def __init__(self, *a, **k):
            self.daemon = False

        def start(self):
            pass
    monkeypatch.setattr(threading, "Timer", NoTimer)  # nunca chamar os._exit no teste
    monkeypatch.setattr(QApplication, "quit", staticmethod(lambda: None))
    w = _window(monkeypatch, tmp_path)
    w.quit_for_update()
    data = out.getvalue()
    assert data.index("UPDATE-EXIT") < data.index("WINDOW-CLOSE stage=begin ota=1")
    assert "WINDOW-CLOSE stage=end ota=1" in data
