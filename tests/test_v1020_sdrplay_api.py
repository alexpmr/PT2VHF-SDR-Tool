"""RSP pela API oficial da SDRplay, contra uma biblioteca falsa em C (sem hardware)."""
import ctypes
import shutil
import subprocess
import sys
import time
from pathlib import Path

import numpy as np
import pytest

from pt2vhf.sources import mirics, sdrplay_api as api
from pt2vhf.sources.base import SourceError

OPENED, LOCKED, SELECTED, STREAMING, UPDATES, ACKS, REASON = range(7)
FS, PPM, BW, IF, RF, GRDB, LNA, DEC_ON, DEC, AGC, SETPOINT, LO, MINGR = range(13)


@pytest.fixture(scope="session")
def fake_path(tmp_path_factory):
    cc = shutil.which("cc") or shutil.which("gcc")
    if sys.platform == "win32" or not cc:
        pytest.skip("sem compilador C para a biblioteca falsa")
    out = tmp_path_factory.mktemp("sdrplay") / "libsdrplay_api.so.3"
    subprocess.run([cc, "-shared", "-fPIC", "-O1", "-o", str(out),
                    str(Path(__file__).with_name("sdrplay_fake.c")), "-lm", "-lpthread"], check=True)
    return str(out)


@pytest.fixture
def fake(fake_path, monkeypatch):
    monkeypatch.setattr(api, "library_paths", lambda: [fake_path])
    monkeypatch.setattr(api, "_api", api._Api())
    monkeypatch.setattr(api, "_worker", None)
    lib = ctypes.CDLL(fake_path)
    lib.fake_param.restype, lib.fake_offset.restype = ctypes.c_double, ctypes.c_size_t

    def setup(hw=255, ndev=1, open_err=0, version=3.15, hang_ms=0, duo_mode=15):
        lib.fake_setup(hw, ndev, open_err, ctypes.c_float(version), hang_ms, duo_mode)
        return lib
    lib.setup = setup
    setup()
    yield lib
    setup()


def test_structures_match_the_c_layout(fake):
    D, P, R, T, K = api.Device, api.DevParams, api.RxChannel, api.TunerParams, api.ControlParams
    assert [fake.fake_offset(i) for i in range(9)] == [
        ctypes.sizeof(D), D.dev.offset, P.samplesPerPkt.offset, ctypes.sizeof(T), ctypes.sizeof(K),
        R.ctrl.offset, K.agc.offset, T.rfFreq.offset, P.mode.offset]


def test_receives_the_tone_at_the_requested_rate(fake):
    src = api.SdrplaySource(240_000, 145.6e6, "PRIMEIRO", None, 3)
    try:
        assert (fake.fake_param(FS), fake.fake_param(DEC), fake.fake_param(DEC_ON)) == (3.84e6, 16, 1)
        assert (fake.fake_param(BW), fake.fake_param(IF), fake.fake_param(RF)) == (200, 0, 145.6e6)
        assert (fake.fake_param(PPM), fake.fake_param(AGC), fake.fake_param(SETPOINT)) == (3, 2, -30)
        assert (fake.fake_param(LO), fake.fake_param(MINGR)) == (1, 20)  # padrões da API intactos
        src.start()
        blocks = [src.read(5) for _ in range(3)]
        iq = np.concatenate(blocks)
        assert iq.dtype == np.complex64 and len(blocks[0]) == src.block_size
        peak = np.argmax(np.abs(np.fft.fft(iq * np.hanning(len(iq)))))
        assert abs(np.fft.fftfreq(len(iq), 1 / 240_000)[peak] - 100e3) < 20  # I e Q na ordem certa
        assert abs(np.abs(iq).mean() - 0.5) < 0.01
        assert np.abs(np.diff(np.unwrap(np.angle(iq))) - 2 * np.pi * 100 / 240).max() < 0.01  # sem emendas
    finally:
        src.close()
    assert [fake.fake_state(i) for i in (OPENED, LOCKED, SELECTED, STREAMING)] == [0, 0, 0, 0]


def test_every_rate_of_the_app_fits_the_converter():
    from pt2vhf.dsp.receiver import SAMPLE_RATES
    for rate in SAMPLE_RATES:
        adc, factor = api.plan_rate(rate)
        assert 2e6 <= adc <= 10e6 and adc / factor == rate and factor in (1, 2, 4, 8, 16, 32)
        assert api.plan_bandwidth(rate) * 1000 <= rate


def test_gain_control_only_increases():
    for hw, lna in ((1, (0, 24, 19, 43)), (255, (0, 6, 12, 18)), (2, (0, 10, 15, 21)), (4, (0, 3, 6, 9))):
        total = []
        for db in range(0, 51):
            red, state = api.plan_gain(db, hw)
            assert 20 <= red <= 59 and 0 <= state <= 3
            total.append(red + lna[state])
        assert total == sorted(total, reverse=True), hw


def test_tuning_gain_and_ppm_reach_the_receiver(fake):
    src = api.SdrplaySource(2_400_000, 100e6)
    try:
        src.set_center_freq(7.1e6)
        assert fake.fake_param(RF) == 7.1e6 and fake.fake_state(REASON) == api.UPD_FREQ
        src.set_gain(50)
        assert (fake.fake_param(GRDB), fake.fake_param(LNA), fake.fake_param(AGC)) == (20, 0, 0)
        src.set_gain(None)
        assert fake.fake_param(AGC) == 2
        src.set_ppm(-4)
        assert fake.fake_param(PPM) == -4
        fake.fake_refuse(2)  # ajuste anterior em curso: tenta de novo
        src.set_center_freq(14.2e6)
        assert src.center_freq == 14.2e6
        fake.fake_refuse(99)
        with pytest.raises(SourceError, match="recusada"):
            src.set_center_freq(21e6)
        assert src.center_freq == 14.2e6 and fake.fake_param(RF) == 14.2e6
        fake.fake_refuse(0)
        with pytest.raises(SourceError):
            src.set_center_freq(2.4e9)
    finally:
        src.close()
    src.set_gain(10)  # depois de fechar não chama mais a API
    src.close()


def test_overload_is_acknowledged_and_unplugging_is_reported(fake):
    src = api.SdrplaySource(2_400_000, 100e6)
    try:
        src.start()
        assert src.read(5) is not None
        fake.fake_event(api.EV_OVERLOAD)
        assert fake.fake_state(ACKS) == 1
        fake.fake_event(api.EV_REMOVED)
        assert not src._running and "desconectado" in src.pop_messages()[0]
    finally:
        src.close()


def test_engine_shows_why_the_receiver_stopped(fake):
    from pt2vhf.engine import Engine
    eng = Engine()
    eng.start(api.SdrplaySource(2_400_000, 100e6))
    fake.fake_event(api.EV_REMOVED)
    got, end = [], time.time() + 5
    while time.time() < end and not any("desconectado" in str(x) for x in got):
        time.sleep(0.05)
        while not eng.events.empty():
            got.append(eng.events.get())
    eng.stop()
    assert any(x[0] == "source_msg" and "desconectado" in x[1] for x in got)


def test_chooses_by_serial_and_rspduo_uses_one_tuner(fake):
    fake.setup(ndev=2)
    src = api.SdrplaySource(2_400_000, 100e6, "SEGUNDO")
    assert fake.fake_state(SELECTED) == 2
    assert api.probe().devices == [("SEGUNDO", "RSP1A")]  # buscar com o RSP ligado não derruba a recepção
    assert fake.fake_state(OPENED) == 1
    src.close()
    fake.setup(hw=3, duo_mode=7)
    src = api.SdrplaySource(2_400_000, 100e6)  # a biblioteca falsa recusa outro modo ou sintonizador
    assert src.tuner == "RSPduo"
    src.close()
    fake.setup(hw=3, duo_mode=8)  # só o modo escravo livre
    with pytest.raises(api.SdrplayError) as e:
        api.SdrplaySource(2_400_000, 100e6)
    assert e.value.state == "busy" and fake.fake_state(OPENED) == 0


@pytest.mark.parametrize("setup,state,text", [
    ({"ndev": 0}, "no_device", "Nenhum receptor SDRplay conectado"),
    ({"open_err": 1}, "service", "serviço não responde"),
    ({"open_err": 14}, "service", "serviço não responde"),
    ({"version": 2.13}, "version", "versão incompatível"),
    ({"hang_ms": 700}, "service", "serviço não responde"),
])
def test_each_cause_has_its_own_diagnosis(fake, monkeypatch, setup, state, text):
    monkeypatch.setattr(api, "CALL_TIMEOUT_S", 0.3)
    fake.setup(**setup)
    probe = api.probe()
    assert probe.state == state
    assert text in mirics.diagnose_rsp(probe, [], False)
    with pytest.raises(api.SdrplayError) as e:
        api.SdrplaySource(2_400_000, 100e6)
    assert e.value.state == state
    if api._worker is not None:  # a chamada travada termina e devolve a API
        api._worker.join(5)
    assert fake.fake_state(OPENED) == 0


def test_missing_library(monkeypatch):
    monkeypatch.setattr(api, "library_paths", lambda: [])
    monkeypatch.setattr(api, "_api", api._Api())
    assert api.probe().state == "no_api"
    text = mirics.diagnose_rsp(api.probe(), [], False)
    assert "API da SDRplay: não instalada." in text and "SoapySDR: não instalado." in text


def _all_diagnostics():
    for state in (*mirics._SDRPLAY_STATE, "ok"):
        probe = api.Probe(state, version="3.15" if state in ("ok", "no_device") else "",
                          devices=[("123", "RSP1A")] if state == "ok" else [])
        for soapy, has in (([], False), ([], True), ([{"driver": "miri", "label": "MSi2500"}], True)):
            yield mirics.diagnose_rsp(probe, soapy, has)


def test_diagnosis_is_translated_and_has_real_line_breaks():
    from pt2vhf.i18n import translate
    texts = [*_all_diagnostics(), mirics.MISSING_DRIVER]
    for text in texts:
        assert "\\n" not in text and "\n" in text
        for code in ("en", "es", "fr", "de", "it", "zh"):
            out = translate(text, code)
            assert "\\n" not in out and out.count("\n") == text.count("\n")
            for before, after in zip(text.split("\n"), out.split("\n")):
                same = before.startswith("Receptor encontrado") and code == "es"
                assert not before or same or after != before, (code, before)


def test_no_literal_backslash_n_in_interface_texts():
    root = Path(api.__file__).parents[1]
    for path in [*root.glob("ui/*.py"), *root.glob("sources/*.py")]:
        assert "\\\\n" not in path.read_text(encoding="utf-8"), path


def test_list_prefers_the_official_api(fake):
    found = mirics.enumerate_rsp_devices(lambda: [{"driver": "miri", "label": "MSi2500"}])
    assert found[0] == ("SDRplay API — RSP1A PRIMEIRO", "driver=sdrplay_api,serial=PRIMEIRO")
    assert found[1][1].startswith("driver=miri")


def test_window_starts_reception_from_the_list(fake, monkeypatch, tmp_path, qt_lifecycle):
    from pt2vhf.ui.main_window import MainWindow
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    w = MainWindow()
    try:
        w.rx_panel.source.setCurrentText(mirics.SOURCE_NAME)
        assert "RSP1A" in w.rx_panel.device.currentText()
        w.rx_panel.start_btn.click()
        assert w.engine.running and fake.fake_state(STREAMING) == 1
        assert "SDRplay API RSP1A" in w.rx_panel.info.text()
        w.stop_source()
        assert fake.fake_state(STREAMING) == 0 and fake.fake_state(OPENED) == 0
    finally:
        w.close()
