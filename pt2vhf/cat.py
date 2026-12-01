"""Controle CAT de um rádio físico, somente recepção (nunca aciona PTT).

Back-ends:
  - ``rigctld``  : Hamlib rigctld por TCP (qualquer rádio suportado pelo Hamlib).
  - ``kenwood``  : serial/USB nativo, protocolo texto Kenwood/Elecraft (``FA`` com 11 dígitos).
  - ``yaesu``    : serial/USB nativo, CAT texto Yaesu atual (FT-991/FT-710/FTDX10/FT-891,
                   ``FA`` com 9 dígitos, ``MD0x``).
  - ``icom``     : serial/USB nativo, Icom CI-V (endereço do rádio configurável).

Política de segurança: cada back-end só monta comandos de leitura/ajuste de
frequência e modo. Não existe função de transmissão (Kenwood/Yaesu ``TX``,
Icom ``1C 00``), e a porta serial é aberta com RTS e DTR desligados porque
muitas interfaces USB usam essas linhas para PTT ou manipulação de CW.

``CatSync`` roda numa thread própria: lê o rádio periodicamente e, conforme a
direção escolhida, sintoniza o SDR (rádio → SDR), envia a sintonia do SDR ao
rádio (SDR → rádio) ou os dois (bidirecional). A interface só troca mensagens
por fila; nenhum widget Qt é tocado fora da thread principal.
"""
from __future__ import annotations

import logging
import math
import queue
import re
import threading
import time

from .rigctl import RigCtlClient

log = logging.getLogger(__name__)

MIN_HZ, MAX_HZ = 1_000.0, 10e9

BACKENDS = {
    "rigctld": "Hamlib rigctld (TCP)",
    "kenwood": "Serial/USB · Kenwood / Elecraft",
    "yaesu": "Serial/USB · Yaesu (FT-991, FT-710, FTDX10, FT-891)",
    "icom": "Serial/USB · Icom CI-V",
}
DIRECTIONS = {
    "both": "Bidirecional (rádio ⇄ SDR)",
    "radio_to_sdr": "Rádio → SDR (seguir o rádio)",
    "sdr_to_radio": "SDR → rádio (rádio segue o SDR)",
}
ICOM_ADDRESSES = {  # endereços CI-V de fábrica mais comuns
    "IC-7300": 0x94, "IC-705": 0xA4, "IC-9700": 0xA2, "IC-7610": 0x98,
    "IC-7100": 0x88, "IC-7851": 0x8E, "IC-R8600": 0x96, "IC-905": 0xAC,
}
SERIAL_BAUDS = (4800, 9600, 19200, 38400, 57600, 115200)


class CatError(RuntimeError):
    pass


def _check_hz(hz: float) -> float:
    hz = float(hz)
    if not (math.isfinite(hz) and MIN_HZ <= hz <= MAX_HZ):
        raise CatError("Frequência CAT fora do intervalo")
    return hz


# ---------------------------------------------------------------- transporte serial
def list_serial_ports() -> list[tuple[str, str]]:
    """[(porta, descrição)] — vazio se o pyserial não estiver disponível."""
    try:
        from serial.tools import list_ports
    except ImportError:
        return []
    out = []
    for p in sorted(list_ports.comports(), key=lambda x: x.device):
        out.append((p.device, f"{p.device} — {p.description}" if p.description else p.device))
    return out


def open_serial(port: str, baud: int, timeout: float = 0.5):
    """Abre a porta com RTS/DTR desligados (evita PTT/CW em interfaces USB)."""
    if not str(port).strip():
        raise CatError("Porta serial CAT não informada")
    try:
        import serial
    except ImportError as exc:  # pragma: no cover - dependência do pacote
        raise CatError("pyserial não está instalado") from exc
    ser = serial.Serial()
    ser.port = str(port).strip()
    ser.baudrate = int(baud)
    ser.bytesize = serial.EIGHTBITS
    ser.parity = serial.PARITY_NONE
    ser.stopbits = serial.STOPBITS_ONE
    ser.timeout = timeout
    ser.write_timeout = timeout
    ser.rtscts = False
    ser.dsrdtr = False
    ser.xonxoff = False
    ser.rts = False  # aplicados na abertura: a linha não sobe nem por um instante
    ser.dtr = False
    try:
        ser.open()
    except (serial.SerialException, OSError, ValueError) as exc:
        raise CatError(f"Não foi possível abrir {port}: {exc}") from exc
    return ser


# ---------------------------------------------------------------- back-ends
class RigctldBackend:
    name = "rigctld"

    def __init__(self, host: str = "127.0.0.1", port: int = 4532, timeout: float = 1.5):
        self.client = RigCtlClient(host, port, timeout, persistent=True)
        self.description = f"rigctld {self.client.host}:{self.client.port}"

    def read(self) -> tuple[float, str]:
        return self.client.read()

    def set_freq(self, hz: float) -> None:
        self.client.set_freq(_check_hz(hz))

    def set_mode(self, mode: str) -> bool:
        return self.client.set_mode(mode)

    def close(self):
        self.client.close()


class _TextSerialBackend:
    """Kenwood/Elecraft e Yaesu: comandos ASCII terminados em ';'."""

    name = "kenwood"
    digits = 11
    mode_read_cmd = "MD;"
    mode_re = re.compile(r"MD([0-9])")
    to_sdr = {"1": "LSB", "2": "USB", "3": "CW", "4": "NFM", "5": "AM", "7": "CW"}
    from_sdr = {"LSB": "1", "USB": "2", "CW": "3", "NFM": "4", "AM": "5"}
    mode_write_fmt = "MD{};"
    ALLOWED = ("FA", "MD")  # nenhum comando de transmissão (TX/RX/KY/...)

    def __init__(self, transport, description: str = ""):
        self.t = transport
        self.description = description or self.name
        self._buf = b""

    def _send(self, cmd: str) -> None:
        if not cmd.endswith(";") or cmd[:2] not in self.ALLOWED or len(cmd) > 24:
            raise CatError("Comando CAT recusado")
        self.t.write(cmd.encode("ascii"))

    def _reply(self, prefix: str, timeout: float = 1.0) -> str:
        deadline = time.monotonic() + timeout
        while True:
            while b";" in self._buf:
                raw, self._buf = self._buf.split(b";", 1)
                msg = raw.decode("ascii", errors="replace").strip()
                if msg == "?":
                    raise CatError("O rádio recusou o comando CAT (?;)")
                if msg.startswith(prefix):
                    return msg
                # mensagens de "auto information" ou ecos são ignoradas
            if time.monotonic() > deadline:
                raise CatError("Sem resposta do rádio (confira porta, velocidade e o menu CAT)")
            chunk = self.t.read(64)
            if chunk:
                self._buf = (self._buf + chunk)[-512:]

    def _query(self, cmd: str, prefix: str) -> str:
        self._buf = b""
        reset = getattr(self.t, "reset_input_buffer", None)
        if reset:
            reset()
        self._send(cmd)
        return self._reply(prefix)

    def read(self) -> tuple[float, str]:
        msg = self._query("FA;", "FA")
        m = re.fullmatch(r"FA(\d{6,12})", msg)
        if not m:
            raise CatError("Resposta de frequência inválida: " + msg)
        hz = _check_hz(int(m.group(1)))
        mode = ""
        try:
            mm = self.mode_re.fullmatch(self._query(self.mode_read_cmd, "MD"))
            if mm:
                mode = self.to_sdr.get(mm.group(1), "")
        except CatError:
            mode = ""  # alguns rádios não respondem MD em certos estados; a frequência basta
        return float(hz), mode

    def set_freq(self, hz: float) -> None:
        value = int(round(_check_hz(hz)))
        if value >= 10 ** self.digits:
            raise CatError("Frequência acima do alcance do protocolo CAT do rádio")
        self._send(f"FA{value:0{self.digits}d};")

    def set_mode(self, mode: str) -> bool:
        code = self.from_sdr.get(mode)
        if code is None:
            return False
        self._send(self.mode_write_fmt.format(code))
        return True

    def close(self):
        try:
            self.t.close()
        except Exception:  # noqa: BLE001
            pass


class KenwoodBackend(_TextSerialBackend):
    name = "kenwood"


class YaesuBackend(_TextSerialBackend):
    name = "yaesu"
    digits = 9
    mode_read_cmd = "MD0;"
    mode_re = re.compile(r"MD0([0-9A-F])")
    to_sdr = {"1": "LSB", "2": "USB", "3": "CW", "7": "CW", "4": "NFM", "B": "NFM",
              "A": "NFM", "F": "NFM", "5": "AM", "D": "AM", "8": "LSB", "C": "USB"}
    from_sdr = {"LSB": "1", "USB": "2", "CW": "3", "NFM": "4", "AM": "5"}
    mode_write_fmt = "MD0{};"


def _bcd_le(value: int, nbytes: int = 5) -> bytes:
    out = bytearray()
    for _ in range(nbytes):
        lo = value % 10
        value //= 10
        hi = value % 10
        value //= 10
        out.append((hi << 4) | lo)
    if value:
        raise CatError("Frequência acima do alcance CI-V")
    return bytes(out)


def _from_bcd_le(data: bytes) -> int:
    hz, mult = 0, 1
    for b in data:
        lo, hi = b & 0x0F, b >> 4
        if lo > 9 or hi > 9:
            raise CatError("Frequência CI-V inválida")
        hz += lo * mult + hi * mult * 10
        mult *= 100
    return hz


class IcomBackend:
    """Icom CI-V: FE FE <rádio> <controlador> <cmd> [dados] FD."""

    name = "icom"
    CTRL = 0xE0
    ALLOWED = (0x03, 0x04, 0x05, 0x06)  # ler/ajustar frequência e modo; 0x1C (PTT) não existe aqui
    TO_SDR = {0x00: "LSB", 0x01: "USB", 0x02: "AM", 0x03: "CW", 0x05: "NFM", 0x06: "WFM", 0x07: "CW"}
    FROM_SDR = {"LSB": 0x00, "USB": 0x01, "AM": 0x02, "CW": 0x03, "NFM": 0x05, "WFM": 0x06}

    def __init__(self, transport, address: int = 0x94, description: str = ""):
        if not 0x01 <= int(address) <= 0xDF:
            raise CatError("Endereço CI-V inválido")
        self.t = transport
        self.addr = int(address)
        self.description = description or f"CI-V {self.addr:02X}h"
        self._buf = b""

    def _frame(self, cmd: int, data: bytes = b"") -> bytes:
        if cmd not in self.ALLOWED:
            raise CatError("Comando CI-V recusado")
        return bytes((0xFE, 0xFE, self.addr, self.CTRL, cmd)) + data + b"\xFD"

    def _transact(self, cmd: int, data: bytes = b"", timeout: float = 1.0) -> bytes:
        reset = getattr(self.t, "reset_input_buffer", None)
        if reset:
            reset()
        self._buf = b""
        self.t.write(self._frame(cmd, data))
        deadline = time.monotonic() + timeout
        while True:
            while b"\xFD" in self._buf:
                raw, self._buf = self._buf.split(b"\xFD", 1)
                start = raw.rfind(b"\xFE\xFE")
                if start < 0:
                    continue
                body = raw[start + 2:]
                if len(body) < 3:
                    continue
                to, frm, rcmd, payload = body[0], body[1], body[2], body[3:]
                if frm == self.CTRL or to != self.CTRL or frm != self.addr:
                    continue  # eco do próprio comando (barramento CI-V) ou transceive
                if rcmd == 0xFA:
                    raise CatError("O rádio recusou o comando CI-V (NG)")
                if rcmd == 0xFB:
                    return b""
                if rcmd == cmd:
                    return payload
            if time.monotonic() > deadline:
                raise CatError("Sem resposta CI-V (confira porta, velocidade e endereço)")
            chunk = self.t.read(64)
            if chunk:
                self._buf = (self._buf + chunk)[-512:]

    def read(self) -> tuple[float, str]:
        data = self._transact(0x03)
        if len(data) < 4:
            raise CatError("Resposta de frequência CI-V incompleta")
        hz = _check_hz(_from_bcd_le(data[:5]))
        mode = ""
        try:
            m = self._transact(0x04)
            if m:
                mode = self.TO_SDR.get(m[0], "")
        except CatError:
            mode = ""
        return float(hz), mode

    def set_freq(self, hz: float) -> None:
        self._transact(0x05, _bcd_le(int(round(_check_hz(hz)))))

    def set_mode(self, mode: str) -> bool:
        code = self.FROM_SDR.get(mode)
        if code is None:
            return False
        self._transact(0x06, bytes((code,)))
        return True

    def close(self):
        try:
            self.t.close()
        except Exception:  # noqa: BLE001
            pass


def make_backend(opts: dict):
    """Cria o back-end a partir das opções da interface/configuração."""
    kind = opts.get("backend", "rigctld")
    if kind == "rigctld":
        return RigctldBackend(str(opts.get("host", "127.0.0.1")), int(opts.get("port", 4532)))
    port, baud = str(opts.get("serial_port", "")), int(opts.get("baud", 9600))
    if kind in ("kenwood", "yaesu"):
        cls = KenwoodBackend if kind == "kenwood" else YaesuBackend
        return cls(open_serial(port, baud), f"{BACKENDS[kind]} em {port} {baud} bps")
    if kind == "icom":
        addr = int(opts.get("civ_address", 0x94))
        return IcomBackend(open_serial(port, baud), addr, f"Icom CI-V {addr:02X}h em {port} {baud} bps")
    raise CatError(f"Back-end CAT desconhecido: {kind}")


# ---------------------------------------------------------------- sincronização
class CatSync:
    """Sincroniza frequência (e opcionalmente modo) entre rádio e SDR.

    - Uma thread própria fala com o rádio; ``update_sdr`` é chamada pela UI
      com a sintonia atual do SDR; a UI consome ``events`` na thread principal:
        ("tune", hz, modo)    -> sintonizar o SDR
        ("status", texto)     -> mensagem informativa
        ("error", texto)      -> falha (a thread tenta reconectar sozinha)
        ("radio", hz, modo)   -> última leitura do rádio
    - Rádio e SDR mudando ao mesmo tempo: o rádio prevalece (é o controle físico).
    - Depois de pedir ao SDR para sintonizar, o controlador espera a UI confirmar
      a nova sintonia antes de considerar mudanças do lado do SDR, para não
      devolver ao rádio a frequência antiga.
    """

    def __init__(self, backend_factory, direction: str = "both", sync_mode: bool = True,
                 interval: float = 0.5, freq_tol: float = 10.0, pending_timeout: float = 2.0):
        if direction not in DIRECTIONS:
            raise ValueError(direction)
        self.factory = backend_factory
        self.direction = direction
        self.sync_mode = bool(sync_mode)
        self.interval = max(0.1, float(interval))
        self.freq_tol = float(freq_tol)
        self.pending_timeout = float(pending_timeout)
        self.events: queue.Queue = queue.Queue(maxsize=256)
        self._lock = threading.Lock()
        self._sdr: tuple[float, str] | None = None
        self._backend = None
        self._thread: threading.Thread | None = None
        self._stop = threading.Event()
        self._manual: queue.Queue = queue.Queue(maxsize=4)
        self.auto = True   # False: só atende ações manuais (ler/enviar uma vez)
        self.busy = False
        self.reset()

    def reset(self):
        self.last_radio: tuple[float, str] | None = None
        self.synced: tuple[float, str] | None = None
        # (hz esperado no SDR, prazo, hz do SDR quando o pedido saiu)
        self._pending: tuple[float, float, float | None] | None = None

    # ---- chamadas da UI (thread principal)
    def update_sdr(self, hz: float, mode: str):
        with self._lock:
            self._sdr = (float(hz), str(mode))

    def request(self, action: str):
        """Ação manual: 'read' (rádio → SDR) ou 'write' (SDR → rádio)."""
        try:
            self._manual.put_nowait(action)
            self.busy = True
        except queue.Full:
            pass

    @property
    def running(self) -> bool:
        return self._thread is not None and self._thread.is_alive()

    def start(self):
        if self.running:
            return
        self._stop.clear()
        self._thread = threading.Thread(target=self._loop, daemon=True, name="pt2vhf-cat-sync")
        self._thread.start()

    def stop(self, wait: float = 2.0):
        self._stop.set()
        try:
            self._manual.put_nowait(None)  # acorda a thread
        except queue.Full:
            pass
        t = self._thread
        if t is not None and t is not threading.current_thread():
            t.join(timeout=wait)
        self._thread = None
        self._close_backend()

    # ---- núcleo (também usado diretamente pelos testes)
    def _emit(self, *event):
        try:
            self.events.put_nowait(event)
        except queue.Full:
            pass

    def _close_backend(self):
        b, self._backend = self._backend, None
        if b is not None:
            try:
                b.close()
            except Exception:  # noqa: BLE001
                pass

    def _ensure_backend(self):
        if self._backend is None:
            self._backend = self.factory()
            self._emit("status", "CAT conectado: " + getattr(self._backend, "description", "rádio"))
        return self._backend

    def _sdr_state(self):
        with self._lock:
            return self._sdr

    def _differs(self, a: tuple[float, str] | None, b: tuple[float, str] | None) -> bool:
        if a is None or b is None:
            return a is not b
        if abs(a[0] - b[0]) > self.freq_tol:
            return True
        return self.sync_mode and bool(a[1]) and bool(b[1]) and a[1] != b[1]

    def _to_sdr(self, radio: tuple[float, str], now: float):
        hz, mode = radio
        self._emit("tune", hz, mode if self.sync_mode else "")
        sdr = self._sdr_state()
        self._pending = (hz, now + self.pending_timeout, sdr[0] if sdr else None)
        self.synced = radio

    def _to_radio(self, backend, sdr: tuple[float, str]):
        hz, mode = sdr
        backend.set_freq(hz)
        sent_mode = self.last_radio[1] if self.last_radio else ""
        if self.sync_mode and mode and (self.last_radio is None or mode != self.last_radio[1]):
            if backend.set_mode(mode):
                sent_mode = mode
        self.last_radio = (hz, sent_mode)
        self.synced = (hz, mode)

    def step(self, now: float | None = None, manual: str | None = None):
        """Um ciclo de sincronização. Exceções do rádio sobem para o chamador."""
        now = time.monotonic() if now is None else now
        backend = self._ensure_backend()
        sdr = self._sdr_state()
        if manual == "write":
            if sdr is None:
                raise CatError("Sintonia do SDR ainda desconhecida")
            self._to_radio(backend, sdr)
            self._emit("status", f"SDR → rádio: {sdr[0] / 1e6:.6f} MHz. PTT não foi acionado.")
            return
        radio = backend.read()
        self._emit("radio", radio[0], radio[1])
        if manual == "read":
            self.last_radio = radio
            self._to_sdr(radio, now)
            return
        # Esperando a UI aplicar a última sintonia vinda do rádio?
        if self._pending is not None and sdr is not None:
            want, deadline, before = self._pending
            if abs(sdr[0] - want) <= self.freq_tol:
                self._pending = None
                self.synced = (sdr[0], sdr[1])
            elif before is not None and abs(sdr[0] - before) > self.freq_tol:
                # A UI aplicou e o operador já mexeu no SDR de novo: vale a mudança dele.
                self._pending = None
            elif now >= deadline:
                # O SDR não aceitou (fora da faixa, varredura...): não devolve ao rádio.
                self._pending = None
                self.synced = sdr
        radio_changed = self.last_radio is None or self._differs(radio, self.last_radio)
        first = self.last_radio is None
        self.last_radio = radio
        r2s = self.direction in ("both", "radio_to_sdr")
        s2r = self.direction in ("both", "sdr_to_radio")
        if first:
            if r2s:
                self._to_sdr(radio, now)
            elif s2r and sdr is not None:
                self._to_radio(backend, sdr)
            return
        if radio_changed and r2s:
            self._to_sdr(radio, now)
            return
        if s2r and self._pending is None and sdr is not None and self._differs(sdr, self.synced):
            self._to_radio(backend, sdr)

    def _loop(self):
        backoff = 0.0
        while not self._stop.is_set():
            manual = None
            try:
                manual = self._manual.get(timeout=backoff or self.interval)
            except queue.Empty:
                pass
            if self._stop.is_set():
                break
            if manual is None and not self.auto:
                continue
            try:
                self.step(manual=manual)
                backoff = 0.0
            except Exception as exc:  # noqa: BLE001 - rádio desligado, porta ocupada, rede...
                self._emit("error", str(exc) or exc.__class__.__name__)
                self._close_backend()
                self.reset()
                backoff = 2.0 if self.auto else 0.0
            finally:
                if manual is not None and self._manual.empty():
                    self.busy = False
        self._close_backend()
