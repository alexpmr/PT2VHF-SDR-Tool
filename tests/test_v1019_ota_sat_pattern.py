"""v1.0.19: atualização no padrão do SAT Tool (pendência, resultado, instância única, instalador e CI)."""
import json
import time
import uuid
from pathlib import Path

import pytest

from pt2vhf import updater

ROOT = Path(__file__).resolve().parents[1]


def _read(rel):
    return (ROOT / rel).read_text(encoding="utf-8")


class Cfg(dict):
    def save(self):
        self["saved"] = True


@pytest.fixture
def controller(qt_lifecycle, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QPushButton, QWidget
    from pt2vhf.ui.assist_panels import UpdateController
    monkeypatch.setattr(updater.tempfile, "gettempdir", lambda: str(tmp_path))
    parent = QWidget()
    parent.cfg = Cfg()
    parent.operation_busy = lambda: ""
    c = UpdateController(parent, QPushButton(parent))
    c.kind = "installer"
    c.started = []
    monkeypatch.setattr(c, "start", lambda silent: c.started.append(silent))
    yield c
    parent.close()


def _info(version="9.9.9"):
    return updater.UpdateInfo(version, "", "", "", {"name": "x"})


# ---------------------------------------------------------------- pendência e resultado
def test_pending_without_result_returns_the_last_lines_once(tmp_path):
    updater.mark_update_pending("9.9.9", tmp_path)
    (tmp_path / updater.HELPER_LOG).write_text("\n".join(f"linha {i}" for i in range(20)), encoding="utf-8")
    assert updater.check_pending_update("1.0.0", tmp_path) == ("9.9.9", [f"linha {i}" for i in range(12, 20)])
    assert updater.check_pending_update("1.0.0", tmp_path) is None


@pytest.mark.parametrize("text", [
    json.dumps({"version": "1.0.0", "at": time.time()}),             # já está na versão nova
    json.dumps({"version": "9.9.9", "at": time.time() - 3 * 86400}),  # antiga demais
    "[]", "{", '{"version": "9.9.9", "at": "x"}',
])
def test_pending_is_silent_when_irrelevant_or_corrupt(tmp_path, text):
    (tmp_path / updater.PENDING_FILE).write_text(text, encoding="utf-8")
    assert updater.check_pending_update("1.0.0", tmp_path) is None


def test_failed_result_shows_reason_and_blocks_the_automatic_loop(controller, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QMessageBox
    shown = []
    monkeypatch.setattr(QMessageBox, "exec", lambda box: shown.append(box.text()))
    (tmp_path / updater.RESULT_FILE).write_text("erro\n9.9.9\ncodigo 5 <x>\n", encoding="utf-8-sig")
    controller.show_last_result()
    assert "codigo 5 &lt;x&gt;" in shown[0] and "https://www.pt2vhf.com/sdr" in shown[0]
    controller._on_checked(_info(), "", False)      # a consulta de 12 s encontra a mesma versão
    assert controller.started == [] and "falhou" in controller.btn.text()
    controller._cfg()["update_failed"]["at"] -= controller.RETRY_FAIL_S + 1
    controller.try_auto()
    assert controller.started == [True]


def test_pending_without_result_warns_with_the_helper_log(controller, monkeypatch, tmp_path):
    from PySide6.QtWidgets import QMessageBox
    shown = []
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: shown.append(a[-1]))
    updater.mark_update_pending("9.9.9")
    (tmp_path / updater.HELPER_LOG).write_text("inicio: x\n", encoding="utf-8")
    controller.show_last_result()
    assert "9.9.9" in shown[0] and "inicio: x" in shown[0]


# ---------------------------------------------------------------- botão e modo automático
def test_button_states(controller):
    controller._on_checked(None, "", False)
    assert controller.btn.text() == "Última versão" and not controller.btn.styleSheet()
    controller._cfg()["auto_update"] = False
    controller._prompted = "9.9.9"
    controller._on_checked(_info(), "", False)
    assert controller.btn.text() == "Nova versão 9.9.9 · instalar" and "#ae6616" in controller.btn.styleSheet()
    controller._on_progress(42, 100)
    assert controller.btn.text() == "Atualizando para 9.9.9… 42%"
    controller.on_button()                           # o clique é a autorização
    assert controller.started == [False]


def test_busy_postpones_with_a_single_retry_timer(controller, monkeypatch):
    from pt2vhf.ui import assist_panels
    timers = []
    monkeypatch.setattr(assist_panels.QTimer, "singleShot", lambda ms, fn: timers.append((ms, fn)))
    controller.win.operation_busy = lambda: "gravação em andamento"
    controller._on_checked(_info(), "", False)
    controller._on_checked(_info(), "", False)
    assert [ms for ms, _ in timers] == [60_000] and controller.started == []
    controller.win.operation_busy = lambda: ""
    timers[0][1]()
    assert controller.started == [True]


def test_decoder_in_use_is_a_critical_operation(monkeypatch, tmp_path, qt_lifecycle):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    from pt2vhf.ui.main_window import MainWindow
    w = MainWindow()
    try:
        assert w.operation_busy() == ""
        w.live_worker = object()
        assert w.operation_busy() == "decodificador em uso"
        w.live_worker = None
        assert w._update_timer.interval() == 15 * 60_000
        w._setting_changed("version_check_minutes", 30)
        assert w._update_timer.interval() == 30 * 60_000
    finally:
        w.close()


def test_selftest_variables_do_not_reach_the_reopened_program(controller, monkeypatch, tmp_path):
    import os
    seen = []
    monkeypatch.setattr(controller, "_on_downloaded", lambda path, err: seen.append((path, err)))
    for k, v in (("", "x.exe"), ("_VERSION", "9.9.9"), ("_DELAY_MS", "1")):
        monkeypatch.setenv("PT2VHF_SELFTEST_OTA" + k, v)
    controller.selftest_ota()
    assert seen == [(Path("x.exe"), "")] and controller.available.version == "9.9.9"
    assert not [k for k in os.environ if k.startswith("PT2VHF_SELFTEST_OTA")]


# ---------------------------------------------------------------- portátil e instância única
def test_portable_is_renamed_to_the_new_version(tmp_path):
    old = tmp_path / "PT2VHF-SDR-Tool-v1.0.18-Win11-x64-Portable.exe"
    old.write_bytes(b"MZ")
    new = updater.rename_portable_to_version("1.0.19", old)
    assert new.name == "PT2VHF-SDR-Tool-v1.0.19-Win11-x64-Portable.exe" and new.exists() and not old.exists()
    assert updater.rename_portable_to_version("1.0.19", new) is None
    fixed = tmp_path / "PT2VHF-SDR-Tool-Portable.exe"
    fixed.write_bytes(b"MZ")
    assert updater.rename_portable_to_version("1.0.19", fixed) is None


def test_second_copy_activates_the_first(qt_lifecycle, monkeypatch):
    import threading
    from pt2vhf import single_instance as si
    first = si.SingleInstance("PT2VHF_SDR_Test_" + uuid.uuid4().hex[:8])
    assert first.acquire()
    calls, result = [], []
    first.on_activate = lambda: calls.append(1)
    t = threading.Thread(target=lambda: result.append(si.notify_running(first.name, 3000)))
    t.start()
    end = time.monotonic() + 5
    while t.is_alive() and time.monotonic() < end:
        qt_lifecycle.processEvents()
        time.sleep(0.01)
    t.join(1)
    assert result == [True] and calls == [1]
    first.release()
    assert not si.notify_running(first.name, 200)


# ---------------------------------------------------------------- atualizador externo e instalador
def test_helper_is_ascii_and_allows_only_one_updater():
    ps1 = _read("scripts/apply-update.ps1")
    assert ps1.isascii()                              # PowerShell 5.1 lê script sem BOM como ANSI
    gate = ps1.index("Mutex($false, 'PT2VHF_SDR_Tool_Updater')")
    assert gate < ps1.index("Get-AppChildren $WaitPid")
    assert "outro atualizador ja esta rodando" in ps1
    assert "'/OTA'" in ps1 and '/MERGETASKS="!rtlsdr"' in ps1
    assert not any("-Wait" in l.split() for l in ps1.splitlines() if "Start-Process" in l)
    assert "Sat-Tool" not in ps1 and "Sat_Tool" not in ps1


def test_installer_closes_other_copies_only_during_ota():
    iss = _read("packaging/installer.iss")
    assert "AppMutex=PT2VHF_SDR_Tool_Running" in iss
    init = iss.split("function InitializeSetup(): Boolean;", 1)[1]
    assert "if not (IsOta or IsLegacyOta) then" in init
    assert init.index("CloseOtherCopies(False)") < init.index("CloseOtherCopies(True)")
    assert "-notlike ''*Setup*''" in iss and "''PT2VHF-SDR-Tool*''" in iss
    assert iss.count("not WizardSilent and not IsOta") == 2
    assert "Flags: nowait runasoriginaluser; Check: IsOta" in iss


def test_qtnetwork_is_packaged_for_the_single_instance_channel():
    for spec in ("pt2vhf.spec", "packaging/pt2vhf_unix.spec"):
        assert '"PySide6.QtNetwork"' not in _read(spec)


def test_ci_runs_the_three_ota_scenarios():
    wf = _read(".github/workflows/build.yml")
    for name in ("Simular o OTA", "OTA com o programa real instalado",
                 "OTA com outra cópia aberta e dois atualizadores ao mesmo tempo",
                 "Atualizador da v1.0.18 instala o Setup novo"):
        assert name in wf
