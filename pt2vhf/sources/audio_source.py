"""Fonte de sinal pela placa de som do computador.

Dois usos:
  - ``af``: áudio já demodulado (saída de alto-falante/USB de um rádio físico,
    "Mixagem estéreo", cabo virtual etc.). O áudio passa direto pela cadeia de
    áudio do programa (filtros, NR, gravação, decodificadores, painel web),
    sem nova demodulação. O waterfall mostra o espectro de áudio (0–24 kHz)
    acima da frequência exibida.
  - ``iq``: placa de som recebendo IQ em estéreo (I = esquerdo, Q = direito),
    como receptores SoftRock/QSD. Passa pela demodulação normal do SDR, com o
    centro fixo no LO informado.

A taxa da placa (48/96/192 kHz) é convertida em tempo real para 240 kS/s,
a taxa mínima da cadeia DSP (decimação exata para 48 kHz de áudio).
"""
from __future__ import annotations

import logging
import queue

import numpy as np
from scipy import signal

from .base import IQSource, SourceError

log = logging.getLogger(__name__)

AUDIO_SOURCE = "Áudio do computador"
RADIO_SOURCE = "Rádio físico (CAT + áudio)"
OUT_RATE = 240_000
INPUT_RATES = {48_000: (5, 1), 96_000: (5, 2), 192_000: (5, 4)}


def list_input_devices() -> list[tuple[int, str]]:
    """[(índice, nome)] dos dispositivos com entrada; vazio sem PortAudio."""
    try:
        import sounddevice as sd
        apis = sd.query_hostapis()
        out = []
        for i, d in enumerate(sd.query_devices()):
            if d.get("max_input_channels", 0) > 0:
                api = apis[d["hostapi"]]["name"] if 0 <= d.get("hostapi", -1) < len(apis) else ""
                out.append((i, f"{d['name']} ({api})" if api else d["name"]))
        return out
    except Exception:  # noqa: BLE001 - PortAudio ausente/sem dispositivos
        return []


class StreamResampler:
    """Interpolação polifásica U/D com estado entre blocos (sem estalos na emenda)."""

    def __init__(self, up: int, down: int, taps_per_phase: int = 24):
        self.up, self.down = int(up), int(down)
        n = self.up * taps_per_phase
        h = signal.firwin(n, 0.9 / max(self.up, self.down)) * self.up
        self.phases = [h[p::self.up].astype(np.float64) for p in range(self.up)]
        self.zi = [np.zeros(len(ph) - 1, np.complex128) for ph in self.phases]
        self.pos = 0

    def process(self, x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, np.complex128)
        if self.up == 1 and self.down == 1:
            return x.astype(np.complex64)
        y = np.empty(len(x) * self.up, np.complex128)
        for p, h in enumerate(self.phases):
            out, self.zi[p] = signal.lfilter(h, 1.0, x, zi=self.zi[p])
            y[p::self.up] = out
        if self.down > 1:
            start = (-self.pos) % self.down
            self.pos += len(y)
            y = y[start::self.down]
        return y.astype(np.complex64)


class AnalyticSignal:
    """Sinal analítico em tempo real: real atrasado + j·Hilbert (FIR com estado)."""

    def __init__(self, numtaps: int = 63):
        self.h = signal.remez(numtaps, [0.02, 0.48], [1.0], type="hilbert", fs=1.0)
        self.zi = np.zeros(numtaps - 1)
        self.delay = np.zeros((numtaps - 1) // 2)

    def process(self, x: np.ndarray) -> np.ndarray:
        x = np.asarray(x, np.float64)
        imag, self.zi = signal.lfilter(self.h, 1.0, x, zi=self.zi)
        joined = np.concatenate([self.delay, x])
        real = joined[:len(x)]
        self.delay = joined[len(x):]
        return real - 1j * imag  # remez "hilbert" tem o sinal invertido


class SoundCardSource(IQSource):
    """Entrada de áudio do computador entregue à cadeia DSP como IQ a 240 kS/s."""

    name = AUDIO_SOURCE
    supports_gain = False

    def __init__(self, device: int | str | None = None, kind: str = "af",
                 audio_rate: int = 48_000, center_freq: float = 7.1e6,
                 stream_factory=None, name: str | None = None):
        if kind not in ("af", "iq"):
            raise SourceError(f"Tipo de entrada de áudio inválido: {kind}")
        if int(audio_rate) not in INPUT_RATES:
            raise SourceError("Taxa da placa de som precisa ser 48, 96 ou 192 kHz")
        super().__init__(OUT_RATE, center_freq)
        if name:
            self.name = name
        self.kind = kind
        self.audio_rate = int(audio_rate)
        self.channels = 1 if kind == "af" else 2
        # AF: o áudio já vem demodulado; o centro acompanha a frequência exibida.
        self.audio_passthrough = kind == "af"
        self.follows_vfo = kind == "af"
        self.tunable = kind == "af"
        self.level_dbfs = -150.0
        up, down = INPUT_RATES[self.audio_rate]
        self._resampler = StreamResampler(up, down)
        self._analytic = AnalyticSignal() if kind == "af" else None
        self._raw: queue.Queue = queue.Queue(maxsize=64)
        self._pending: list[np.ndarray] = []
        self._pending_n = 0
        self.overflows = 0
        self.device = device
        factory = stream_factory or self._open_portaudio
        try:
            self._stream = factory(self._callback)
        except SourceError:
            raise
        except Exception as exc:  # noqa: BLE001 - PortAudio devolve vários tipos
            raise SourceError(f"Não foi possível abrir a entrada de áudio: {exc}") from exc

    # ---- PortAudio
    def _open_portaudio(self, callback):
        try:
            import sounddevice as sd
        except Exception as exc:  # noqa: BLE001
            raise SourceError(f"PortAudio/sounddevice indisponível: {exc}") from exc
        dev = self.device
        if isinstance(dev, str) and dev.strip():
            dev = self._device_index_by_name(sd, dev)
        elif isinstance(dev, str):
            dev = None
        return sd.InputStream(device=dev, channels=self.channels, samplerate=self.audio_rate,
                              dtype="float32", blocksize=2048, callback=callback, latency="low")

    @staticmethod
    def _device_index_by_name(sd, name: str):
        for i, d in enumerate(sd.query_devices()):
            if d.get("max_input_channels", 0) > 0 and (d["name"] == name or name.startswith(d["name"])):
                return i
        raise SourceError(f"Dispositivo de entrada não encontrado: {name}")

    def _callback(self, indata, frames, time_info, status):  # thread do PortAudio
        if status:
            self.overflows += 1
        try:
            self._raw.put_nowait(np.array(indata, dtype=np.float32, copy=True))
        except queue.Full:
            self.dropped += 1

    # ---- conversão (também usada pelos testes)
    def convert(self, chunk: np.ndarray) -> np.ndarray:
        """Bloco do PortAudio (frames × canais) → IQ complex64 a 240 kS/s."""
        a = np.asarray(chunk, np.float32)
        if a.ndim == 1:
            a = a[:, None]
        if self.kind == "af":
            mono = a.mean(axis=1) if a.shape[1] > 1 else a[:, 0]
            peak = float(np.max(np.abs(mono))) if len(mono) else 0.0
            z = self._analytic.process(mono)
        else:
            if a.shape[1] < 2:
                raise SourceError("A entrada IQ precisa de 2 canais (I/Q)")
            peak = float(np.max(np.abs(a[:, :2]))) if len(a) else 0.0
            z = a[:, 0].astype(np.float64) + 1j * a[:, 1].astype(np.float64)
        self.level_dbfs = 20 * np.log10(max(peak, 1e-7))
        return self._resampler.process(z)

    def _run(self):
        try:
            self._stream.start()
        except Exception as exc:  # noqa: BLE001
            log.error("Entrada de áudio não iniciou: %s", exc)
            self._running = False
            return
        while self._running:
            try:
                chunk = self._raw.get(timeout=0.3)
            except queue.Empty:
                continue
            iq = self.convert(chunk)
            self._pending.append(iq)
            self._pending_n += len(iq)
            if self._pending_n >= self.block_size:
                blk = np.concatenate(self._pending)
                self._pending, self._pending_n = [], 0
                self._push(blk)

    def set_center_freq(self, hz: float):
        self.center_freq = float(hz)

    def stop(self):
        super().stop()
        try:
            self._stream.stop()
        except Exception:  # noqa: BLE001
            pass

    def close(self):
        self.stop()
        try:
            self._stream.close()
        except Exception:  # noqa: BLE001
            pass
