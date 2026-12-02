"""PT2VHF Support no SDR Tool: tela Qt, ligações na janela, traduções e isolamento do painel web.

Equivale ao tests/test_support_app.py do Mesh Analyzer v0.7.0, adaptado para PySide6. As chaves
são DESCARTÁVEIS (geradas em memória, nunca gravadas), a "rede" é simulada e o navegador nunca
é aberto de verdade. Nenhum pagamento é feito.
"""
import base64
import hashlib
import json
import re
import urllib.error
import urllib.request
from decimal import Decimal
from pathlib import Path

import pytest
from cryptography.hazmat.primitives import serialization
from cryptography.hazmat.primitives.asymmetric.ed25519 import Ed25519PrivateKey
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QApplication, QLabel

from pt2vhf.support import SupportService, TransportError, crypto, pix, schema, trust

ROOT = Path(__file__).resolve().parents[1]
SUPPORT_SOURCES = {p.name: p.read_text(encoding="utf-8") for p in (ROOT / "pt2vhf" / "support").glob("*.py")}
DIALOG_SOURCE = (ROOT / "pt2vhf" / "ui" / "support_dialog.py").read_text(encoding="utf-8")
WARNING = "Antes de confirmar o Pix, confira o nome e os dados do beneficiário apresentados pelo seu banco."
UNAVAILABLE = "Contribuições temporariamente indisponíveis. As demais funcionalidades permanecem operacionais."
NOW = 1_800_000_000          # 2027-01-15T08:00:00Z
PRODUCTION_KEY_ID = "c166fd0e203c8a4c"
PRODUCTION_KEY = "wq5Jb4iLSJ4G1O1eb8aH+rUFa2HTVQFMLYbb8PUE9GQ="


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

    def make(service=None, language="pt", opened=None):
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

def test_dialog_shows_signed_methods_and_fixed_texts(dialog_factory):
    dlg = dialog_factory()
    assert dlg.windowTitle() == "Apoie o projeto"
    text = "\n".join(lbl.text() for lbl in dlg.findChildren(QLabel))
    assert ("Todos os aplicativos PT2VHF são 100% gratuitos, sem publicidade, assinaturas obrigatórias ou "
            "limitações de funcionalidades. Sua contribuição voluntária ajuda a manter a infraestrutura, os "
            "equipamentos de teste e o desenvolvimento de novas funcionalidades.") in text
    assert WARNING in text and "Obrigado pelo apoio! 73 de PT2VHF" in text
    assert not dlg.pix_box.isHidden()
    assert [b.text() for b in dlg.amount_buttons] == ["R$ 10,00", "R$ 25,00", "R$ 50,00", "R$ 100,00"]
    assert "TESTE NAO USAR" in dlg.beneficiary_label.text()
    for method, host in (("github_sponsors", "github.com"), ("buy_me_a_coffee", "buymeacoffee.com")):
        button, host_label = dlg.links[method]
        assert not button.isHidden() and host_label.text() == host
    assert dlg.site_host.text() == "www.pt2vhf.com"


def test_every_label_is_plain_text(dialog_factory, tmp_path):
    dlg = dialog_factory(service=signed_service(tmp_path / "s", fail=True))
    dlg2 = dialog_factory()
    for d in (dlg, dlg2):
        for label in d.findChildren(QLabel):
            assert label.textFormat() == Qt.PlainText, label.objectName() or label.text()[:40]
            assert not label.openExternalLinks()
    assert dlg2.payload_view.isReadOnly()


def test_warning_is_always_visible_even_when_unavailable(dialog_factory, tmp_path):
    dlg = dialog_factory(service=signed_service(tmp_path / "s", fail=True))
    assert dlg.status_label.text() == UNAVAILABLE
    assert dlg.pix_box.isHidden()
    assert all(button.isHidden() for button, _ in dlg.links.values())
    assert not dlg.warning_label.isHidden() and dlg.warning_label.text() == WARNING
    good = dialog_factory()
    assert not good.warning_label.isHidden()


def test_pix_from_suggested_custom_and_open_amounts(dialog_factory):
    dlg = dialog_factory()
    expected = pix.build_payload("teste-nao-usar@example.invalid", "TESTE NAO USAR", "BRASILIA", Decimal("25.00"))
    dlg.amount_buttons[1].click()
    assert dlg.payload == expected and dlg.payload_view.toPlainText() == expected
    assert not dlg.qr_view.pixmap().isNull()
    assert dlg.amount_label.text().endswith("R$ 25,00")
    dlg.custom_amount.setText("12,34")
    dlg.generate_btn.click()
    assert dlg.payload == pix.build_payload("teste-nao-usar@example.invalid", "TESTE NAO USAR", "BRASILIA",
                                            Decimal("12.34"))
    dlg.free_btn.click()
    assert dlg.payload == pix.build_payload("teste-nao-usar@example.invalid", "TESTE NAO USAR", "BRASILIA")
    assert dlg.amount_label.text() == "Valor: Valor livre (informado por você no aplicativo do banco)"


@pytest.mark.parametrize("typed, message", [("", "Informe um valor."), ("0,99", "Valor fora da faixa permitida."),
                                            ("10000,01", "Valor fora da faixa permitida."),
                                            ("1e3", "Valor inválido."), ("abc", "Valor inválido.")])
def test_custom_amount_errors_clear_the_code(dialog_factory, typed, message):
    dlg = dialog_factory()
    dlg.amount_buttons[0].click()
    assert dlg.payload
    dlg.custom_amount.setText(typed)
    dlg.generate_btn.click()
    assert dlg.payload == "" and dlg.payload_view.toPlainText() == ""
    assert dlg.qr_view.pixmap().isNull()
    assert dlg.pix_error.text() == message


def test_copy_uses_the_code_in_memory_not_the_field(dialog_factory):
    dlg = dialog_factory()
    dlg.amount_buttons[0].click()
    genuine = dlg.payload
    dlg.payload_view.setPlainText("00020126 ADULTERADO")      # mesmo se alguém mexer no campo
    dlg.copy_btn.click()
    assert QApplication.clipboard().text() == genuine
    assert dlg.copy_feedback.text() == ("Código Pix copiado. Copiar não confirma o pagamento: "
                                        "conclua no aplicativo do seu banco.")


def test_links_are_revalidated_and_opened_outside(dialog_factory, tmp_path, monkeypatch):
    opened = []
    service = signed_service(tmp_path / "s")
    dlg = dialog_factory(service=service, opened=opened)
    dlg.links["github_sponsors"][0].click()
    dlg.links["buy_me_a_coffee"][0].click()
    dlg.site_btn.click()
    assert opened == ["https://github.com/sponsors/alexpmr", "https://buymeacoffee.com/pt2vhf",
                      "https://www.pt2vhf.com"]
    # Na hora de abrir o endereço é conferido de novo: se o serviço deixar de validar, nada abre.
    monkeypatch.setattr(service, "url", lambda method: (_ for _ in ()).throw(ValueError(UNAVAILABLE)))
    dlg.links["github_sponsors"][0].click()
    assert len(opened) == 3
    assert dlg.status_label.text() == UNAVAILABLE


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
    assert dlg.amount_buttons[0].text() == "R$ 10,00"          # valores não são traduzidos
    assert "TESTE NAO USAR" in dlg.beneficiary_label.text()    # dado recebido não passa pelo catálogo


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
    assert window.support_btn.text() == "♥ Apoie o projeto"
    assert window.support_btn.toolTip() == ("Apoie o projeto: contribuição voluntária. "
                                            "O aplicativo é e continuará gratuito.")
    assert window.support_btn.parent() is window.version_btn.parent()
    help_menu = next(a.menu() for a in window.menuBar().actions() if a.text().replace("&", "") in ("Ajuda", "Help"))
    assert "♥ Apoie o projeto…" in [a.text() for a in help_menu.actions()]
    about = window._about_box()
    assert any(b.text() == "♥ Apoie o projeto" for b in about.buttons())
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
        assert re.search(r"cryptography>=42", text), name
        assert re.search(r"segno>=1\.6", text), name
    spec = (ROOT / "pt2vhf.spec").read_text(encoding="utf-8")
    assert '"segno"' in spec and "pt2vhf.support" in spec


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
