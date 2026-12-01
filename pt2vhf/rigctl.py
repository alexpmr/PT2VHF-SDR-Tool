"""Controle CAT seguro do SDR via daemon Hamlib rigctld (TCP, padrão 4532).

Comandos não incluem PTT/transmissão. Requer servidor rigctld externo ativo.
"""
from __future__ import annotations

import math
import socket


class RigCtlError(RuntimeError):
    pass


SDR_TO_HAMLIB = {"NFM": "FM", "WFM": "WFM", "AM": "AM", "USB": "USB",
                 "LSB": "LSB", "CW": "CW", "DSB": "DSB"}
HAMLIB_TO_SDR = {"FM": "NFM", "FMN": "NFM", "WFM": "WFM",
                 "AM": "AM", "USB": "USB", "LSB": "LSB",
                 "CW": "CW", "CWR": "CW", "DSB": "DSB"}


class RigCtlClient:
    def __init__(self, host: str = "127.0.0.1", port: int = 4532, timeout: float = 1.5,
                 persistent: bool = False):
        if not host.strip():
            raise ValueError("Host CAT vazio")
        if not 1 <= int(port) <= 65535:
            raise ValueError("Porta CAT inválida")
        self.host, self.port, self.timeout = host.strip(), int(port), float(timeout)
        # persistent=True: uma conexão para vários comandos (sincronização contínua);
        # reconecta uma vez se o rigctld derrubar a conexão.
        self.persistent = bool(persistent)
        self._sock = None
        self._file = None

    def close(self):
        f, s = self._file, self._sock
        self._file = self._sock = None
        for obj in (f, s):
            if obj is not None:
                try:
                    obj.close()
                except OSError:
                    pass

    def _connect(self):
        sock = socket.create_connection((self.host, self.port), timeout=self.timeout)
        sock.settimeout(self.timeout)
        return sock, sock.makefile("r", encoding="ascii", errors="replace", newline="\n")

    def _cmd(self, line: str) -> list[str]:
        if "\n" in line or "\r" in line or len(line) > 160:
            raise ValueError("Comando CAT inválido")
        if not self.persistent:
            sock, f = self._connect()
            with sock, f:
                rows, _complete = self._exchange(sock, f, line)
            return self._check(rows)
        for attempt in (0, 1):
            if self._sock is None:
                self._sock, self._file = self._connect()
            try:
                rows, complete = self._exchange(self._sock, self._file, line)
            except OSError:
                self.close()
                if attempt:
                    raise
                continue
            if not complete:  # resposta truncada: não reaproveita a conexão
                self.close()
            return self._check(rows)
        raise RigCtlError("Sem resposta do rigctld")  # pragma: no cover

    @staticmethod
    def _exchange(sock, f, line: str) -> tuple[list[str], bool]:
        sock.sendall((line + "\n").encode("ascii", errors="strict"))
        rows: list[str] = []
        for _ in range(5):
            try:
                value = f.readline()
            except TimeoutError:
                return rows, False
            if not value:
                if not rows:
                    raise ConnectionResetError("rigctld fechou a conexão")
                return rows, False
            value = value.strip()
            if value:
                rows.append(value)
            if value.startswith("RPRT "):
                return rows, True
            if line == "f" and rows:
                return rows, True
            if line == "m" and len(rows) >= 2:
                return rows, True
        return rows, False

    @staticmethod
    def _check(rows: list[str]) -> list[str]:
        if any(x.startswith("RPRT -") for x in rows):
            raise RigCtlError("Hamlib: " + ", ".join(rows))
        if not rows:
            raise RigCtlError("Sem resposta do rigctld")
        return rows

    def read(self) -> tuple[float, str]:
        f = self._cmd("f")[0]
        try:
            hz = float(f)
        except ValueError as exc:
            raise RigCtlError("Resposta de frequência inválida: " + f) from exc
        if not (math.isfinite(hz) and 1_000 <= hz <= 10e9):
            raise RigCtlError("Frequência CAT fora do intervalo")
        rows = self._cmd("m")
        mode = rows[0].upper()
        return hz, HAMLIB_TO_SDR.get(mode, "")

    def write(self, hz: float, sdr_mode: str) -> None:
        mode = SDR_TO_HAMLIB.get(sdr_mode)
        if mode is None:
            raise ValueError(f"Modo {sdr_mode} não suportado pelo rigctld")
        self.set_freq(hz)
        self._cmd(f"M {mode} 0")

    def set_freq(self, hz: float) -> None:
        if not math.isfinite(hz) or not 1_000 <= hz <= 10e9:
            raise ValueError("Frequência CAT inválida")
        self._cmd(f"F {int(round(hz))}")

    def set_mode(self, sdr_mode: str) -> bool:
        """Envia o modo; False quando o modo do SDR não tem equivalente Hamlib."""
        mode = SDR_TO_HAMLIB.get(sdr_mode)
        if mode is None:
            return False
        self._cmd(f"M {mode} 0")
        return True
