"""Sessão de recepção em arquivo único: grava o IQ da faixa inteira e reabre como se fosse ao vivo.

O arquivo é um WAV estéreo comum (I = esquerdo, Q = direito), de 8 ou 16 bits. Acima de 4 GB o
cabeçalho vira RF64 (EBU Tech 3306), sem limite prático de tamanho. Um bloco extra ``pt2v`` guarda,
em JSON, a lista de trechos ``[amostra, horário Unix, centro em Hz]``: um trecho novo começa a cada
mudança do centro, silêncio do VOX ou perda de blocos. O app Android usa o mesmo formato.

Layout: RIFF/RF64 · JUNK/ds64 (28 bytes) · fmt · pt2v (reservado) · data · pt2v completo, se não
couber no reservado.
"""
from __future__ import annotations

import bisect
import json
import logging
import queue
import shutil
import struct
import threading
import time
from pathlib import Path

import numpy as np

log = logging.getLogger(__name__)

FORMAT = "pt2vhf-iq-session"
META_SIZE = 32 * 1024                # espaço reservado antes dos dados
DATA_OFFSET = 12 + 8 + 28 + 8 + 16 + 8 + META_SIZE + 8
RIFF_LIMIT = 0xFFFFFFFF - META_SIZE
MIN_FREE_BYTES = 300 * 1024 * 1024   # para de gravar antes de lotar o disco
FLUSH_SECONDS = 5.0


def quantize(iq: np.ndarray, bits: int) -> bytes:
    inter = np.empty(len(iq) * 2, np.float32)
    inter[0::2] = iq.real
    inter[1::2] = iq.imag
    if bits == 8:
        return np.clip(np.round(inter * 128 + 127.5), 0, 255).astype(np.uint8).tobytes()
    return (np.clip(inter, -1, 1) * 32767).astype("<i2").tobytes()


class SessionWriter:
    """Escreve a sessão em disco. Não é thread-safe: use a partir de uma única thread."""

    def __init__(self, path: Path, sample_rate: int, bits: int = 16, info: dict | None = None):
        if bits not in (8, 16):
            raise ValueError(bits)
        path = Path(path)
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path, self.sample_rate, self.bits = path, int(sample_rate), bits
        self.frame = 2 * bits // 8
        self.info = dict(info or {})
        self.segments: list[list] = []
        self.samples = 0
        self.f = open(path, "wb")
        try:
            self._header()
        except OSError:
            self.f.close()
            raise

    def add_segment(self, when: float, center: float):
        seg = [self.samples, round(float(when), 3), float(center)]
        if self.segments and self.segments[-1][0] == self.samples:
            self.segments[-1] = seg
        else:
            self.segments.append(seg)

    def write(self, iq: np.ndarray):
        self.write_raw(quantize(iq, self.bits))

    def write_raw(self, data: bytes):
        self.f.write(data)
        self.samples += len(data) // self.frame

    def _meta(self, segments, partial=False) -> bytes:
        d = {"format": FORMAT, "version": 1, "sample_rate": self.sample_rate, **self.info,
             "segments": segments}
        if partial:
            d["partial"] = True  # a lista completa vem depois dos dados
        return json.dumps(d, ensure_ascii=True, separators=(",", ":")).encode("ascii")

    def _header(self, tail: int = 0) -> bool:
        """Regrava o cabeçalho. Retorna True se a lista de trechos coube no espaço reservado."""
        n = self.samples * self.frame
        meta = self._meta(self.segments)
        fits = len(meta) <= META_SIZE
        if not fits:
            k = len(self.segments)
            while len(meta) > META_SIZE:
                k = int(k * 0.8)
                meta = self._meta(self.segments[:k], partial=True)
        riff = DATA_OFFSET - 8 + n + tail
        big = riff > RIFF_LIMIT
        h = struct.pack("<4sI4s", b"RF64" if big else b"RIFF", 0xFFFFFFFF if big else riff, b"WAVE")
        h += struct.pack("<4sIQQQI", b"ds64" if big else b"JUNK", 28,
                         riff if big else 0, n if big else 0, self.samples if big else 0, 0)
        h += struct.pack("<4sIHHIIHH", b"fmt ", 16, 1, 2, self.sample_rate,
                         self.sample_rate * self.frame, self.frame, self.bits)
        h += struct.pack("<4sI", b"pt2v", META_SIZE) + meta.ljust(META_SIZE, b" ")
        h += struct.pack("<4sI", b"data", 0xFFFFFFFF if big else n)
        self.f.seek(0)
        self.f.write(h)
        self.f.seek(DATA_OFFSET + n)
        return fits

    def flush(self):
        """Mantém o arquivo reabrível mesmo se o programa cair durante a gravação."""
        self._header()
        self.f.flush()

    def close(self):
        if self.f.closed:
            return
        try:
            if not self._header():
                meta = self._meta(self.segments)
                meta += b" " * (len(meta) % 2)
                self.f.write(struct.pack("<4sI", b"pt2v", len(meta)) + meta)
                self._header(tail=8 + len(meta))
        finally:
            self.f.close()


class SessionRecorder:
    """Gravação ao vivo: a thread de DSP só enfileira; outra thread converte e escreve."""

    def __init__(self, path: Path, sample_rate: int, bits: int = 16, info: dict | None = None,
                 on_stop=None, max_blocks: int = 100):
        self.writer = SessionWriter(path, sample_rate, bits, info)
        self.path = self.writer.path
        self.on_stop = on_stop          # chamado com o motivo se a gravação parar sozinha
        self.error = ""
        self.lost_blocks = 0
        self._q: queue.Queue = queue.Queue(maxsize=max_blocks)
        self._center: float | None = None
        self._gap = True
        self._closing = False
        self._thread = threading.Thread(target=self._run, daemon=True, name="iq-rec")
        self._thread.start()

    @property
    def samples(self) -> int:
        return self.writer.samples

    @property
    def seconds(self) -> float:
        return self.writer.samples / self.writer.sample_rate

    @property
    def bytes(self) -> int:
        return self.writer.samples * self.writer.frame

    @property
    def bytes_per_second(self) -> int:
        return self.writer.sample_rate * self.writer.frame

    def mark_gap(self):
        """O próximo bloco não é contínuo com o anterior (VOX fechado ou amostras perdidas)."""
        self._gap = True

    def feed(self, iq: np.ndarray, center: float, when: float):
        if self.error or self._closing:
            return
        seg = (when, center) if self._gap or center != self._center else None
        try:
            self._q.put_nowait((iq, seg))
        except queue.Full:
            self.lost_blocks += 1
            self._gap = True
            return
        self._gap, self._center = False, center

    def _free(self) -> int:
        try:
            return shutil.disk_usage(self.path.parent).free
        except OSError:
            return 1 << 62

    def _run(self):
        w, last = self.writer, time.monotonic()
        try:
            if self._free() < MIN_FREE_BYTES:
                raise OSError("disco quase cheio")
            while True:
                item = self._q.get()
                if item is None:
                    break
                iq, seg = item
                if seg is not None:
                    w.add_segment(*seg)
                w.write(iq)
                if time.monotonic() - last >= FLUSH_SECONDS:
                    last = time.monotonic()
                    w.flush()
                    if self._free() < MIN_FREE_BYTES:
                        raise OSError("disco quase cheio")
        except (OSError, ValueError) as e:
            self.error = str(e) or type(e).__name__
            log.error("Gravação IQ interrompida: %s", e)
        try:
            w.info["lost_blocks"] = self.lost_blocks
            w.close()
        except (OSError, ValueError) as e:
            self.error = self.error or str(e)
        if self.error and self.on_stop is not None:
            self.on_stop(self.error)

    def request_stop(self):
        """Encerra sem esperar: o que está na fila ainda é gravado pela thread de escrita."""
        if self._closing:
            return
        self._closing = True
        while True:
            try:
                self._q.put(None, timeout=0.2)
                return
            except queue.Full:
                if not self._thread.is_alive():
                    return

    def close(self, timeout: float = 15.0):
        self.request_stop()
        self._thread.join(timeout=timeout)


def save_timeshift(ts, path: Path, info: dict | None = None, now: float | None = None) -> float:
    """Salva o que está no buffer do Voltar no tempo. Retorna os segundos gravados.

    Roda fora da thread de DSP, com a recepção continuando: lê do mais antigo para o mais novo e
    descarta o pedaço que tiver sido sobrescrito durante a leitura.
    """
    now = time.time() if now is None else now
    end = ts.written
    centers = list(ts.centers())
    pos = ts.oldest()
    if end - pos <= 0:
        return 0.0
    w = SessionWriter(path, ts.sample_rate, 8, info)
    try:
        step, expected, center = ts.sample_rate // 4, -1, None
        while pos < end:
            raw = ts.read_raw(pos, min(step, end - pos))
            if raw is None or pos < ts.oldest():   # a recepção já escreveu por cima desta parte
                pos = ts.oldest() + step
                continue
            nxt = min((s for s, _c in centers if s > pos), default=end)
            raw = raw[:max(1, min(len(raw), nxt - pos))]
            c = [cc for s, cc in centers if s <= pos] or [centers[0][1]]
            if pos != expected or c[-1] != center:
                w.add_segment(now - (end - pos) / ts.sample_rate, c[-1])
                center = c[-1]
            w.write_raw((raw.astype(np.int16) + 128).astype(np.uint8).tobytes())
            pos += len(raw)
            expected = pos
        return w.samples / ts.sample_rate
    finally:
        w.close()


class SessionReader:
    """Lê WAV IQ comum, RF64 e sessões PT2VHF; acesso por posição, em amostras."""

    def __init__(self, path: str):
        self.path = str(path)
        self.f = open(path, "rb")
        try:
            self._parse()
        except (struct.error, ValueError):
            self.f.close()
            raise ValueError("Arquivo inválido: não é um WAV IQ") from None
        except Exception:
            self.f.close()
            raise

    def _parse(self):
        f = self.f
        f.seek(0, 2)
        size = f.tell()
        f.seek(0)
        riff, _n, wave = struct.unpack("<4sI4s", f.read(12))
        if riff not in (b"RIFF", b"RF64", b"BW64") or wave != b"WAVE":
            raise ValueError
        fmt, data, ds_data, meta = None, None, None, None
        while f.tell() + 8 <= size:
            tag, n = struct.unpack("<4sI", f.read(8))
            at = f.tell()
            if tag == b"ds64":
                _riff, ds_data = struct.unpack("<QQ", f.read(16))
            elif tag == b"fmt ":
                fmt = struct.unpack("<HHIIHH", f.read(16))
            elif tag == b"pt2v":
                got = self._load_meta(f.read(min(n, 64 * 1024 * 1024)))
                meta = got or meta      # o bloco final, completo, vale mais que o reservado
            elif tag == b"data":
                if n == 0xFFFFFFFF and ds_data is not None:
                    n = ds_data
                n = min(n, size - at)
                if n == 0 and riff == b"RIFF" and meta is None:
                    n = size - at       # gravação interrompida por outro programa
                data = (at, n)
            f.seek(at + n + (n & 1))
        if fmt is None or data is None:
            raise ValueError
        code, self.channels, self.sample_rate, _br, _al, self.bits = fmt
        if self.channels != 2:
            raise SessionError("O WAV IQ precisa ter 2 canais (I/Q)")
        self.float = code == 3 and self.bits == 32
        if self.bits not in (8, 16, 32) or code not in (1, 3, 0xFFFE) or (code == 3 and self.bits != 32):
            raise SessionError("Formato WAV não suportado")
        self.frame = 2 * self.bits // 8
        self.offset = data[0]
        self.samples = data[1] // self.frame
        self.meta = meta or {}
        self.segments = self._valid_segments(self.meta.get("segments"))
        self._starts = [s[0] for s in self.segments]

    @staticmethod
    def _load_meta(raw: bytes) -> dict | None:
        try:
            d = json.loads(raw.decode("utf-8"))
        except ValueError:
            return None
        return d if isinstance(d, dict) and d.get("format") == FORMAT else None

    def _valid_segments(self, segs) -> list[tuple[int, float, float]]:
        out: list[tuple[int, float, float]] = []
        for s in segs if isinstance(segs, list) else []:
            try:
                pos, when, center = int(s[0]), float(s[1]), float(s[2])
            except (TypeError, ValueError, IndexError):
                continue
            if 0 <= pos < self.samples and (not out or pos > out[-1][0]):
                out.append((pos, when, center))
        if out and out[0][0] != 0:
            out[0] = (0, out[0][1] - out[0][0] / self.sample_rate, out[0][2])
        return out

    def segment_index(self, pos: int) -> int:
        return max(0, bisect.bisect_right(self._starts, pos) - 1)

    def time_at(self, pos: int) -> float | None:
        """Horário original (Unix) da amostra, ou None se o arquivo não o traz."""
        if not self.segments:
            return None
        s, when, _c = self.segments[self.segment_index(pos)]
        return when + (pos - s) / self.sample_rate

    def read(self, pos: int, n: int) -> np.ndarray:
        n = max(0, min(n, self.samples - pos))
        self.f.seek(self.offset + pos * self.frame)
        raw = self.f.read(n * self.frame)
        raw = raw[:len(raw) // self.frame * self.frame]
        if self.bits == 8:
            a = (np.frombuffer(raw, np.uint8).astype(np.float32) - 127.5) / 128
        elif self.bits == 16:
            a = np.frombuffer(raw, "<i2").astype(np.float32) / 32768
        elif self.float:
            a = np.frombuffer(raw, "<f4")
        else:
            a = np.frombuffer(raw, "<i4").astype(np.float32) / 2 ** 31
        return (a[0::2] + 1j * a[1::2]).astype(np.complex64)

    def close(self):
        self.f.close()


class SessionError(Exception):
    """Arquivo reconhecido, mas que não dá para reproduzir."""
