"""PT2VHF Support no SDR Tool: tela Qt, ligações na janela, traduções e isolamento do painel web.

Equivale ao tests/test_support_app.py do Mesh Analyzer v0.7.1 (tela só com a chave Pix), adaptado
para PySide6. As chaves
são DESCARTÁVEIS (geradas em memória, nunca gravadas), a "rede" é simulada e o navegador nunca
é aberto de verdade. Nenhum pagamento é feito.
"""
import base64
import hashlib
import json
import re
import urllib.error
import urllib.request
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel, QScrollArea, QWidget

from pt2vhf.support import SupportService, TransportError, crypto, schema, trust

ROOT = Path(__file__).resolve().parents[1]
SUPPORT_SOURCES = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "pt2vhf" / "support").glob("*.py")}
DIALOG_SOURCE = (ROOT / "pt2vhf" / "ui" / "support_dialog.py").read_text(encoding="utf-8")
WARNING = "Antes de confirmar o Pix, confira o nome e os dados do beneficiário apresentados pelo seu banco."
UNAVAILABLE = "Contribuições temporariamente indisponíveis. As demais funcionalidades permanecem operacionais."
NOW = 1_800_000_000          # 2027-01-15T08:00:00Z
PRODUCTION_KEY_ID = "c166fd0e203c8a4c"
PRODUCTION_KEY = "wq5Jb4iLSJ4G1O1eb8aH+rUFa2HTVQFMLYbb8PUE9GQ="
TEST_KEY = "teste-nao-usar@example.invalid"     # chave Pix fictícia (domínio reservado .invalid)


def _document(**pix_fields):
    return {"schema_version": 1, "config_version": 1, "issued_at": "2027-01-15T07:00:00Z",
            "expires_at": "2027-02-15T07:00:00Z", "enabled": True,
            "pix": dict({"enabled": True, "key": "teste-nao-usar@example.invalid",
                         "merchant_name": "TESTE NAO USAR", "merchant_city": "BRASILIA", "currency": "BRL",
                         "suggested_amounts": [10, 25, 50, 100]}, **pix_fields),
            "buy_me_a_coffee": {"enabled": True, "url": "https://buymeacoffee.com/pt2vhf"},
            "github_sponsors": {"enabled": True, "url": "https://github.com/sponsors/alexpmr"}}


def signed_service(directory, document=None, fail=False):
    """Serviço com chave de teste descartável (NÃO PRODUTIVA) e rede simulada."""
    private = Ed25519PrivateKey.generate()
    public = private.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
    key_id = crypto.key_id(public)
    raw = json.dumps(document or _document()).encode()
    files = {trust.CONFIG_URL: raw, trust.SIGNATURE_URL: crypto.build_signature_file(key_id, private.sign(raw))}

    def fetch(url, limit):
        if fail:
            raise TransportError("network", "simulada")
        return files[url]
    return SupportService(directory, fetch=fetch, now=lambda: NOW, spawn=lambda fn: fn(),
                          trusted={key_id: base64.b64encode(public).decode()}, revoked=frozenset())


@pytest.fixture
def dialog_factory(tmp_path):
    from pt2vhf.ui.support_dialog import SupportDialog
    made = []

    def make(service=None, language="pt", opened=None):  # noqa: D401
        service = service or signed_service(tmp_path / "support")
        dlg = SupportDialog(service, language=language,
                            open_url=(opened.append if opened is not None else lambda url: None))
        made.append(dlg)
        return dlg
    yield make
    for dlg in made:
        dlg.close()
        dlg.deleteLater()
    QApplication.processEvents()


# --- âncora de confiança ---------------------------------------------------------------------

def test_trusted_keys_are_exactly_the_production_public_key():
    assert trust.TRUSTED_KEYS == {PRODUCTION_KEY_ID: PRODUCTION_KEY}
    assert trust.REVOKED_KEY_IDS == frozenset()
    raw = base64.b64decode(PRODUCTION_KEY, validate=True)
    assert len(raw) == 32
    assert hashlib.sha256(raw).hexdigest()[:16] == PRODUCTION_KEY_ID          # key_id recalculado
    assert trust.CONFIG_URL == "https://www.pt2vhf.com/api/support.json"
    assert trust.SIGNATURE_URL == "https://www.pt2vhf.com/api/support.json.sig"
    assert (trust.GITHUB_SPONSORS_URL, trust.BUYMEACOFFEE_URL, trust.SITE_URL) == (
        "https://github.com/sponsors/alexpmr", "https://buymeacoffee.com/pt2vhf", "https://www.pt2vhf.com")
    assert (trust.TIMEOUT_SECONDS, trust.MAX_CONFIG_BYTES, trust.MAX_SIGNATURE_BYTES) == (8, 16 * 1024, 1024)


def test_user_agent_identifies_the_sdr_tool():
    from pt2vhf import __version__
    from pt2vhf.support import client
    seen = {}

    class Response:
        status, headers = 200, {}

        def read(self, n=-1):
            return b"{}"

        def geturl(self):
            return trust.CONFIG_URL

        def __enter__(self):
            return self

        def __exit__(self, *a):
            return False

    def open_(request, timeout=None):
        seen["ua"], seen["timeout"] = request.get_header("User-agent"), timeout
        return Response()
    client.fetch(trust.CONFIG_URL, 100, open_=open_)
    assert seen == {"ua": "PT2VHF-SDR-Tool/" + __version__, "timeout": 8}


def test_no_verification_bypass_exists():
    # Nenhuma variável de ambiente, opção ou modo de depuração desliga a verificação.
    support = "\n".join(SUPPORT_SOURCES.values()) + DIALOG_SOURCE
    for forbidden in ("os.environ", "getenv", "PT2VHF_SUPPORT", "skip_verify", "insecure", "unsigned",
                      "verify=False", "CERT_NONE", "_create_unverified_context", "check_hostname = False",
                      "check_hostname=False", "qrserver", "chart.googleapis", "analytics"):
        assert forbidden not in support, forbidden
    found = set(re.findall(r"https?://[A-Za-z0-9.-]+[A-Za-z0-9/._-]*", "\n".join(SUPPORT_SOURCES.values())))
    assert found == {"https://www.pt2vhf.com/api/support.json", "https://www.pt2vhf.com",
                     "https://github.com/sponsors/alexpmr", "https://buymeacoffee.com/pt2vhf"}


# --- tela --------------------------------------------------------------------------------------

def test_dialog_layout_matches_reference_v075(dialog_factory):
    dlg = dialog_factory()
    assert dlg.windowTitle() == "Apoie o projeto"
    assert dlg.intro_strong.text() == ("Todos os aplicativos PT2VHF são 100% gratuitos, sem publicidade, "
                                       "assinaturas obrigatórias ou limitações de funcionalidades.")
    assert dlg.intro_strong.font().bold()
    assert dlg.intro_detail.text() == ("Sua contribuição voluntária ajuda a manter a infraestrutura, os "
                                       "equipamentos de teste e o desenvolvimento de novas funcionalidades.")
    assert not dlg.intro_detail.font().bold()
    # Bloco do Pix (Mesh v0.7.5): cartão branco com marca, QR Code e chave; depois beneficiário e aviso.
    assert not dlg.pix_box.isHidden()
    order = [dlg.pix_mark, dlg.qr_view, dlg.key_view, dlg.beneficiary_label, dlg.warning_label]
    tops = [w.mapTo(dlg.pix_box, w.rect().topLeft()).y() for w in order]
    dlg.resize(640, 900)
    dlg.show()
    QApplication.processEvents()
    tops = [w.mapTo(dlg.pix_box, w.rect().topLeft()).y() for w in order]
    assert tops == sorted(tops) and len(set(tops)) == len(tops)
    assert dlg.key_view.text() == TEST_KEY and dlg.key_view.isReadOnly()
    assert dlg.key_view.document().defaultTextOption().alignment() & Qt.AlignHCenter       # chave centralizada
    assert "font-size: 17px" in dlg.styleSheet() and "color: #000000" in dlg.styleSheet()
    # QR Code de valor livre: a matriz que o serviço gerou da chave e do beneficiário validados.
    from pt2vhf.support import pix
    assert dlg.qr_view.rows() == pix.qr_rows(pix.build_payload(TEST_KEY, "TESTE NAO USAR", "BRASILIA", None))
    assert not dlg.qr_view.isHidden() and dlg.qr_view.accessibleName() == "QR Code Pix"
    assert dlg.pix_card.parent() is dlg.pix_box and dlg.pix_card.maximumWidth() == 300
    for child in (dlg.pix_mark, dlg.qr_view, dlg.key_view):
        assert dlg.pix_card.isAncestorOf(child)
    assert "QFrame#supportCard { background: #ffffff;" in dlg.styleSheet()
    from PySide6.QtWidgets import QAbstractSpinBox, QLineEdit, QPushButton
    assert not dlg.pix_box.findChildren(QPushButton)            # nenhum botão no bloco do Pix
    assert not dlg.findChildren(QLineEdit) and not dlg.findChildren(QAbstractSpinBox)    # sem formulário
    assert dlg.beneficiary_label.text() == "Beneficiário esperado: TESTE NAO USAR — BRASILIA"
    assert dlg.warning_label.text() == WARNING and dlg.warning_label.font().bold()
    assert "border-left: 4px solid #77B6A8" in dlg.styleSheet()            # faixa Verde Pix
    # Outras formas de contribuir: BMC e Sponsors lado a lado, com ícone, nome, descrição e servidor.
    assert dlg.links_title.text() == "Outras formas de contribuir"
    bmc, sponsors = dlg.links["buy_me_a_coffee"][0], dlg.links["github_sponsors"][0]
    assert bmc.y() == sponsors.y() and bmc.x() < sponsors.x()
    assert (dlg.links["buy_me_a_coffee"][1].text(), dlg.links["github_sponsors"][1].text()) == (
        "buymeacoffee.com", "github.com")
    assert [l.text() for l in bmc.findChildren(QLabel)][:3] == ["☕", "Buy Me a Coffee", "contribuição internacional"]
    assert [l.text() for l in sponsors.findChildren(QLabel)][:3] == [
        "♥", "GitHub Sponsors", "contribuição avulsa ou recorrente"]
    assert dlg.site_btn.text() == "www.pt2vhf.com"
    text = "\n".join(lbl.text() for lbl in dlg.findChildren(QLabel))
    assert "Obrigado pelo apoio! 73 de PT2VHF" in text
    for removed in ("R$", "Gerar Pix", "Copia e Cola", "Valor livre", "Outro valor", "Copiar chave Pix"):
        assert removed not in text, removed


def test_pix_mark_is_the_reference_image_unchanged(dialog_factory):
    from pt2vhf.ui import support_dialog
    raw = support_dialog.PIX_MARK.read_bytes()
    assert hashlib.sha256(raw).hexdigest() == support_dialog.PIX_MARK_SHA256     # mesma imagem do v0.7.1
    dlg = dialog_factory()
    mark = dlg.pix_mark.pixmap()
    assert not mark.isNull()
    assert round(mark.width() / mark.devicePixelRatio()) == 180            # 180 px (mínimo do manual: 145)
    assert round(mark.height() / mark.devicePixelRatio()) == 80             # só redução proporcional
    assert dlg.pix_card.isAncestorOf(dlg.pix_mark)               # fundo branco do cartão nos dois temas


def test_every_label_is_plain_text(dialog_factory, tmp_path):
    dlg = dialog_factory(service=signed_service(tmp_path / "s", fail=True))
    dlg2 = dialog_factory(service=signed_service(tmp_path / "t", _document(merchant_name="Nome com <b>tag</b>")))
    dlg3 = dialog_factory()
    for d in (dlg, dlg2, dlg3):
        for label in d.findChildren(QLabel):
            assert label.textFormat() == Qt.PlainText, label.objectName() or label.text()[:40]
            assert not label.openExternalLinks()
    assert dlg2.pix_box.isHidden()            # "<" não passa no esquema: nada é mostrado


def test_unavailable_hides_methods_and_shows_message(dialog_factory, tmp_path):
    dlg = dialog_factory(service=signed_service(tmp_path / "s", fail=True))
    assert dlg.status_label.text() == UNAVAILABLE and not dlg.status_label.isHidden()
    assert dlg.pix_box.isHidden() and dlg.key_view.text() == "" and dlg.key == ""
    assert dlg.links_box.isHidden()
    good = dialog_factory()
    assert good.status_label.isHidden()
    assert not good.warning_label.isHidden()          # o aviso acompanha a chave sempre que ela aparece


def test_invalid_qr_matrix_shows_only_mark_and_key(dialog_factory):
    from pt2vhf.ui.support_dialog import valid_qr
    dlg = dialog_factory()
    for bad in (None, [], ["1" * 20] * 20, ["1" * 21] * 20, ["2" * 21] * 21, ["1" * 178] * 178, "101", [1] * 21):
        assert not valid_qr(bad), repr(bad)[:40]
        dlg._apply({"state": "ok", "methods": {"pix": {"enabled": True, "key": TEST_KEY, "qr": bad,
                                                       "merchant_name": "A", "merchant_city": "B"}}})
        assert dlg.qr_view.isHidden() and dlg.key_view.text() == TEST_KEY and not dlg.pix_box.isHidden()


def test_key_is_never_hardcoded_and_never_logged(dialog_factory, caplog):
    import logging
    with caplog.at_level(logging.DEBUG):
        dlg = dialog_factory()
        dlg.refresh()
    assert TEST_KEY not in caplog.text and "TESTE NAO USAR" not in caplog.text
    for source in [DIALOG_SOURCE] + list(SUPPORT_SOURCES.values()):
        assert not re.search(r"[a-z0-9._+-]+@[a-z0-9-]+\.[a-z.]+", source.replace("noreply@", "")), "e-mail no código"


def test_links_are_revalidated_and_opened_outside(dialog_factory, tmp_path, monkeypatch):
    opened = []
    service = signed_service(tmp_path / "s")
    dlg = dialog_factory(service=service, opened=opened)
    dlg.links["buy_me_a_coffee"][0].click()
    dlg.links["github_sponsors"][0].click()
    dlg.site_btn.click()
    assert opened == ["https://buymeacoffee.com/pt2vhf", "https://github.com/sponsors/alexpmr",
                      "https://www.pt2vhf.com"]
    # Na hora de abrir o endereço é conferido de novo: se o serviço deixar de validar, nada abre.
    monkeypatch.setattr(service, "url", lambda method: (_ for _ in ()).throw(ValueError(UNAVAILABLE)))
    dlg.links["github_sponsors"][0].click()
    assert len(opened) == 3
    assert dlg.status_label.text() == UNAVAILABLE


def test_narrow_window_has_no_horizontal_scroll(dialog_factory):
    dlg = dialog_factory(service=None)
    scroll = dlg.findChild(QScrollArea)
    assert scroll.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff
    dlg.resize(340, 700)                       # largura de celular
    dlg.show()
    for _ in range(5):                         # a barra vertical pode aparecer e refazer o layout
        QApplication.processEvents()
    body = scroll.widget()
    assert body.width() <= scroll.viewport().width(), (body.minimumSizeHint(), [
        (w.objectName() or type(w).__name__, w.minimumSizeHint().width())
        for w in body.findChildren(QWidget) if w.isVisible() and w.minimumSizeHint().width() > 200])
    bmc, sponsors = dlg.links["buy_me_a_coffee"][0], dlg.links["github_sponsors"][0]
    assert sponsors.y() > bmc.y()             # estreita: um bloco abaixo do outro
    assert dlg.qr_view.width() <= 240 and dlg.qr_view.width() == dlg.qr_view.height()      # QR quadrado
    assert dlg.site_btn.y() > dlg.findChild(QLabel, "supportThanks").y()   # e o site, abaixo do agradecimento
    # Largura mínima do conteúdo cabe num celular de 320 px (menos margens e barra vertical), também no Windows.
    assert scroll.widget().minimumSizeHint().width() <= 280, scroll.widget().minimumSizeHint()
    assert dlg.key_view.horizontalScrollBarPolicy() == Qt.ScrollBarAlwaysOff   # a chave quebra, não rola
    assert dlg.key_view.text() == TEST_KEY
    dlg.resize(720, 700)
    QApplication.processEvents()
    assert sponsors.y() == bmc.y()
    assert dlg.qr_view.width() == dlg.qr_view.height() == 240


def test_loading_state_then_result_without_blocking(dialog_factory, tmp_path):
    pending = []
    service = signed_service(tmp_path / "s")
    service._spawn = pending.append                       # a busca fica "em andamento"
    dlg = dialog_factory(service=service)
    assert dlg.status_label.text() == "Verificando os meios de contribuição..."
    assert dlg.pix_box.isHidden() and dlg._poll.isActive()
    pending.pop()()                                       # a busca termina em segundo plano
    dlg._poll_status()
    assert not dlg.pix_box.isHidden() and not dlg._poll.isActive()


def test_unexpected_service_error_never_escapes(dialog_factory):
    class Broken:
        def status(self):
            raise RuntimeError("boom")
    dlg = dialog_factory(service=Broken())
    assert dlg.status_label.text() == UNAVAILABLE


def test_translations_cover_every_language(dialog_factory):
    from pt2vhf.i18n import LANGUAGES, WORDS
    from pt2vhf.ui.support_dialog import TEXTS
    for text in TEXTS:
        assert text in WORDS, text
        assert len(WORDS[text]) == len(LANGUAGES) - 1 and all(v.strip() for v in WORDS[text]), text
    assert WARNING in TEXTS and UNAVAILABLE in TEXTS
    dlg = dialog_factory(language="en")
    assert dlg.windowTitle() == "Support the project"
    assert dlg.warning_label.text() == ("Before confirming the Pix, check the recipient's name and details "
                                        "shown by your bank.")
    assert dlg.key_view.text() == TEST_KEY                     # dado recebido não passa pelo catálogo
    assert dlg.beneficiary_label.text() == "Expected recipient: TESTE NAO USAR — BRASILIA"


# --- janela principal ---------------------------------------------------------------------------

@pytest.fixture
def window(monkeypatch, tmp_path, qt_lifecycle):
    from pt2vhf.ui import main_window as mw
    monkeypatch.setenv("XDG_CONFIG_HOME", str(tmp_path))
    monkeypatch.setenv("APPDATA", str(tmp_path))
    monkeypatch.setattr(mw, "support_directory", lambda: tmp_path / "support")
    win = mw.MainWindow()
    yield win
    win.close()
    win.deleteLater()
    QApplication.processEvents()


def test_window_never_consults_support_by_itself(window):
    assert window._support_service is None and window._support_dialog is None


def test_button_in_header_help_and_about(window, monkeypatch, tmp_path):
    assert window.support_btn.text() == "Apoie o projeto"
    assert not window.support_btn.icon().isNull()                 # coração vermelho como ícone
    assert window.support_btn.toolTip() == ("Apoie o projeto: contribuição voluntária. "
                                            "O aplicativo é e continuará gratuito.")
    assert window.support_btn.parent() is window.version_btn.parent()
    help_menu = next(a.menu() for a in window.menuBar().actions() if a.text().replace("&", "") in ("Ajuda", "Help"))
    support_action = next(a for a in help_menu.actions() if a.text() == "Apoie o projeto…")
    assert not support_action.icon().isNull()
    about = window._about_box()
    assert any(b.text() == "Apoie o projeto" and not b.icon().isNull() for b in about.buttons())
    about.deleteLater()
    calls = []
    monkeypatch.setattr(window, "_support_service_factory",
                        lambda: calls.append(1) or signed_service(tmp_path / "x", fail=True))
    window.support_btn.click()
    assert calls == [1] and window._support_dialog.isVisible()
    window.support_btn.click()                                    # reaproveita a mesma tela e o mesmo serviço
    assert calls == [1]
    window._support_dialog.close()


# --- painel web (acesso por outro aparelho) -----------------------------------------------------

def test_web_panel_has_no_support_screen_or_routes():
    import socket
    import numpy as np
    from pt2vhf.webserver import WebServer
    source = (ROOT / "pt2vhf" / "webserver.py").read_text(encoding="utf-8").lower()
    for word in ("support", "apoie", "pix", "sponsor", "buymeacoffee"):
        assert word not in source, word
    s = socket.socket()
    s.bind(("127.0.0.1", 0))
    port = s.getsockname()[1]
    s.close()
    server = WebServer(lambda: {"version": "x"}, lambda: (np.zeros(64, np.float32), 1e8, 1_000_000), port=port)
    server.start()
    try:
        for path in ("/api/support/status", "/api/support/pix", "/api/support/open", "/support", "/apoie"):
            with pytest.raises(urllib.error.HTTPError) as err:
                urllib.request.urlopen(f"http://127.0.0.1:{server.port}{path}", timeout=5)
            assert err.value.code == 404, path
    finally:
        server.stop()


# --- isolamento, dependências e segredos --------------------------------------------------------

def test_no_feature_depends_on_contributions():
    users = sorted(str(p.relative_to(ROOT)).replace("\\", "/") for p in (ROOT / "pt2vhf").rglob("*.py")
                   if "support" not in p.relative_to(ROOT / "pt2vhf").parts[:1]
                   and re.search(r"from \.+support|import support\b|pt2vhf\.support",
                                 p.read_text(encoding="utf-8")))
    # app.py só no --selftest (confere a biblioteca no executável); nenhuma função de recepção.
    assert users == ["pt2vhf/app.py", "pt2vhf/ui/main_window.py", "pt2vhf/ui/support_dialog.py"]
    app = (ROOT / "pt2vhf" / "app.py").read_text(encoding="utf-8")
    selftest = app[app.index("def selftest("):]
    assert app.count("from .support import") == selftest.count("from .support import") == 1


def test_dependencies_are_declared():
    for name in ("requirements.txt", "pyproject.toml"):
        text = (ROOT / name).read_text(encoding="utf-8")
        assert re.search(r"cryptography>=42", text) and re.search(r"segno>=1\.6", text), name
    spec = (ROOT / "pt2vhf.spec").read_text(encoding="utf-8")
    assert "pt2vhf.support" in spec and "pix-mark.png" in spec and '"segno"' in spec
    assert "assets/support/pix-mark.png" in (ROOT / "pyproject.toml").read_text(encoding="utf-8")


def test_published_example_and_schema_match_the_application():
    folder = ROOT / "docs" / "support"
    example = schema.validate_config(schema.parse_strict((folder / "support.example.json").read_bytes(),
                                                         trust.MAX_CONFIG_BYTES))
    assert all(not method["enabled"] for method in example["methods"].values())
    described = json.loads((folder / "support.schema.json").read_text(encoding="utf-8"))
    assert tuple(described["required"]) == schema._ROOT
    for name, keys in schema._METHODS.items():
        assert tuple(described["properties"][name]["required"]) == keys
    assert (folder / "README.md").is_file()


def test_no_private_key_in_the_repository():
    marker = "PRIVATE " + "KEY-----"         # montado aqui para este arquivo não casar consigo mesmo
    for base in ("pt2vhf", "docs", "tests", "scripts", "packaging", ".github"):
        for path in (ROOT / base).rglob("*"):
            if path.is_file() and path.suffix in (".py", ".md", ".json", ".pem", ".key", ".txt", ".yml", ".yaml",
                                                  ".iss", ".ps1", ".sh", ".bat", ".cfg", ".toml"):
                content = path.read_text(encoding="utf-8", errors="replace")
                assert marker not in content, path
                assert "private_bytes(" not in content or path.name.startswith("test_"), path
    assert not list(ROOT.glob("**/*.pem")) and not list(ROOT.glob("**/*.key"))
