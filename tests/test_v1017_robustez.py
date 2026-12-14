"""1.0.17: lacunas de código da Reversa (gaps.md): memórias corrompidas e rtl_tcp/SoapySDR fora da faixa."""
from __future__ import annotations

import json
import queue
from types import SimpleNamespace

from pt2vhf.engine import Engine
from pt2vhf.memory import MemoryBank, MemoryChannel
from pt2vhf.sources.base import SourceError


def test_corrupted_memories_file_does_not_block_startup(tmp_path):
    p = tmp_path / "memorias.json"
    p.write_text('{"categories": ["VHF"], "channels": [{"name": "x", "fre', encoding="utf-8")  # gravação interrompida
    bank = MemoryBank(p)
    assert bank.load_error and bank.channels            # memórias padrão
    backups = list(tmp_path.glob("memorias.corrompido-*.json"))
    assert len(backups) == 1 and backups[0].read_text(encoding="utf-8").startswith('{"categories"')
    bank.save()
    assert json.loads(p.read_text(encoding="utf-8"))["channels"]


def test_wrong_json_shape_also_falls_back(tmp_path):
    p = tmp_path / "memorias.json"
    p.write_text("[1, 2, 3]", encoding="utf-8")
    assert MemoryBank(p).load_error


def test_save_is_atomic_and_round_trips(tmp_path):
    p = tmp_path / "memorias.json"
    bank = MemoryBank(p)
    bank.add(MemoryChannel("Teste", 145.5e6, "NFM", 12500, "VHF"))
    bank.save()
    assert not list(tmp_path.glob("*.tmp"))
    again = MemoryBank(p)
    assert not again.load_error and any(c.name == "Teste" for c in again.channels)


class _Refuses:
    tunable = True
    sample_rate = 2_048_000
    center_freq = 145.8e6

    def set_center_freq(self, hz):
        raise SourceError("rtl_tcp: fora da faixa")


def test_retune_handles_source_error_from_network_sources():
    eng = Engine.__new__(Engine)
    eng.source = _Refuses()
    offsets = []
    eng.rx = SimpleNamespace(bandwidth=12_000, set_offset=offsets.append)
    eng.hold_center = False
    eng.wf_lines, eng.wf_zoom_lines = [], []
    eng.events = queue.Queue()
    Engine._retune(eng, 5e6, force=True)            # não pode lançar
    assert eng.source.center_freq == 145.8e6 and offsets
    kind, msg, _t = eng.events.get_nowait()
    assert kind == "source_msg" and "fora da faixa" in msg


def test_web_panel_exposes_no_write_route():
    """Painel web é somente leitura: POST/PUT/DELETE/PATCH não existem (gaps.md, painel-web)."""
    import urllib.error
    import urllib.request

    from pt2vhf.webserver import WebServer
    web = WebServer(lambda: {"ok": 1}, lambda: None, port=0)
    web.port = 0
    web.start()
    try:
        port = web._httpd.server_address[1]
        for method in ("POST", "PUT", "DELETE", "PATCH"):
            for path in ("/", "/state", "/spectrum", "/audio", "/tune"):
                req = urllib.request.Request(f"http://127.0.0.1:{port}{path}", data=b"{}", method=method)
                try:
                    urllib.request.urlopen(req, timeout=5)
                    raise AssertionError(f"{method} {path} foi aceito")
                except urllib.error.HTTPError as e:
                    assert e.code == 501, (method, path, e.code)
    finally:
        web.stop()
