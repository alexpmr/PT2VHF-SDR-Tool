"""Tela "Apoie o projeto" (PT2VHF Support): contribuição voluntária por Pix, Buy Me a Coffee e
GitHub Sponsors. Desenho do PT2VHF Mesh Analyzer v0.7.5: cartão branco do Pix com a marca, o QR Code
de valor livre e a chave embaixo (Mesh #254, v0.7.3).

O programa é e continua 100% gratuito: esta tela não libera nem bloqueia nenhuma função. Ela só
mostra os meios que vierem da configuração assinada e validada por ``pt2vhf.support``. Regras:

* nada é consultado até a tela ser aberta; a consulta roda em segundo plano (thread do serviço)
  e a tela só acompanha o resultado por um QTimer na thread da interface;
* todo dado recebido entra como texto puro (``Qt.PlainText`` / campo só leitura), nunca como HTML;
* a chave Pix vem da configuração assinada e nunca fica fixa no código; o QR Code é gerado pelo
  serviço, a partir da chave e do beneficiário já validados, sem valor (o banco pergunta o valor);
  só é desenhado se a matriz for plausível (quadrada, 21 a 177 módulos, só "0" e "1"), senão o
  cartão mostra a marca e a chave; não há campo de valor nem formulário; a chave não vai para o log;
* os links são conferidos de novo pelo serviço na hora de abrir e vão para o navegador padrão;
* qualquer falha mostra "Contribuições temporariamente indisponíveis" e o resto segue normal.

Marca Pix: imagem fornecida pelo mantenedor e embutida no Mesh Analyzer v0.7.1 (``supportPixMark``),
copiada sem alteração para ``pt2vhf/assets/support/pix-mark.png`` (360 x 160, exibida com 180 px
de largura sobre fundo branco). A conferência contra o arquivo oficial do Banco Central e a
necessidade de licença seguem pendentes (issue 249 do Mesh Analyzer).
"""
from __future__ import annotations

import logging
from pathlib import Path

from PySide6.QtCore import QSize, QTimer, QUrl, Qt
from PySide6.QtGui import QColor, QDesktopServices, QPainter, QPixmap, QTextOption
from PySide6.QtWidgets import (QDialog, QFrame, QGraphicsOpacityEffect, QGridLayout, QHBoxLayout,
                               QLabel, QPlainTextEdit, QPushButton, QScrollArea, QSizePolicy, QVBoxLayout, QWidget)

from ..i18n import translate
from ..support import trust, urls

log = logging.getLogger(__name__)

PIX_MARK = Path(__file__).resolve().parents[1] / "assets" / "support" / "pix-mark.png"
PIX_MARK_SHA256 = "6caf53ff67ba4669d0e72988e0ed5b0715e5cf0d714e78e873b5bd0ff6f25dd4"
PIX_MARK_SIZE = QSize(180, 80)
PIX_GREEN = "#77B6A8"
QR_MAX = 240                     # largura máxima do QR Code na tela (px lógicos), como no Mesh
QR_QUIET = 4                     # margem branca do QR Code, em módulos
NARROW = 520                     # abaixo disso os blocos de link ficam um abaixo do outro

TITLE = "Apoie o projeto"
INTRO_STRONG = ("Todos os aplicativos PT2VHF são 100% gratuitos, sem publicidade, assinaturas obrigatórias "
                "ou limitações de funcionalidades.")
INTRO_DETAIL = ("Sua contribuição voluntária ajuda a manter a infraestrutura, os equipamentos de teste e o "
                "desenvolvimento de novas funcionalidades.")
LOADING = "Verificando os meios de contribuição..."
UNAVAILABLE = "Contribuições temporariamente indisponíveis. As demais funcionalidades permanecem operacionais."
BENEFICIARY = "Beneficiário esperado:"
WARNING = "Antes de confirmar o Pix, confira o nome e os dados do beneficiário apresentados pelo seu banco."
OTHER_WAYS = "Outras formas de contribuir"
INTERNATIONAL = "contribuição internacional"
ONE_TIME = "contribuição avulsa ou recorrente"
LINKS_NOTE = ("Os links abrem no navegador padrão do sistema. O pagamento é feito no site do serviço, nunca "
              "dentro do aplicativo.")
THANKS = "Obrigado pelo apoio! 73 de PT2VHF"
CLOSE = "Fechar"
BUTTON = "♥ Apoie o projeto"
MENU = "♥ Apoie o projeto…"
TOOLTIP = "Apoie o projeto: contribuição voluntária. O aplicativo é e continuará gratuito."

# Todo texto fixo da tela e dos botões de acesso; cada um precisa estar no catálogo de idiomas.
TEXTS = (TITLE, INTRO_STRONG, INTRO_DETAIL, LOADING, UNAVAILABLE, BENEFICIARY, WARNING, OTHER_WAYS, INTERNATIONAL, ONE_TIME, LINKS_NOTE, THANKS, CLOSE, BUTTON, MENU,
         TOOLTIP)

# Mesma ordem, ícones e descrições do Mesh Analyzer v0.7.5.
LINK_METHODS = (("buy_me_a_coffee", "☕", "Buy Me a Coffee", INTERNATIONAL),
                ("github_sponsors", "♥", "GitHub Sponsors", ONE_TIME))
POLL_MS = 300
# Estilo próprio da tela. Os seletores com id vencem o estilo geral da janela (tema escuro do
# programa) e valem também sem ele (tema claro do sistema).
STYLE = """
QLabel#supportTitle { font-size: 17px; font-weight: bold; }
QLabel#supportIntro { font-size: 13px; font-weight: bold; }
QLabel#supportLinksTitle { font-size: 13px; font-weight: bold; }
QFrame#supportPix { border: 1px solid rgba(128, 128, 128, 90); border-left: 4px solid %(green)s;
                    border-radius: 10px; background: rgba(119, 182, 168, 18); }
QFrame#supportPix QLabel, QPushButton#supportLinkCard QLabel, QWidget#supportBody { background: transparent; }
QFrame#supportCard { background: #ffffff; border: none; border-radius: 12px; }
QFrame#supportCard QLabel, QFrame#supportCard QWidget { background: #ffffff; }
QPlainTextEdit#supportPixKey { background: #ffffff; color: #000000; border: none; font-size: 17px;
                               font-weight: bold; padding: 0; }
QPushButton#supportLinkCard { text-align: left; padding: 0; border-radius: 9px;
                              border: 1px solid rgba(128, 128, 128, 110); background: rgba(128, 128, 128, 22); }
QPushButton#supportLinkCard:hover, QPushButton#supportLinkCard:focus { background: rgba(128, 128, 128, 55); }
QLabel#supportLinkIcon { font-size: 22px; }
"""


def _host(url: str) -> str:
    return url.split("://", 1)[1].split("/", 1)[0]


def _muted(label: QLabel) -> QLabel:
    """Tom mais discreto que funciona em tema claro e escuro (opacidade, sem cor fixa)."""
    effect = QGraphicsOpacityEffect(label)
    effect.setOpacity(0.72)
    label.setGraphicsEffect(effect)
    return label


def _plain(text: str = "", name: str = "", bold: bool = False, wrap: bool = True) -> QLabel:
    label = QLabel()
    label.setTextFormat(Qt.PlainText)            # nada do que entra aqui vira HTML ou link
    label.setOpenExternalLinks(False)
    label.setWordWrap(wrap)
    if name:
        label.setObjectName(name)
    if bold:
        font = label.font()
        font.setBold(True)
        label.setFont(font)
    label.setText(text)
    return label



class KeyView(QPlainTextEdit):
    """Chave Pix centralizada, em negrito, só leitura e fácil de selecionar; quebra em qualquer
    caractere para caber em tela estreita sem rolagem horizontal."""

    def __init__(self):
        super().__init__()
        self.setReadOnly(True)
        self.setTextInteractionFlags(Qt.TextSelectableByMouse | Qt.TextSelectableByKeyboard)
        self.setLineWrapMode(QPlainTextEdit.WidgetWidth)
        self.setWordWrapMode(QTextOption.WrapAnywhere)
        self.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setVerticalScrollBarPolicy(Qt.ScrollBarAlwaysOff)
        self.setTabChangesFocus(True)
        self.setFrameShape(QFrame.NoFrame)
        option = self.document().defaultTextOption()
        option.setAlignment(Qt.AlignHCenter)
        option.setWrapMode(QTextOption.WrapAnywhere)
        self.document().setDefaultTextOption(option)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Fixed)
        self.document().documentLayout().documentSizeChanged.connect(lambda _size: self._fit())

    def text(self) -> str:
        return self.toPlainText()

    def setText(self, text: str) -> None:
        self.setPlainText(text)
        self._fit()

    def _fit(self) -> None:
        lines = max(1, self.document().documentLayout().documentSize().height())
        line = self.fontMetrics().lineSpacing()
        margins = self.contentsMargins().top() + self.contentsMargins().bottom()
        self.setFixedHeight(int(lines * line + 2 * self.document().documentMargin() + margins + 2))

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._fit()


def valid_qr(rows) -> bool:
    """Mesmo filtro do Mesh: matriz quadrada de 21 a 177 módulos, só "0" e "1"."""
    return (isinstance(rows, list) and 21 <= len(rows) <= 177
            and all(isinstance(r, str) and len(r) == len(rows) and set(r) <= {"0", "1"} for r in rows))


class QrView(QWidget):
    """QR Code desenhado da matriz recebida do serviço: módulos pretos em fundo branco, com margem
    de 4 módulos, quadrado e com até 240 px de lado (encolhe em tela estreita)."""

    def __init__(self):
        super().__init__()
        self.setObjectName("supportQr")
        self.setAccessibleName("QR Code Pix")
        self._rows: list[str] = []
        policy = QSizePolicy(QSizePolicy.Preferred, QSizePolicy.Preferred)
        policy.setHeightForWidth(True)
        self.setSizePolicy(policy)
        self.setMinimumSize(160, 160)
        self.setMaximumSize(QR_MAX, QR_MAX)

    def rows(self) -> list[str]:
        return list(self._rows)

    def set_rows(self, rows) -> bool:
        self._rows = list(rows) if valid_qr(rows) else []
        self.setVisible(bool(self._rows))
        self.update()
        return bool(self._rows)

    def sizeHint(self) -> QSize:
        return QSize(QR_MAX, QR_MAX)

    def hasHeightForWidth(self) -> bool:
        return True

    def heightForWidth(self, width: int) -> int:
        return min(width, QR_MAX)

    def paintEvent(self, event):
        if not self._rows:
            return
        side = min(self.width(), self.height())
        total = len(self._rows) + 2 * QR_QUIET
        module = side / total
        painter = QPainter(self)
        painter.fillRect(0, 0, side, side, QColor("#ffffff"))
        black = QColor("#000000")
        for r, row in enumerate(self._rows):
            y0, y1 = round((r + QR_QUIET) * module), round((r + QR_QUIET + 1) * module)
            for c, bit in enumerate(row):
                if bit == "1":
                    x0, x1 = round((c + QR_QUIET) * module), round((c + QR_QUIET + 1) * module)
                    painter.fillRect(x0, y0, x1 - x0, y1 - y0, black)
        painter.end()


class LinkCard(QPushButton):
    """Bloco clicável: ícone, nome, descrição e servidor de destino (texto puro)."""

    def __init__(self, icon: str, name: str, description: str):
        super().__init__()
        self.setObjectName("supportLinkCard")
        self.setCursor(Qt.PointingHandCursor)
        self.setAccessibleName(name)
        self.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Minimum)
        self.setMinimumWidth(0)
        lay = QHBoxLayout(self)
        lay.setContentsMargins(12, 10, 12, 10)
        lay.setSpacing(12)
        glyph = _plain(icon, "supportLinkIcon", wrap=False)
        lay.addWidget(glyph, 0, Qt.AlignVCenter)
        text = QVBoxLayout()
        text.setSpacing(1)
        self.name_label = _plain(name, bold=True, wrap=False)
        self.description = _plain(description)
        self.host = _muted(_plain("", "supportHost", wrap=False))
        for label in (self.name_label, self.description, self.host):
            text.addWidget(label)
        lay.addLayout(text, 1)
        for label in self.findChildren(QLabel):
            label.setAttribute(Qt.WA_TransparentForMouseEvents)

    def sizeHint(self) -> QSize:
        return self.layout().sizeHint()

    def minimumSizeHint(self) -> QSize:
        hint = self.layout().minimumSize()
        return QSize(0, hint.height())


class SupportDialog(QDialog):
    def __init__(self, service, language: str = "pt", parent=None, open_url=None):
        super().__init__(parent)
        self._service = service
        self._lang = language
        self._open_url = open_url or self._open_in_browser
        self._key = ""                # chave Pix recebida da configuração validada
        self.setObjectName("supportDialog")
        self.setStyleSheet(STYLE % {"green": PIX_GREEN})
        self.setWindowTitle(self.tr_(TITLE))
        self.setModal(False)
        self.resize(620, 680)
        self._build()
        self._poll = QTimer(self)
        self._poll.setInterval(POLL_MS)
        self._poll.timeout.connect(self._poll_status)
        self.refresh()

    # --- utilidades -------------------------------------------------------------------------
    def tr_(self, text: str) -> str:
        return translate(text, self._lang)

    @property
    def key(self) -> str:
        return self._key

    @staticmethod
    def _open_in_browser(url: str) -> None:
        QDesktopServices.openUrl(QUrl(url, QUrl.StrictMode))   # navegador padrão do sistema

    # --- montagem ---------------------------------------------------------------------------
    def _build(self) -> None:
        outer = QVBoxLayout(self)
        scroll = QScrollArea()
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarAlwaysOff)   # nunca rolagem horizontal
        body = QWidget()
        body.setObjectName("supportBody")
        body.setMinimumWidth(0)
        lay = QVBoxLayout(body)
        lay.setSpacing(10)
        lay.addWidget(_plain("♥ PT2VHF Support", "supportTitle", bold=True))
        self.intro_strong = _plain(self.tr_(INTRO_STRONG), "supportIntro", bold=True)
        lay.addWidget(self.intro_strong)
        self.intro_detail = _muted(_plain(self.tr_(INTRO_DETAIL), "supportIntroDetail"))
        lay.addWidget(self.intro_detail)
        self.status_label = _plain("", "supportStatus", bold=True)
        lay.addWidget(self.status_label)

        # Bloco do Pix (Mesh v0.7.5): faixa lateral Verde Pix; cartão branco centralizado com a marca,
        # o QR Code de valor livre e a chave embaixo; depois o beneficiário e o aviso.
        self.pix_box = QFrame()
        self.pix_box.setObjectName("supportPix")
        self.pix_box.setAccessibleName("Pix")
        pix = QVBoxLayout(self.pix_box)
        pix.setContentsMargins(16, 14, 16, 12)
        pix.setSpacing(8)
        self.pix_card = QFrame()
        self.pix_card.setObjectName("supportCard")
        self.pix_card.setMaximumWidth(300)
        card = QVBoxLayout(self.pix_card)
        card.setContentsMargins(16, 14, 16, 16)
        card.setSpacing(10)
        self.pix_mark = QLabel()
        self.pix_mark.setObjectName("supportPixMark")
        self.pix_mark.setTextFormat(Qt.PlainText)
        self.pix_mark.setAccessibleName("Pix")
        self.pix_mark.setFixedSize(PIX_MARK_SIZE)
        self.pix_mark.setPixmap(self._mark_pixmap())
        card.addWidget(self.pix_mark, 0, Qt.AlignHCenter)
        self.qr_view = QrView()
        self.qr_view.hide()
        card.addWidget(self.qr_view, 0, Qt.AlignHCenter)
        self.key_view = KeyView()
        self.key_view.setObjectName("supportPixKey")
        self.key_view.setMinimumWidth(0)
        card.addWidget(self.key_view)
        pix.addWidget(self.pix_card, 0, Qt.AlignHCenter)
        self.beneficiary_label = _plain("", "supportBeneficiary")
        pix.addWidget(self.beneficiary_label)
        self.warning_label = _plain(self.tr_(WARNING), "supportWarning", bold=True)
        pix.addWidget(self.warning_label)
        lay.addWidget(self.pix_box)

        # Outras formas de contribuir: blocos lado a lado (um abaixo do outro em tela estreita).
        self.links_box = QWidget()
        links = QVBoxLayout(self.links_box)
        links.setContentsMargins(0, 6, 0, 0)
        self.links_title = _plain(self.tr_(OTHER_WAYS), "supportLinksTitle", bold=True)
        links.addWidget(self.links_title)
        self._cards = QGridLayout()
        self._cards.setSpacing(8)
        links.addLayout(self._cards)
        self.links: dict[str, tuple[QPushButton, QLabel]] = {}
        for method, icon, name, note in LINK_METHODS:
            card = LinkCard(icon, name, self.tr_(note))
            card.clicked.connect(lambda _=False, m=method: self.open_link(m))
            self.links[method] = (card, card.host)
        self._narrow = None
        self._place_cards(False)
        note = _muted(_plain(self.tr_(LINKS_NOTE)))
        links.addWidget(note)
        lay.addWidget(self.links_box)

        footer = self._footer = QGridLayout()
        footer.setHorizontalSpacing(10)
        footer.addWidget(_plain(self.tr_(THANKS), "supportThanks", bold=True), 0, 0)
        footer.setColumnStretch(0, 1)
        self.site_btn = QPushButton(_host(trust.SITE_URL))
        self.site_btn.setObjectName("supportSite")
        self.site_btn.setFlat(True)
        self.site_btn.setCursor(Qt.PointingHandCursor)
        self.site_btn.clicked.connect(lambda: self.open_link("site"))
        lay.addLayout(footer)
        lay.addStretch(1)
        self._narrow = None
        self._place_cards(False)
        scroll.setWidget(body)
        outer.addWidget(scroll)
        close = QPushButton(self.tr_(CLOSE))
        close.clicked.connect(self.close)
        outer.addWidget(close, 0, Qt.AlignRight)

    def _mark_pixmap(self) -> QPixmap:
        """Marca do v0.7.1 sem alteração; só redução proporcional para 180 x 80 px."""
        raw = QPixmap(str(PIX_MARK))
        if raw.isNull():
            return raw
        ratio = max(1.0, self.devicePixelRatioF())
        scaled = raw.scaled(PIX_MARK_SIZE * ratio, Qt.KeepAspectRatio, Qt.SmoothTransformation)
        scaled.setDevicePixelRatio(ratio)
        return scaled

    def _place_cards(self, narrow: bool) -> None:
        if narrow == self._narrow:
            return
        self._narrow = narrow
        for card, _host_label in self.links.values():
            self._cards.removeWidget(card)
        for i, (card, _host_label) in enumerate(self.links.values()):
            self._cards.addWidget(card, i if narrow else 0, 0 if narrow else i)
        for column in range(2):
            self._cards.setColumnStretch(column, 0 if narrow and column else 1)
        # O endereço do site também desce para baixo do agradecimento.
        footer = getattr(self, "_footer", None)
        if footer is not None:
            footer.removeWidget(self.site_btn)
            footer.addWidget(self.site_btn, 1 if narrow else 0, 0 if narrow else 1,
                             Qt.AlignLeft if narrow else Qt.Alignment())

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self._place_cards(self.width() < NARROW)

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
        if pix.get("enabled") and isinstance(pix.get("key"), str):
            self._key = pix["key"]
            self.key_view.setText(self._key)
            self.qr_view.set_rows(pix.get("qr"))           # sem QR válido: só a marca e a chave
            self.beneficiary_label.setText("%s %s — %s" % (self.tr_(BENEFICIARY), pix["merchant_name"],
                                                           pix["merchant_city"]))
            self.pix_box.show()
        else:
            self._clear_key()
            self.pix_box.hide()
        any_link = False
        for method, (card, host) in self.links.items():
            entry = methods.get(method) or {}
            enabled = bool(entry.get("enabled")) and isinstance(entry.get("url"), str)
            card.setVisible(enabled)
            host.setText(_host(entry["url"]) if enabled else "")
            any_link = any_link or enabled
        self.links_box.setVisible(any_link)

    def _show_status(self, text: str) -> None:
        self.status_label.setText(self.tr_(text))
        self.status_label.show()
        self._clear_key()
        self.pix_box.hide()
        self.links_box.hide()

    def _clear_key(self) -> None:
        self._key = ""
        self.key_view.setText("")
        self.beneficiary_label.setText("")
        self.qr_view.set_rows(None)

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
