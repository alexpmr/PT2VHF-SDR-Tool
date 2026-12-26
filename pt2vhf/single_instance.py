"""Uma cópia só do programa (mesmo mecanismo do PT2VHF SAT Tool).

A primeira cópia escuta num canal local (pipe nomeado no Windows, socket local no Linux/macOS). Ao abrir de novo,
a segunda cópia avisa a primeira, que volta para a frente, e sai. Evita disputa do RTL-SDR, da porta serial do CAT
e da porta do painel web. A cópia antiga larga o canal ao sair do laço de eventos, para a versão nova poder abrir.
"""
from __future__ import annotations

import getpass
import re
import time

from PySide6.QtNetwork import QLocalServer, QLocalSocket

BASE_NAME = "PT2VHF_SDR_Tool_Instance"
MESSAGE = b"show\n"


def server_name(suffix: str | None = None) -> str:
    """Nome por usuário: duas contas no mesmo computador não se bloqueiam."""
    try:
        user = suffix if suffix is not None else getpass.getuser()
    except Exception:
        user = ""
    user = re.sub(r"[^A-Za-z0-9_.-]", "_", str(user))[:40]
    return f"{BASE_NAME}_{user}" if user else BASE_NAME


def notify_running(name: str, timeout_ms: int = 800) -> bool:
    """True quando outra cópia está aberta; a própria conexão é o pedido para ela vir para a frente.

    Não depende de mandar dados: no Windows, o que fica no pipe quando o cliente desconecta logo é descartado.
    Espera a cópia aberta encerrar a conexão (sinal de que já atendeu), sem passar de ``timeout_ms``.
    """
    sock = QLocalSocket()
    sock.connectToServer(name)
    if not sock.waitForConnected(timeout_ms):
        return False
    sock.write(MESSAGE)
    sock.flush()
    if sock.state() == QLocalSocket.ConnectedState:
        sock.waitForDisconnected(timeout_ms)
    sock.abort()
    return True


class SingleInstance:
    """Guarda o servidor local da primeira cópia; ``on_activate`` traz a janela para a frente."""

    def __init__(self, name: str | None = None):
        self.name = name or server_name()
        self.server: QLocalServer | None = None
        self.on_activate = None

    def acquire(self, wait_s: float = 0.0) -> bool:
        """True se esta é a cópia principal; False se outra cópia aberta foi avisada."""
        deadline = time.monotonic() + max(0.0, wait_s)
        while True:
            if notify_running(self.name):
                if time.monotonic() >= deadline:
                    return False
                time.sleep(0.5)           # OTA: a cópia antiga ainda está fechando
                continue
            server = QLocalServer()
            if not server.listen(self.name):
                # socket órfão (Linux/macOS depois de travar) ou corrida com outra cópia abrindo junto
                if notify_running(self.name):
                    return False
                QLocalServer.removeServer(self.name)
                if not server.listen(self.name):
                    return True           # sem canal local: não impede o programa de abrir
            server.newConnection.connect(self._incoming)
            self.server = server
            return True

    def _incoming(self):
        while self.server is not None and self.server.hasPendingConnections():
            sock = self.server.nextPendingConnection()
            if callable(self.on_activate):
                self.on_activate()
            sock.disconnected.connect(sock.deleteLater)
            sock.disconnectFromServer()          # avisa a segunda cópia que já foi atendida

    def release(self):
        if self.server is not None:
            self.server.close()
            self.server = None


def bring_to_front(window):
    """Restaura (se minimizada), mostra e ativa a janela principal."""
    try:
        from PySide6.QtCore import Qt
        state = window.windowState()
        if state & Qt.WindowMinimized:
            window.setWindowState((state & ~Qt.WindowMinimized) | Qt.WindowActive)
        window.show()
        window.raise_()
        window.activateWindow()
    except Exception:
        pass
