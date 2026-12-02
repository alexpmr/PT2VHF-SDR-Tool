"""Tela "Apoie o projeto" (PT2VHF Support): contribuição voluntária por Pix, Buy Me a Coffee e
GitHub Sponsors.

O programa é e continua 100% gratuito: esta tela não libera nem bloqueia nenhuma função. Ela só
mostra os meios que vierem da configuração assinada e validada por ``pt2vhf.support``. Regras:

* nada é consultado até a tela ser aberta; a consulta roda em segundo plano (thread do serviço)
  e a tela só acompanha o resultado por um QTimer na thread da interface;
* todo dado recebido entra como texto puro (``Qt.PlainText``), nunca como HTML ou link ativo;
* os links são conferidos de novo pelo serviço na hora de abrir e vão para o navegador padrão;
* o botão de copiar usa o código Pix guardado em memória, não o texto do campo;
* o aviso sobre o beneficiário fica sempre visível; o programa nunca pede senha, token ou cartão
  e não acompanha nem confirma pagamentos;
* qualquer falha mostra "Contribuições temporariamente indisponíveis" e o resto segue normal.
"""
from __future__ import annotations

import logging

from PySide6.QtCore import QTimer, QUrl, Qt
from PySide6.QtGui import QColor, QDesktopServices, QImage, QPainter, QPixmap
from PySide6.QtWidgets import (QApplication, QDialog, QFrame, QGridLayout, QGroupBox, QHBoxLayout,
                               QLabel, QLineEdit, QPlainTextEdit, QPushButton, QScrollArea,
                               QVBoxLayout, QWidget)

from ..i18n import translate
from ..support import trust, urls

log = logging.getLogger(__name__)

TITLE = "Apoie o projeto"
INTRO = ("Todos os aplicativos PT2VHF são 100% gratuitos, sem publicidade, assinaturas obrigatórias ou "
         "limitações de funcionalidades. Sua contribuição voluntária ajuda a manter a infraestrutura, os "
         "equipamentos de teste e o desenvolvimento de novas funcionalidades.")
LOADING = "Verificando os meios de contribuição..."
UNAVAILABLE = "Contribuições temporariamente indisponíveis. As demais funcionalidades permanecem operacionais."
PIX_TITLE = "Pix — contribuição em reais"
PIX_HINT = "Escolha um valor para gerar o QR Code e o Pix Copia e Cola."
OTHER_AMOUNT = "Outro valor (R$)"
GENERATE = "Gerar Pix"
FREE = "Valor livre"
FREE_LONG = "Valor livre (informado por você no aplicativo do banco)"
MINIMUM = "Mínimo"
MAXIMUM = "máximo"
BENEFICIARY = "Beneficiário esperado:"
AMOUNT = "Valor:"
COPY_PASTE = "Pix Copia e Cola"
COPY = "Copiar código Pix"
HOW_TO = ("Como pagar: abra o aplicativo do seu banco, escolha Pix e leia o QR Code, ou cole o código em "
          "Pix Copia e Cola.")
WARNING = "Antes de confirmar o Pix, confira o nome e os dados do beneficiário apresentados pelo seu banco."
NEVER_ASKS = ("O aplicativo nunca pede senha, token, código de autenticação ou dados de cartão, e não "
              "acompanha nem confirma pagamentos.")
INTERNATIONAL = "contribuição internacional"
ONE_TIME = "contribuição avulsa ou recorrente"
LINKS_NOTE = ("Os links abrem no navegador padrão do sistema. O pagamento é feito no site do serviço, nunca "
              "dentro do aplicativo.")
SITE = "Site oficial"
THANKS = "Obrigado pelo apoio! 73 de PT2VHF"
COPIED = "Código Pix copiado. Copiar não confirma o pagamento: conclua no aplicativo do seu banco."
COPY_FAILED = "Não foi possível copiar. Selecione o código e copie manualmente."
EMPTY = "Informe um valor."
INVALID = "Valor inválido."
OUT_OF_RANGE = "Valor fora da faixa permitida."
CLOSE = "Fechar"
BUTTON = "♥ Apoie o projeto"
MENU = "♥ Apoie o projeto…"
TOOLTIP = "Apoie o projeto: contribuição voluntária. O aplicativo é e continuará gratuito."

# Todo texto fixo da tela e dos botões de acesso; cada um precisa estar no catálogo de idiomas.
TEXTS = (TITLE, INTRO, LOADING, UNAVAILABLE, PIX_TITLE, PIX_HINT, OTHER_AMOUNT, GENERATE, FREE, FREE_LONG,
         MINIMUM, MAXIMUM, BENEFICIARY, AMOUNT, COPY_PASTE, COPY, HOW_TO, WARNING, NEVER_ASKS, INTERNATIONAL,
         ONE_TIME, LINKS_NOTE, SITE, THANKS, COPIED, COPY_FAILED, EMPTY, INVALID, OUT_OF_RANGE, CLOSE, BUTTON,
         MENU, TOOLTIP)

LINK_METHODS = (("github_sponsors", "GitHub Sponsors", INTERNATIONAL),
                ("buy_me_a_coffee", "Buy Me a Coffee", ONE_TIME))
POLL_MS = 300


def brl(amount: str) -> str:
    """"1234.50" (texto decimal vindo do serviço) -> "R$ 1.234,50". Sem ponto flutuante."""
    whole, _, cents = amount.partition(".")
    groups = []
    while len(whole) > 3:
        groups.insert(0, whole[-3:])
        whole = whole[:-3]
    groups.insert(0, whole)
    return "R$ " + ".".join(groups) + "," + (cents + "00")[:2]


def _host(url: str) -> str:
    return url.split("://", 1)[1].split("/", 1)[0]


def qr_pixmap(rows: list[str], target: int = 240) -> QPixmap:
    """Desenha a matriz do QR (com margem de 4 módulos) em preto sobre branco."""
    size = len(rows) + 8
    scale = max(2, target // size)
    image = QImage(size * scale, size * scale, QImage.Format_RGB32)
    image.fill(QColor("white"))
    painter = QPainter(image)
    for y, row in enumerate(rows):
        for x, bit in enumerate(row):
            if bit == "1":
                painter.fillRect((x + 4) * scale, (y + 4) * scale, scale, scale, QColor("black"))
    painter.end()
    return QPixmap.fromImage(image)


class SupportDialog(QDialog):
    def __init__(self, service, language: str = "pt", parent=None, open_url=None):
        super().__init__(parent)
        self._service = service
        self._lang = language
        self._open_url = open_url or self._open_in_browser
        self._payload = ""          # código Pix em memória: é o que o botão de copiar usa
        self._amounts: list[str] = []
        self.setObjectName("supportDialog")
        self.setWindowTitle(self.tr_(TITLE))
        self.setModal(False)
        self.resize(560, 720)
        self._build()
        self._poll = QTimer(self)
        self._poll.setInterval(POLL_MS)
        self._poll.timeout.connect(self._poll_status)
        self.refresh()

    # --- utilidades -------------------------------------------------------------------------
    def tr_(self, text: str) -> str:
        return translate(text, self._lang)

    def _label(self, text: str = "", name: str = "", bold: bool = False) -> QLabel:
        label = QLabel()
        label.setTextFormat(Qt.PlainText)        # nada do que entra aqui vira HTML ou link
        label.setOpenExternalLinks(False)
        label.setWordWrap(True)
        label.setTextInteractionFlags(Qt.TextSelectableByMouse)
        if name:
            label.setObjectName(name)
        if bold:
            font = label.font()
            font.setBold(True)
            label.setFont(font)
        label.setText(text)
        return label

    @staticmethod
    def _open_in_browser(url: str) -> None:
        QDesktopServices.openUrl(QUrl(url, QUrl.StrictMode))   # navegador padrão do sistema

    # --- montagem ---------------------------------------------------------------------------
    def _build(self) -> None:
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        body = QWidget()
        lay = QVBoxLayout(body)
        title = self._label(self.tr_(BUTTON) + " · PT2VHF Support", "supportTitle", bold=True)
        lay.addWidget(title)
        lay.addWidget(self._label(self.tr_(INTRO), "supportIntro"))
        self.status_label = self._label("", "supportStatus", bold=True)
        lay.addWidget(self.status_label)

        self.pix_box = QGroupBox(self.tr_(PIX_TITLE))
        pix = QVBoxLayout(self.pix_box)
        pix.addWidget(self._label(self.tr_(PIX_HINT)))
        self.amount_row = QHBoxLayout()
        self.amount_buttons: list[QPushButton] = []
        self.free_btn = QPushButton(self.tr_(FREE))
        self.free_btn.clicked.connect(lambda: self.generate(None))
        self.amount_row.addWidget(self.free_btn)
        self.amount_row.addStretch(1)
        pix.addLayout(self.amount_row)
        custom = QHBoxLayout()
        custom.addWidget(self._label(self.tr_(OTHER_AMOUNT)))
        self.custom_amount = QLineEdit()
        self.custom_amount.setMaxLength(10)
        self.custom_amount.setPlaceholderText("%s R$ 1,00 · %s R$ 10.000,00" % (self.tr_(MINIMUM), self.tr_(MAXIMUM)))
        self.custom_amount.returnPressed.connect(self._generate_custom)
        custom.addWidget(self.custom_amount, 1)
        self.generate_btn = QPushButton(self.tr_(GENERATE))
        self.generate_btn.clicked.connect(self._generate_custom)
        custom.addWidget(self.generate_btn)
        pix.addLayout(custom)
        self.pix_error = self._label("", "supportPixError")
        self.pix_error.setStyleSheet("color: #ff8080;")
        pix.addWidget(self.pix_error)
        self.beneficiary_label = self._label("", "supportBeneficiary")
        pix.addWidget(self.beneficiary_label)
        self.amount_label = self._label("", "supportAmount")
        pix.addWidget(self.amount_label)
        self.qr_view = self._label("", "supportQr")
        self.qr_view.setWordWrap(False)
        self.qr_view.setAlignment(Qt.AlignCenter)
        pix.addWidget(self.qr_view)
        pix.addWidget(self._label(self.tr_(COPY_PASTE)))
        self.payload_view = QPlainTextEdit()
        self.payload_view.setReadOnly(True)
        self.payload_view.setMaximumHeight(70)
        pix.addWidget(self.payload_view)
        self.copy_btn = QPushButton(self.tr_(COPY))
        self.copy_btn.setEnabled(False)
        self.copy_btn.clicked.connect(self.copy_payload)
        pix.addWidget(self.copy_btn)
        self.copy_feedback = self._label("", "supportCopyFeedback")
        pix.addWidget(self.copy_feedback)
        pix.addWidget(self._label(self.tr_(HOW_TO)))
        lay.addWidget(self.pix_box)

        # Fora do quadro do Pix para continuar visível em qualquer situação.
        self.warning_label = self._label(self.tr_(WARNING), "supportWarning", bold=True)
        lay.addWidget(self.warning_label)
        lay.addWidget(self._label(self.tr_(NEVER_ASKS), "supportNeverAsks"))

        self.links_box = QGroupBox()
        grid = QGridLayout(self.links_box)
        self.links: dict[str, tuple[QPushButton, QLabel]] = {}
        for row, (method, name, note) in enumerate(LINK_METHODS):
            button = QPushButton("%s — %s" % (name, self.tr_(note)))
            button.clicked.connect(lambda _=False, m=method: self.open_link(m))
            host = self._label("", "supportHost_" + method)
            host.setWordWrap(False)
            grid.addWidget(button, row, 0)
            grid.addWidget(host, row, 1)
            self.links[method] = (button, host)
        grid.addWidget(self._label(self.tr_(LINKS_NOTE)), len(LINK_METHODS), 0, 1, 2)
        lay.addWidget(self.links_box)

        site = QHBoxLayout()
        self.site_btn = QPushButton(self.tr_(SITE))
        self.site_btn.clicked.connect(lambda: self.open_link("site"))
        site.addWidget(self.site_btn)
        self.site_host = self._label(_host(trust.SITE_URL), "supportSiteHost")
        self.site_host.setWordWrap(False)
        site.addWidget(self.site_host, 1)
        lay.addLayout(site)
        lay.addWidget(self._label(self.tr_(THANKS), "supportThanks", bold=True))
        lay.addStretch(1)
        scroll.setWidget(body)
        outer.addWidget(scroll)
        close = QPushButton(self.tr_(CLOSE))
        close.clicked.connect(self.close)
        outer.addWidget(close, 0, Qt.AlignRight)

    # --- situação do serviço ----------------------------------------------------------------
    def refresh(self) -> None:
        """Pede a situação ao serviço (não bloqueia: a busca, se houver, roda em segundo plano)."""
        try:
            status = self._service.status()
        except Exception as exc:  # falha segura: a tela mostra indisponível, o programa segue
            log.warning("PT2VHF Support: falha ao consultar a situação (%s)", type(exc).__name__)
            status = {"state": "unavailable", "methods": {}}
        self._apply(status)

    def _poll_status(self) -> None:
        self.refresh()

    def _apply(self, status: dict) -> None:
        state = status.get("state")
        methods = status.get("methods") or {}
        if state == "loading":
            self._show_status(LOADING)
            if not self._poll.isActive():
                self._poll.start()
            return
        self._poll.stop()
        if state != "ok":
            self._show_status(UNAVAILABLE)
            return
        self.status_label.setText("")
        self.status_label.hide()
        pix = methods.get("pix") or {}
        if pix.get("enabled"):
            self._set_amounts(list(pix.get("amounts") or []))
            self.beneficiary_label.setText("%s %s — %s" % (self.tr_(BENEFICIARY), pix["merchant_name"],
                                                           pix["merchant_city"]))
            self.pix_box.show()
        else:
            self._clear_payload()
            self.pix_box.hide()
        any_link = False
        for method, (button, host) in self.links.items():
            entry = methods.get(method) or {}
            enabled = bool(entry.get("enabled")) and isinstance(entry.get("url"), str)
            button.setVisible(enabled)
            host.setVisible(enabled)
            host.setText(_host(entry["url"]) if enabled else "")
            any_link = any_link or enabled
        self.links_box.setVisible(any_link)

    def _show_status(self, text: str) -> None:
        self.status_label.setText(self.tr_(text))
        self.status_label.show()
        self._clear_payload()
        self.pix_box.hide()
        self.links_box.hide()
        for button, host in self.links.values():
            button.hide()
            host.hide()

    def _set_amounts(self, amounts: list[str]) -> None:
        if amounts == self._amounts:
            return
        for button in self.amount_buttons:
            self.amount_row.removeWidget(button)
            button.deleteLater()
        self.amount_buttons = []
        for i, amount in enumerate(amounts):
            button = QPushButton(brl(amount))
            button.clicked.connect(lambda _=False, a=amount: self.generate(a))
            self.amount_row.insertWidget(i, button)
            self.amount_buttons.append(button)
        self._amounts = amounts

    # --- Pix --------------------------------------------------------------------------------
    @property
    def payload(self) -> str:
        return self._payload

    def _generate_custom(self) -> None:
        text = self.custom_amount.text().strip()
        if not text:
            self._clear_payload()
            self.pix_error.setText(self.tr_(EMPTY))
            return
        self.generate(text)

    def generate(self, amount) -> None:
        """Gera o Pix: ``amount`` é o texto digitado / valor sugerido, ou None para valor livre."""
        self.copy_feedback.setText("")
        try:
            result = self._service.pix(amount)
        except ValueError as exc:
            self._clear_payload()
            message = str(exc)
            if message == UNAVAILABLE:
                self.refresh()
                self._show_status(UNAVAILABLE)
            else:
                self.pix_error.setText(self.tr_(message if message in (INVALID, OUT_OF_RANGE) else INVALID))
            return
        except Exception as exc:
            log.warning("PT2VHF Support: falha ao gerar o Pix (%s)", type(exc).__name__)
            self._clear_payload()
            self._show_status(UNAVAILABLE)
            return
        self._payload = result["payload"]
        self.pix_error.setText("")
        self.payload_view.setPlainText(self._payload)
        self.qr_view.setPixmap(qr_pixmap(result["qr"]))
        value = self.tr_(FREE_LONG) if result["amount"] is None else brl(result["amount"])
        self.amount_label.setText("%s %s" % (self.tr_(AMOUNT), value))
        self.beneficiary_label.setText("%s %s — %s" % (self.tr_(BENEFICIARY), result["merchant_name"],
                                                       result["merchant_city"]))
        self.copy_btn.setEnabled(True)

    def _clear_payload(self) -> None:
        self._payload = ""
        self.payload_view.setPlainText("")
        self.qr_view.clear()
        self.amount_label.setText("")
        self.copy_btn.setEnabled(False)

    def copy_payload(self) -> None:
        if not self._payload:
            return
        try:
            QApplication.clipboard().setText(self._payload)   # o código em memória, não o campo
            self.copy_feedback.setText(self.tr_(COPIED))
        except Exception:
            self.copy_feedback.setText(self.tr_(COPY_FAILED))

    # --- links ------------------------------------------------------------------------------
    def open_link(self, method: str) -> None:
        """Confere o endereço de novo no serviço e abre no navegador padrão."""
        try:
            if method == "site":
                url = urls.validate("site", trust.SITE_URL)
            else:
                url = self._service.url(method)
            self._open_url(url)
        except Exception as exc:
            log.info("PT2VHF Support: link não aberto (%s)", type(exc).__name__)
            self._show_status(UNAVAILABLE)

    def closeEvent(self, event):
        self._poll.stop()
        super().closeEvent(event)
