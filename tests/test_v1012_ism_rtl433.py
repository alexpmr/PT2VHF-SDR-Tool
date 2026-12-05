"""Modo ISM (315/433/868/915 MHz) via rtl_433 e alerta de jammer por piso de ruído.

Sem RF real: IQ sintético (Nexus-TH OOK) e ruído controlado. O teste ponta a
ponta só roda quando o rtl_433 foi preparado (packaging/prepare_rtl433.sh native).
"""
import os

import numpy as np
import pytest

from pt2vhf import ism_rx
from pt2vhf.ism_rx import (ISM_BANDS, IsmDeviceTable, NoiseFloorMonitor, build_rtl433_command,
                           channel_rate, parse_rtl433_line, summarize)


def test_channel_rate_uses_integer_decimation():
    assert channel_rate(1_200_000, 250_000) == 240_000
    assert channel_rate(2_400_000, 250_000) == 240_000
    assert channel_rate(2_048_000, 250_000) == 256_000
    assert channel_rate(2_400_000, 1_000_000) == 1_200_000
    with pytest.raises(ValueError):
        channel_rate(1_200_000, 1_000_000)      # 868 MHz exige reabrir o SDR a 2,4 MS/s


def test_command_is_receive_only_local_and_ignores_user_conf():
    cmd = build_rtl433_command("rtl_433", 5555, 240_000, 433_920_000, "/tmp/x.conf",
                               ISM_BANDS["868wmbus"].extra_args)
    assert cmd[1:3] == ["-c", "/tmp/x.conf"]
    assert "rtl_tcp:127.0.0.1:5555" in cmd
    joined = " ".join(cmd)
    for forbidden in ("mqtt", "http", "syslog", "influx", "-w", "-W"):
        assert forbidden not in joined.split()
        assert f"-F {forbidden}" not in joined
    assert cmd[cmd.index("-F") + 1] == "json"
    assert cmd[-2:] == ["-Y", "minmax"]


def test_parse_and_summarize_events():
    assert parse_rtl433_line("rtl_433 version 25.12") is None
    assert parse_rtl433_line("{broken") is None
    ev = parse_rtl433_line('{"model":"Nexus-TH","id":90,"channel":2,"battery_ok":1,'
                           '"temperature_C":23.4,"humidity":55,"rssi":-2.6,"snr":30.1}')
    assert ev["model"] == "Nexus-TH"
    assert summarize(ev) == "23,4 °C · 55 % · bateria OK"
    tpms = {"model": "Toyota", "type": "TPMS", "id": "fb0a43e7", "pressure_PSI": 36.75,
            "temperature_C": 28.0}
    assert "36,8 psi" in summarize(tpms) or "36,7 psi" in summarize(tpms)
    assert summarize({"model": "X", "foo": 1}) == "foo=1"


def test_device_table_marks_devices_appearing_after_settling():
    table = IsmDeviceTable(settle_s=60)
    t0 = table.started
    a = table.ingest({"model": "Nexus-TH", "id": 1, "channel": 1, "temperature_C": 20.0}, t0 + 5)
    table.ingest({"model": "Nexus-TH", "id": 1, "channel": 1, "temperature_C": 20.5}, t0 + 70)
    b = table.ingest({"model": "Toyota", "id": "abc", "temperature_C": 30.0}, t0 + 90)
    assert not a.new and a.count == 2 and a.summary.startswith("20,5")
    assert b.new and len(table.devices) == 2


def _noise(n, sigma, seed):
    rng = np.random.default_rng(seed)
    return (sigma * (rng.standard_normal(n) + 1j * rng.standard_normal(n))).astype(np.complex64)


def test_noise_floor_learns_then_flags_jammer_with_hysteresis():
    rate = 240_000
    mon = NoiseFloorMonitor(learn_s=5, threshold_db=12, release_db=6, hold_s=2)
    block = rate // 10                       # 100 ms
    seed = 0
    # Aprendizado com ruído normal e rajadas legítimas (não podem elevar a base).
    for k in range(60):
        x = _noise(block, 0.01, seed := seed + 1)
        if k % 5 == 0:
            x[:block // 4] += 0.5            # pacote OOK forte em 25 % do bloco
        snap = mon.update(x, rate)
    assert snap["state"] == "ok"
    base = snap["baseline_db"]
    assert -40 < base < -34                  # 2·0,01² ≈ -37 dB
    # Jammer: piso 20 dB acima; só alerta depois de hold_s.
    states = [mon.update(_noise(block, 0.1, seed := seed + 1), rate)["state"] for _ in range(30)]
    assert states[5] == "ok" and states[-1] == "jammer"
    assert mon.alerts == 1
    assert abs(mon.baseline_db - base) < 1.0  # a base não segue o jammer
    # Volta ao normal com histerese.
    states = [mon.update(_noise(block, 0.01, seed := seed + 1), rate)["state"] for _ in range(40)]
    assert states[0] == "jammer" and states[-1] == "ok"


def test_noise_floor_ignores_short_bursts_and_moderate_rise():
    rate = 240_000
    mon = NoiseFloorMonitor(learn_s=2, threshold_db=12, hold_s=2)
    for s in range(30):
        mon.update(_noise(24_000, 0.01, s), rate)
    # 1 s de jammer não basta; +6 dB contínuos também não.
    for s in range(10):
        assert mon.update(_noise(24_000, 0.1, 100 + s), rate)["state"] == "ok"
    for s in range(60):
        assert mon.update(_noise(24_000, 0.02, 200 + s), rate)["state"] == "ok"


def test_receiver_resets_noise_floor_when_retuned():
    rx = ism_rx.ISMReceiver(2_400_000, "433", lambda _e: None)
    rx.monitor = NoiseFloorMonitor(learn_s=0.15)
    x = _noise(240_000, 0.01, 1)             # 100 ms por bloco
    rx.process_block(x, 433_900_000)
    rx.process_block(x, 433_900_000)
    assert rx.monitor.state == "ok"
    rx.process_block(x, 433_800_000)
    assert rx.monitor.state == "learning"


def test_synthetic_nexus_bits_match_documented_layout():
    bits = ism_rx.nexus_th_bits(0x5A, 2, 23.4, 55)
    value = int("".join(map(str, bits)), 2)
    assert value >> 28 == 0x5A
    assert (value >> 24) & 0xF == 0x9        # bateria OK, canal 2
    assert (value >> 12) & 0xFFF == 234
    assert (value >> 8) & 0xF == 0xF and value & 0xFF == 55


@pytest.mark.skipif(not ism_rx.find_rtl433()[0],
                    reason="rtl_433 não preparado (packaging/prepare_rtl433.sh native)")
def test_rtl433_end_to_end_synthetic_nexus():
    events = ism_rx.synthetic_ism_check()
    nexus = [e for e in events if e.get("model") == "Nexus-TH"]
    assert nexus, events
    ev = nexus[0]
    assert ev["id"] == 0x5A and ev["channel"] == 2
    assert ev["temperature_C"] == pytest.approx(23.4) and ev["humidity"] == 55
    assert abs(ev["freq"] - 433.92) < 0.01   # frequência real, não a do centro do SDR


def test_packaging_declares_rtl433_bundle():
    root = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    script = open(os.path.join(root, "packaging", "prepare_rtl433.sh"), encoding="utf-8").read()
    assert "BIN_SHA256=" in script and "COMMIT=" in script and "git archive" in script
    spec = open(os.path.join(root, "pt2vhf.spec"), encoding="utf-8").read()
    assert '"rtl_433"' in spec


def test_ism_panel_lists_devices_and_shows_jammer_alert():
    from pt2vhf.ui.ism_panel import IsmPanel
    cfg = {}
    panel = IsmPanel(cfg)
    panel.band.setCurrentIndex(panel.band.findData("868wmbus"))
    assert cfg["ism_band"] == "868wmbus" and panel.band_key() == "868wmbus"
    panel.running(True)
    assert not panel.band.isEnabled() and panel.stop.isEnabled()
    ev = {"model": "Nexus-TH", "id": 90, "channel": 2, "temperature_C": 23.4, "humidity": 55,
          "battery_ok": 1, "rssi": -2.6, "snr": 30.0}
    panel.add_event(dict(ev))
    panel.add_event(dict(ev, temperature_C=23.6))
    panel.add_event({"model": "Toyota", "type": "TPMS", "id": "fb0a43e7", "pressure_PSI": 36.75})
    assert panel.table.rowCount() == 2
    assert panel.table.item(0, 5).text() == "2"
    assert panel.table.item(0, 4).text().startswith("23,6 °C")
    panel.set_noise({"state": "learning", "learn_progress": 0.5})
    assert "50 %" in panel.noise.text()
    panel.set_noise({"state": "jammer", "floor_db": -17.0, "baseline_db": -37.0, "excess_db": 20.0,
                     "alerts": 1})
    assert "JAMMER" in panel.noise.text() and "+20.0 dB" in panel.noise.text()
    panel.running(False)
    assert panel.start.isEnabled() and panel.band.isEnabled()
    panel.deleteLater()


def test_main_window_ism_mode_tunes_band_and_routes_events(tmp_path, monkeypatch, qt_lifecycle):
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setattr(ism_rx.ISMReceiver, "start", lambda self: None)   # sem subprocesso
    from pt2vhf.ui.main_window import MainWindow
    w = MainWindow()
    try:
        w._start_live("ISM")
        assert "Ligue primeiro" in w.ism_panel.status.text() and w.live_worker is None
        w.rx_panel.source.setCurrentText("Simulador")
        w.rx_panel.start_btn.setChecked(True)
        assert w.engine.running
        w.cfg["source"] = "Gravação IQ"               # simula fonte não-simulador
        w.ism_panel.band.setCurrentIndex(w.ism_panel.band.findData("433"))
        w._start_live("ISM")
        assert w.live_kind == "ISM", w.ism_panel.status.text()
        assert isinstance(w.live_worker, ism_rx.ISMReceiver)
        assert w.live_worker.feed in w.engine.iq_listeners
        assert abs(w.engine.vfo - 433_920_000) < 1 and w.mode == "AM"
        assert w.ism_panel.stop.isEnabled() and not w.ism_panel.band.isEnabled()
        w._handle_live_event("live_ism", {"model": "Nexus-TH", "id": 1, "channel": 1,
                                          "temperature_C": 21.0})
        w._handle_live_event("live_ism_noise", {"state": "ok", "floor_db": -37.0,
                                                "baseline_db": -37.5, "excess_db": 0.5, "alerts": 0})
        assert w.ism_panel.table.rowCount() == 1 and "dBFS" in w.ism_panel.noise.text()
        w._start_live("ACARS")                        # um modo por vez
        assert w.live_kind == "ACARS" and not w.ism_panel.stop.isEnabled()
        w._stop_live()
    finally:
        w.close()
