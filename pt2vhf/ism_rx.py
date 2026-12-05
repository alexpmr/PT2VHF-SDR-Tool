"""Dispositivos ISM (315/433/868/915 MHz) a partir do IQ do SDR atual, via rtl_433.

Inspirado no BlueWatch 2.0 (somente recepção): sensores meteorológicos, TPMS,
campainhas, controles e medidores Wireless M-Bus decodificados pelo rtl_433
(GPL-2.0-or-later, merbanan) embarcado, e um alerta de possível jammer quando o
piso de ruído da faixa fica bem acima do normal aprendido.

Mesmo desenho do AIS (ais_rx.py): o IQ já capturado é deslocado para a
frequência da faixa, decimado (~250 kS/s ou ~1 MS/s) e servido ao rtl_433 por
um servidor rtl_tcp local (127.0.0.1, porta efêmera, CU8). O rtl_433 devolve um
JSON por evento no stdout. Um modo por vez, sem 2º dongle. Nenhuma saída de
rede do rtl_433 é ativada e o rtl_433.conf do usuário é ignorado (``-c`` com um
arquivo vazio próprio). Subprocesso sem shell, fora da thread de DSP, com fila
limitada.

O piso de ruído é medido pelo próprio PT2VHF no canal decimado (percentil 20
da potência em janelas de 10 ms, imune às rajadas legítimas) e comparado a uma
linha de base aprendida nos primeiros segundos. Indicador apenas: interferência
forte, ganho automático (AGC) ou mudança de ganho também elevam o piso.
"""
from __future__ import annotations

import json
import math
import os
import queue
import subprocess
import tempfile
import threading
import time
from dataclasses import dataclass, field

import numpy as np

from .ais_rx import LocalIQServer
from .sonde_rx import ChannelIQ, locate_binary

RTL433_DIRNAME = "rtl_433"
RTL433_EXECUTABLE = "rtl_433"


@dataclass(frozen=True)
class IsmBand:
    key: str
    label: str
    center_hz: int
    target_rate: int
    extra_args: tuple = ()


# 868 MHz (sensores europeus e wM-Bus) precisa de ~1 MS/s; 315/433/915 usam 250 kS/s.
ISM_BANDS: dict[str, IsmBand] = {b.key: b for b in (
    IsmBand("433", "433,92 MHz · sensores, TPMS europeu, campainhas, controles", 433_920_000, 250_000),
    IsmBand("315", "315,00 MHz · TPMS de carros americanos/japoneses, controles", 315_000_000, 250_000),
    IsmBand("868", "868,30 MHz · sensores SRD europeus", 868_300_000, 1_000_000),
    IsmBand("868wmbus", "868,95 MHz · medidores Wireless M-Bus (modos T/C)", 868_950_000, 1_000_000,
            ("-Y", "minmax")),
    IsmBand("915", "915,00 MHz · sensores da faixa 902–928 MHz", 915_000_000, 250_000),
)}


def find_rtl433(supplied_path: str = "") -> tuple[str | None, str]:
    return locate_binary(RTL433_EXECUTABLE, supplied_path, RTL433_DIRNAME)


def channel_rate(sample_rate: int, target_rate: int) -> int:
    """Taxa de saída com decimação inteira (sem reamostragem fracionária).

    Ex.: 1,2 MS/s -> 240 kS/s; 2,4 MS/s -> 240 kS/s ou 1,2 MS/s; 2,048 MS/s -> 256 kS/s.
    Levanta ValueError se o SDR não tem pelo menos o dobro da taxa necessária.
    """
    sample_rate, target_rate = int(sample_rate), int(target_rate)
    decim = max(2, int(round(sample_rate / target_rate)))
    while decim >= 2:
        out = sample_rate // decim
        if sample_rate % decim == 0 and out >= 0.75 * target_rate:
            return out
        decim -= 1
    raise ValueError(f"o SDR precisa de pelo menos {2 * target_rate * 0.75 / 1e6:.1f} MS/s para esta faixa")


def build_rtl433_command(binary: str, port: int, rate: int, center_hz: int, conf_path: str,
                         extra_args=()) -> list[str]:
    # -c conf vazio: ignora rtl_433.conf do usuário (que poderia ligar MQTT/HTTP).
    # -F json: um evento por linha no stdout; -M level/protocol: RSSI/SNR e nº do decoder.
    return [binary, "-c", conf_path, "-d", f"rtl_tcp:127.0.0.1:{int(port)}",
            "-s", str(int(rate)), "-f", str(int(center_hz)),
            "-F", "json", "-M", "level", "-M", "protocol", *extra_args]


def write_empty_conf(directory: str | None = None) -> str:
    fd, path = tempfile.mkstemp(prefix="pt2vhf-rtl433-", suffix=".conf", dir=directory)
    with os.fdopen(fd, "w", encoding="ascii") as fh:
        fh.write("# PT2VHF SDR Tool: no external config, no network outputs\n")
    return path


def to_cu8(samples: np.ndarray, scale: float) -> bytes:
    vals = np.stack((samples.real, samples.imag), axis=-1) * scale
    return np.clip(np.round(vals * 127.5 + 127.5), 0, 255).astype(np.uint8).tobytes()


# ------------------------------------------------------------------ piso de ruído
class NoiseFloorMonitor:
    """Aprende o piso de ruído normal da faixa e indica possível jammer.

    ``update`` recebe o canal decimado (complexo, escala do SDR) e devolve um
    dicionário de estado. Estados: ``learning`` → ``ok`` ↔ ``jammer``.
    Entrar em ``jammer`` exige piso >= base + ``threshold_db`` por ``hold_s``;
    sair exige piso < base + ``release_db`` por ``hold_s`` (histerese).
    """

    WINDOW_S = 0.010
    PERCENTILE = 20

    def __init__(self, learn_s: float = 30.0, threshold_db: float = 12.0, release_db: float = 6.0,
                 hold_s: float = 5.0, adapt_tau_s: float = 600.0):
        self.learn_s = float(learn_s)
        self.threshold_db = float(threshold_db)
        self.release_db = float(release_db)
        self.hold_s = float(hold_s)
        self.adapt_tau_s = float(adapt_tau_s)
        self.reset()

    def reset(self):
        self.state = "learning"
        self.baseline_db: float | None = None
        self.floor_db: float | None = None
        self._learn: list[float] = []
        self._learned_s = 0.0
        self._since: float | None = None      # tempo acumulado na condição de troca
        self.alerts = 0

    def measure(self, narrow: np.ndarray, rate: int) -> float | None:
        win = max(8, int(rate * self.WINDOW_S))
        n = narrow.size // win
        if n < 1:
            return None
        power = np.mean(np.abs(narrow[:n * win].reshape(n, win)) ** 2, axis=1)
        return float(10 * np.log10(np.percentile(power, self.PERCENTILE) + 1e-20))

    def update(self, narrow: np.ndarray, rate: int) -> dict:
        floor = self.measure(narrow, rate)
        if floor is None:
            return self.snapshot()
        dt = narrow.size / float(rate)
        self.floor_db = floor if self.floor_db is None else 0.7 * self.floor_db + 0.3 * floor
        if self.state == "learning":
            self._learn.append(floor)
            self._learned_s += dt
            if self._learned_s >= self.learn_s:
                self.baseline_db = float(np.median(self._learn))
                self._learn.clear()
                self.state = "ok"
            return self.snapshot()
        excess = self.floor_db - self.baseline_db
        if self.state == "ok":
            if excess >= self.threshold_db:
                self._since = (self._since or 0.0) + dt
                if self._since >= self.hold_s:
                    self.state, self._since = "jammer", None
                    self.alerts += 1
            else:
                self._since = None
                if excess < 3.0:   # acompanha deriva lenta (temperatura), nunca o jammer
                    alpha = min(1.0, dt / self.adapt_tau_s)
                    self.baseline_db += alpha * (floor - self.baseline_db)
        else:
            if excess < self.release_db:
                self._since = (self._since or 0.0) + dt
                if self._since >= self.hold_s:
                    self.state, self._since = "ok", None
            else:
                self._since = None
        return self.snapshot()

    def snapshot(self) -> dict:
        excess = (None if self.baseline_db is None or self.floor_db is None
                  else self.floor_db - self.baseline_db)
        return {"state": self.state, "floor_db": self.floor_db, "baseline_db": self.baseline_db,
                "excess_db": excess, "alerts": self.alerts,
                "learn_progress": min(1.0, self._learned_s / self.learn_s) if self.learn_s else 1.0}


# ------------------------------------------------------------------ eventos / dispositivos
META_KEYS = {"time", "model", "id", "channel", "subtype", "type", "protocol", "rssi", "snr",
             "noise", "freq", "freq1", "freq2", "mod", "mic", "raw_msg", "data", "len", "_band",
             "_timestamp"}

_FIELD_FMT = (
    ("temperature_C", "{:.1f} °C"), ("temperature_F", "{:.1f} °F"), ("humidity", "{:.0f} %"),
    ("pressure_kPa", "{:.1f} kPa"), ("pressure_bar", "{:.2f} bar"), ("pressure_PSI", "{:.1f} psi"),
    ("pressure_hPa", "{:.1f} hPa"), ("wind_avg_km_h", "vento {:.1f} km/h"),
    ("wind_avg_m_s", "vento {:.1f} m/s"), ("wind_dir_deg", "{:.0f}°"), ("rain_mm", "chuva {:.1f} mm"),
    ("battery_ok", None), ("button", "botão {}"), ("cmd", "cmd {}"), ("code", "código {}"),
    ("state", "{}"), ("event", "{}"), ("alarm", "alarme {}"), ("type_string", "{}"),
    ("power_W", "{:.0f} W"), ("energy_kWh", "{:.2f} kWh"),
)


def parse_rtl433_line(line: str) -> dict | None:
    """Uma linha JSON do rtl_433 -> dicionário (None se não for um evento)."""
    line = line.strip()
    if not line.startswith("{"):
        return None
    try:
        event = json.loads(line)
    except ValueError:
        return None
    if not isinstance(event, dict) or not event.get("model"):
        return None
    return event


def device_key(event: dict) -> tuple:
    return (str(event.get("model", "")), str(event.get("id", "")), str(event.get("channel", "")))


def summarize(event: dict) -> str:
    parts = []
    for key, fmt in _FIELD_FMT:
        if key not in event:
            continue
        value = event[key]
        if key == "battery_ok":
            parts.append("bateria OK" if value else "bateria fraca")
            continue
        try:
            parts.append(fmt.format(value).replace(".", ",") if isinstance(value, float)
                         else fmt.format(value))
        except (ValueError, TypeError):
            parts.append(str(value))
    if not parts:
        extra = [f"{k}={v}" for k, v in event.items() if k not in META_KEYS][:4]
        parts = extra
    return " · ".join(parts)


@dataclass
class IsmDevice:
    model: str
    dev_id: str
    channel: str
    first_seen: float
    last_seen: float
    count: int = 0
    summary: str = ""
    rssi: float | None = None
    snr: float | None = None
    new: bool = False
    last: dict = field(default_factory=dict)


class IsmDeviceTable:
    """Dispositivos vistos na sessão. Os que surgem após o período de
    aprendizado são marcados como novos (o que destoa da vizinhança)."""

    def __init__(self, settle_s: float = 120.0):
        self.settle_s = float(settle_s)
        self.started = time.time()
        self.devices: dict[tuple, IsmDevice] = {}

    def ingest(self, event: dict, now: float | None = None) -> IsmDevice:
        now = time.time() if now is None else now
        key = device_key(event)
        dev = self.devices.get(key)
        if dev is None:
            dev = IsmDevice(key[0], key[1], key[2], now, now,
                            new=(now - self.started) >= self.settle_s)
            self.devices[key] = dev
        dev.last_seen = now
        dev.count += 1
        dev.summary = summarize(event)
        dev.rssi = event.get("rssi", dev.rssi)
        dev.snr = event.get("snr", dev.snr)
        dev.last = event
        return dev


# ------------------------------------------------------------------ receptor
class ISMReceiver:
    """Encaminha o IQ do SDR ao rtl_433 e entrega eventos e o estado do piso de ruído."""

    def __init__(self, sample_rate: int, band: str | IsmBand, on_event, on_status=None,
                 on_noise=None, binary_path: str = "", monitor: NoiseFloorMonitor | None = None):
        self.band = band if isinstance(band, IsmBand) else ISM_BANDS[band]
        self.rate = channel_rate(sample_rate, self.band.target_rate)
        self.channel = ChannelIQ(sample_rate, self.band.center_hz, output_rate=self.rate,
                                 cutoff_hz=self.rate * 0.4)
        self.on_event = on_event
        self.on_status = on_status or (lambda _msg: None)
        self.on_noise = on_noise or (lambda _snap: None)
        self.binary_path = binary_path
        self.monitor = monitor or NoiseFloorMonitor()
        self.proc = None
        self.server = None
        self.conf_path = ""
        self._level = 0.0
        self._last_noise_emit = 0.0
        self._queue: queue.Queue = queue.Queue(maxsize=24)
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self.dropped = 0
        self.iq_blocks = 0
        self.events = 0
        self.last_error = ""

    def start(self):
        binary, origin = find_rtl433(self.binary_path)
        if not binary:
            raise FileNotFoundError(
                "rtl_433 indisponível (cópia embarcada ausente). Reinstale o PT2VHF SDR Tool.")
        flags = getattr(subprocess, "CREATE_NO_WINDOW", 0) if os.name == "nt" else 0
        self.conf_path = write_empty_conf()
        self.server = LocalIQServer()
        cmd = build_rtl433_command(binary, self.server.port, self.rate, self.band.center_hz,
                                   self.conf_path, self.band.extra_args)
        self.proc = subprocess.Popen(cmd, stdin=subprocess.DEVNULL, stdout=subprocess.PIPE,
                                     stderr=subprocess.PIPE, creationflags=flags, bufsize=0,
                                     cwd=tempfile.gettempdir())
        self._stop.clear()
        for target, name in ((self._write_loop, "ism-iq-writer"), (self._read_loop, "ism-json-reader"),
                             (self._stderr_loop, "ism-stderr")):
            t = threading.Thread(target=target, daemon=True, name=name)
            t.start()
            self._threads.append(t)
        self.on_status(f"ISM: rtl_433 ({origin}) em {self.band.center_hz / 1e6:.2f} MHz, "
                       f"{self.rate / 1e3:.0f} kS/s; aprendendo o piso de ruído…")

    def feed(self, iq, center_hz: float, sample_rate: int):
        """Thread DSP: apenas copia o bloco para a fila limitada."""
        if self._stop.is_set() or int(sample_rate) != self.channel.sample_rate:
            self.dropped += 1
            return
        try:
            self._queue.put_nowait((np.asarray(iq, dtype=np.complex64).copy(), float(center_hz)))
            self.iq_blocks += 1
        except queue.Full:
            self.dropped += 1

    def process_block(self, iq, center_hz: float) -> bytes:
        """Canaliza um bloco, atualiza o piso de ruído e devolve o CU8 para o rtl_433."""
        previous = self.channel._center
        narrow = self.channel.channelize(iq, center_hz)
        if previous is not None and previous != self.channel._center:
            self.monitor.reset()           # mudou a sintonia: reaprende o piso
        if not narrow.size:
            return b""
        snap = self.monitor.update(narrow, self.rate)
        now = time.monotonic()
        if now - self._last_noise_emit >= 1.0 or snap["state"] == "jammer":
            self._last_noise_emit = now
            self.on_noise(snap)
        # Ataque rápido e liberação lenta: rajadas definem a escala, o ruído fica baixo
        # (como o ganho fixo de um dongle), sem saturar o próximo pacote.
        peak = float(np.max(np.abs(narrow))) + 1e-9
        self._level = peak if peak > self._level else 0.995 * self._level + 0.005 * peak
        return to_cu8(narrow, 0.9 / self._level)

    def _write_loop(self):
        try:
            self.server.accept()
            while not self._stop.is_set():
                try:
                    item = self._queue.get(timeout=0.25)
                except queue.Empty:
                    continue
                if item is None:
                    break
                data = self.process_block(*item)
                if data:
                    self.server.send(data)
                if self.proc and self.proc.poll() is not None:
                    raise RuntimeError(f"rtl_433 encerrou com código {self.proc.returncode}")
        except (OSError, ValueError, RuntimeError) as exc:
            if not self._stop.is_set():
                self.last_error = str(exc)
                self.on_status(f"ISM: erro no pipeline: {exc}")
        finally:
            if self.server:
                self.server.close()

    def _read_loop(self):
        if not self.proc or not self.proc.stdout:
            return
        try:
            for raw in self.proc.stdout:
                if self._stop.is_set():
                    break
                event = parse_rtl433_line(raw.decode("utf-8", errors="replace"))
                if event is None:
                    continue
                event["_band"] = self.band.key
                event["_timestamp"] = time.time()
                self.events += 1
                self.on_event(event)
        except OSError as exc:
            if not self._stop.is_set():
                self.last_error = str(exc)

    def _stderr_loop(self):
        if not self.proc or not self.proc.stderr:
            return
        try:
            for raw in self.proc.stderr:
                msg = raw.decode("utf-8", errors="replace").strip()[-300:]
                low = msg.lower()
                if msg and ("error" in low or "failed" in low or "unable" in low):
                    self.last_error = msg
                    self.on_status(f"ISM: {msg}")
        except OSError:
            return

    def diagnostics(self) -> dict:
        return {"iq_blocks": self.iq_blocks, "dropped": self.dropped, "events": self.events,
                "rate": self.rate, "band": self.band.key,
                "alive": self.proc is not None and self.proc.poll() is None,
                "noise": self.monitor.snapshot(), "error": self.last_error}

    def stop(self):
        self._stop.set()
        try:
            self._queue.put_nowait(None)
        except queue.Full:
            pass
        proc = self.proc
        if proc and proc.poll() is None:
            proc.terminate()
            try:
                proc.wait(timeout=2)
            except subprocess.TimeoutExpired:
                proc.kill()
                proc.wait(timeout=2)
        for t in self._threads:
            if t.is_alive() and t is not threading.current_thread():
                t.join(timeout=1)
        self._threads.clear()
        if self.server:
            self.server.close()
        if self.conf_path:
            try:
                os.remove(self.conf_path)
            except OSError:
                pass
            self.conf_path = ""
        self.proc = None
        self.server = None


# ----------------------------------------------------------------- sinal sintético
def nexus_th_bits(dev_id: int = 0x5A, channel: int = 1, temp_c: float = 23.4,
                  humidity: int = 55, battery_ok: bool = True) -> list[int]:
    """36 bits do sensor Nexus-TH (433,92 MHz), formato documentado no rtl_433."""
    temp = int(round(temp_c * 10)) & 0xFFF
    flags = (0x8 if battery_ok else 0) | ((channel - 1) & 0x3)
    value = (dev_id << 28) | (flags << 24) | (temp << 12) | (0xF << 8) | (humidity & 0xFF)
    return [(value >> (35 - k)) & 1 for k in range(36)]


def nexus_th_envelope(bits, rate: int, repeats: int = 12) -> np.ndarray:
    """OOK PPM: pulso 500 µs; intervalo 1000 µs = 0, 2000 µs = 1; sincronismo 4000 µs."""
    us = rate / 1e6
    parts = []
    for _ in range(repeats):
        for bit in bits:
            parts.append(np.ones(int(500 * us)))
            parts.append(np.zeros(int((2000 if bit else 1000) * us)))
        parts.append(np.ones(int(500 * us)))
        parts.append(np.zeros(int(4000 * us)))
    return np.concatenate(parts)


def synth_ism_iq(envelope_rate: int = 250_000, sample_rate: int = 2_400_000,
                 center_hz: float = 433_920_000, carrier_hz: float = 433_920_000 + 20_000,
                 snr_db: float = 25.0, gap_s: float = 0.3, seed: int = 0,
                 bursts=None, jam_db: float | None = None) -> np.ndarray:
    """IQ do SDR com rajadas OOK (envelopes) na portadora e ruído branco.

    ``bursts``: lista de envelopes 0/1 na taxa ``envelope_rate``. ``jam_db`` soma
    ruído de faixa larga (jammer) com esse ganho sobre o piso, no fim do trecho.
    """
    rng = np.random.default_rng(seed)
    bursts = bursts if bursts is not None else [nexus_th_envelope(nexus_th_bits(), envelope_rate)]
    gap = np.zeros(int(gap_s * envelope_rate))
    env = np.concatenate([gap] + [np.concatenate((b, gap)) for b in bursts])
    up = sample_rate / envelope_rate
    idx = np.minimum((np.arange(int(env.size * up)) / up).astype(np.int64), env.size - 1)
    env = env[idx]
    t = np.arange(env.size) / sample_rate
    sig = 0.3 * env * np.exp(2j * math.pi * (carrier_hz - center_hz) * t)
    sigma = 0.3 * 10 ** (-snr_db / 20) / math.sqrt(2)
    noise = sigma * (rng.standard_normal(env.size) + 1j * rng.standard_normal(env.size))
    if jam_db is not None:
        noise = noise * 10 ** (jam_db / 20)
    return (sig + noise).astype(np.complex64)


def run_rtl433_on_iq(iq: np.ndarray, sample_rate: int, center_hz: float, band: str = "433",
                     binary: str | None = None, timeout: float = 20.0) -> list[dict]:
    """IQ do SDR -> canal -> rtl_tcp local -> rtl_433 -> eventos (autoteste/testes, sem RF)."""
    binary = binary or find_rtl433()[0]
    if not binary:
        raise FileNotFoundError("rtl_433 não encontrado")
    events: list[dict] = []
    rx = ISMReceiver(sample_rate, band, events.append, binary_path=binary)
    rx.start()
    try:
        step = 65536
        for i in range(0, len(iq), step):
            rx.feed(iq[i:i + step], center_hz, sample_rate)
            while rx._queue.qsize() > 16:
                time.sleep(0.005)
        silence = np.zeros(int(sample_rate * 0.5), dtype=np.complex64)
        rx.feed(silence, center_hz, sample_rate)
        deadline = time.time() + timeout
        while time.time() < deadline:
            time.sleep(0.2)
            if rx._queue.empty() and events:
                time.sleep(0.5)
                break
            if rx.proc and rx.proc.poll() is not None:
                break
    finally:
        rx.stop()
    return events


def synthetic_ism_check(binary: str | None = None) -> list[dict]:
    """Nexus-TH sintético a 433,92 MHz pelo pipeline completo (sem RF real)."""
    rate, center = 2_400_000, 433_900_000
    bursts = [nexus_th_envelope(nexus_th_bits(0x5A, 2, 23.4, 55), 250_000)]
    iq = synth_ism_iq(sample_rate=rate, center_hz=center, carrier_hz=433_920_000, bursts=bursts)
    return run_rtl433_on_iq(iq, rate, center, "433", binary)
