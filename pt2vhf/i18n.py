"""Menu de idiomas PT2VHF com bandeiras vetoriais e traduções parciais declaradas.

Traduções operam somente em texto de apresentação. Identificadores internos de
modos, valores de configuração e nomes dos grupos usados na lógica permanecem
em português. Qualquer termo ausente mantém o texto original, sem tradutor online.
"""
from __future__ import annotations

import re

from PySide6.QtCore import QEvent, QObject, QPoint, Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap, QPolygon
from PySide6.QtWidgets import (QAbstractButton, QApplication, QComboBox, QDoubleSpinBox, QFileDialog,
                               QGroupBox, QInputDialog, QLabel, QLineEdit, QMenu, QMessageBox,
                               QPlainTextEdit, QSpinBox, QStatusBar, QTableWidget, QTabWidget,
                               QTreeWidget,
                               QTextEdit, QWidget)

LANGUAGES = (
    ("pt", "Português (Brasil)", "BR"),
    ("en", "English", "GB"),
    ("es", "Español", "ES"),
    ("fr", "Français", "FR"),
    ("de", "Deutsch", "DE"),
    ("it", "Italiano", "IT"),
    ("zh", "简体中文", "CN"),
)
LANG_INDEX = {code: i for i, (code, *_rest) in enumerate(LANGUAGES)}
# Na ordem EN, ES, FR, DE, IT, ZH
WORDS = {
    "Receptor": ("Receiver", "Receptor", "Récepteur", "Empfänger", "Ricevitore", "接收机"),
    "Memórias / Varredura": ("Memories / Scan", "Memorias / Barrido", "Mémoires / Balayage", "Speicher / Suchlauf", "Memorie / Scansione", "存储 / 扫描"),
    "Scanner": ("Scanner", "Escáner", "Scanner", "Scanner", "Scanner", "扫描器"),
    "Decodificadores": ("Decoders", "Decodificadores", "Décodeurs", "Decoder", "Decodificatori", "解码器"),
    "Decodificação": ("Decoding", "Decodificación", "Décodage", "Dekodierung", "Decodifica", "解码"),
    "Ferramentas": ("Tools", "Herramientas", "Outils", "Werkzeuge", "Strumenti", "工具"),
    "Transcrição": ("Transcription", "Transcripción", "Transcription", "Transkription", "Trascrizione", "转录"),
    "Sondas Meteorológicas": ("Weather Radiosondes", "Radiosondas meteorológicas", "Radiosondes météorologiques", "Wettersonden", "Radiosonde meteorologiche", "气象探空仪"),
    "Recepção RF · RS41": ("RF reception · RS41", "Recepción RF · RS41", "Réception RF · RS41", "RF-Empfang · RS41", "Ricezione RF · RS41", "射频接收 · RS41"),
    "Telemetria externa": ("External telemetry", "Telemetría externa", "Télémétrie externe", "Externe Telemetrie", "Telemetria esterna", "外部遥测"),
    "APRS / DTMF / CTCSS": ("APRS / DTMF / CTCSS", "APRS / DTMF / CTCSS", "APRS / DTMF / CTCSS", "APRS / DTMF / CTCSS", "APRS / DTMF / CTCSS", "APRS / DTMF / CTCSS"),
    "ADS-B": ("ADS-B", "ADS-B", "ADS-B", "ADS-B", "ADS-B", "ADS-B"),
    "AIS": ("AIS", "AIS", "AIS", "AIS", "AIS", "AIS"),
    "Receptores extras": ("Extra receivers", "Receptores adicionales", "Récepteurs supplémentaires", "Zusätzliche Empfänger", "Ricevitori aggiuntivi", "附加接收机"),
    "Satélites": ("Satellites", "Satélites", "Satellites", "Satelliten", "Satelliti", "卫星"),
    "Configurações": ("Settings", "Configuración", "Paramètres", "Einstellungen", "Impostazioni", "设置"),
    "Display": ("Display", "Pantalla", "Affichage", "Anzeige", "Schermo", "显示"),
    "Modo / Filtro": ("Mode / Filter", "Modo / Filtro", "Mode / Filtre", "Modus / Filter", "Modo / Filtro", "模式 / 滤波"),
    "Geral · Web · Atualizações": ("General · Web · Updates", "General · Web · Actualizaciones", "Général · Web · Mises à jour", "Allgemein · Web · Updates", "Generale · Web · Aggiornamenti", "常规 · 网页 · 更新"),
    "CAT · Hamlib": ("CAT · Hamlib", "CAT · Hamlib", "CAT · Hamlib", "CAT · Hamlib", "CAT · Hamlib", "CAT · Hamlib"),
    "CAT · Rádio": ("CAT · Radio", "CAT · Radio", "CAT · Radio", "CAT · Funkgerät", "CAT · Radio", "CAT · 电台"),
    "Áudio do computador": ("Computer audio", "Audio del ordenador", "Audio de l'ordinateur", "Computer-Audio", "Audio del computer", "电脑音频"),
    "Rádio físico (CAT + áudio)": ("Physical radio (CAT + audio)", "Radio física (CAT + audio)", "Radio physique (CAT + audio)", "Funkgerät (CAT + Audio)", "Radio fisica (CAT + audio)", "实体电台（CAT + 音频）"),
    "ADS-B / AIS / Sondas": ("ADS-B / AIS / Radiosondes", "ADS-B / AIS / Sondas", "ADS-B / AIS / Sondes", "ADS-B / AIS / Sonden", "ADS-B / AIS / Sonde", "ADS-B / AIS / 探空仪"),
    "APRS iGate RX": ("APRS RX-only iGate", "APRS iGate solo RX", "Passerelle APRS RX", "APRS Empfangs-iGate", "APRS iGate solo RX", "APRS 只接收网关"),
    "RS41 · IQ ao vivo": ("RS41 · Live IQ", "RS41 · IQ en vivo", "RS41 · IQ en direct", "RS41 · Live IQ", "RS41 · IQ in diretta", "RS41 · 实时 IQ"),
    "Ocupação 24 h": ("24-hour activity", "Actividad 24 h", "Activité 24 h", "24-Stunden-Aktivität", "Attività 24 h", "24小时活动"),
    "Legendas ao vivo": ("Live captions", "Subtítulos en vivo", "Sous-titres en direct", "Live-Untertitel", "Sottotitoli live", "实时字幕"),
    "Verificar atualizações": ("Check updates", "Buscar actualizaciones", "Vérifier les mises à jour", "Nach Updates suchen", "Controlla aggiornamenti", "检查更新"),
    "▶  Ligar": ("▶  Power on", "▶  Encender", "▶  Allumer", "▶  Einschalten", "▶  Accendi", "▶  开机"),
    "■  Desligar": ("■  Power off", "■  Apagar", "■  Éteindre", "■  Ausschalten", "■  Spegni", "■  关闭"),
    "Tela cheia": ("Full screen", "Pantalla completa", "Plein écran", "Vollbild", "Schermo intero", "全屏"),
    "Receptor parado": ("Receiver stopped", "Receptor detenido", "Récepteur arrêté", "Empfänger gestoppt", "Ricevitore fermo", "接收机已停止"),
    "Áudio: OK": ("Audio: OK", "Audio: OK", "Audio : OK", "Audio: OK", "Audio: OK", "音频：正常"),
    "Áudio indisponível": ("Audio unavailable", "Audio no disponible", "Audio indisponible", "Audio nicht verfügbar", "Audio non disponibile", "音频不可用"),
    "Indicativo:": ("Callsign:", "Indicativo:", "Indicatif :", "Rufzeichen:", "Nominativo:", "呼号："),
    "Locator (grid):": ("Grid locator:", "Localizador:", "Locator :", "Grid-Locator:", "Locator:", "网格定位："),
    "Pasta de gravações:": ("Recordings folder:", "Carpeta de grabaciones:", "Dossier des enregistrements :", "Aufnahmeordner:", "Cartella registrazioni:", "录音目录："),
    "Nível da interface:": ("Interface level:", "Nivel de interfaz:", "Niveau d'interface :", "Oberflächenstufe:", "Livello interfaccia:", "界面等级："),
    "Entrar no modo apresentação": ("Enter presentation mode", "Activar presentación", "Mode présentation", "Präsentationsmodus", "Modalità presentazione", "进入演示模式"),
    "Verificar agora": ("Check now", "Comprobar ahora", "Vérifier maintenant", "Jetzt prüfen", "Controlla ora", "立即检查"),
    "Abrir interface web": ("Open web interface", "Abrir interfaz web", "Ouvrir l'interface web", "Weboberfläche öffnen", "Apri interfaccia web", "打开网页界面"),
    "Copiar endereço": ("Copy address", "Copiar dirección", "Copier l'adresse", "Adresse kopieren", "Copia indirizzo", "复制地址"),
    "Interface web desativada": ("Web interface disabled", "Interfaz web desactivada", "Interface web désactivée", "Weboberfläche deaktiviert", "Interfaccia web disattivata", "网页界面已禁用"),
    "Atualizar agora": ("Update now", "Actualizar ahora", "Mettre à jour maintenant", "Jetzt aktualisieren", "Aggiorna ora", "立即更新"),
    "Exportar CSV": ("Export CSV", "Exportar CSV", "Exporter CSV", "CSV exportieren", "Esporta CSV", "导出 CSV"),
    "Ligar": ("Start", "Iniciar", "Démarrer", "Starten", "Avvia", "启动"),
    "Parar": ("Stop", "Parar", "Arrêter", "Stoppen", "Ferma", "停止"),
    "Salvar": ("Save", "Guardar", "Enregistrer", "Speichern", "Salva", "保存"),
    "Limpar": ("Clear", "Limpiar", "Effacer", "Leeren", "Pulisci", "清除"),
    "Editar": ("Edit", "Editar", "Modifier", "Bearbeiten", "Modifica", "编辑"),
    "Excluir": ("Delete", "Eliminar", "Supprimer", "Löschen", "Elimina", "删除"),
    "&Arquivo": ("&File", "&Archivo", "&Fichier", "&Datei", "&File", "文件(&F)"),
    "&Exibir": ("&View", "&Ver", "A&ffichage", "&Ansicht", "&Visualizza", "视图(&V)"),
    "A&juda": ("&Help", "A&yuda", "A&ide", "&Hilfe", "A&iuto", "帮助(&H)"),
    "Sobre": ("About", "Acerca de", "À propos", "Über", "Informazioni", "关于"),
    "Sair": ("Exit", "Salir", "Quitter", "Beenden", "Esci", "退出"),
    "Atalhos de teclado": ("Keyboard shortcuts", "Atajos de teclado", "Raccourcis clavier", "Tastenkürzel", "Scorciatoie", "键盘快捷键"),
    # PT2VHF Support (tela Apoie o projeto, desenho do Mesh Analyzer v0.7.1). EN/ES iguais aos da referência.
    "Apoie o projeto": ("Support the project", "Apoya el proyecto", "Soutenir le projet", "Projekt unterstützen", "Sostieni il progetto", "支持本项目"),
    "♥ Apoie o projeto": ("♥ Support the project", "♥ Apoya el proyecto", "♥ Soutenir le projet", "♥ Projekt unterstützen", "♥ Sostieni il progetto", "♥ 支持本项目"),
    "Apoie o projeto…": ("Support the project…", "Apoya el proyecto…", "Soutenir le projet…", "Projekt unterstützen…", "Sostieni il progetto…", "支持本项目…"),
    "♥ Apoie o projeto…": ("♥ Support the project…", "♥ Apoya el proyecto…", "♥ Soutenir le projet…", "♥ Projekt unterstützen…", "♥ Sostieni il progetto…", "♥ 支持本项目…"),
    "Apoie o projeto: contribuição voluntária. O aplicativo é e continuará gratuito.": (
        "Support the project: voluntary contribution. The app is and will remain free.",
        "Apoya el proyecto: contribución voluntaria. La aplicación es y seguirá siendo gratuita.",
        "Soutenir le projet : contribution volontaire. L'application est et restera gratuite.",
        "Projekt unterstützen: freiwilliger Beitrag. Die Anwendung ist und bleibt kostenlos.",
        "Sostieni il progetto: contributo volontario. L'applicazione è e resterà gratuita.",
        "支持本项目：自愿捐助。本软件现在免费，将来也免费。"),
    "Todos os aplicativos PT2VHF são 100% gratuitos, sem publicidade, assinaturas obrigatórias ou limitações de funcionalidades.": (
        "All PT2VHF applications are 100% free, with no advertising, mandatory subscriptions or feature limitations.",
        "Todas las aplicaciones PT2VHF son 100% gratuitas, sin publicidad, suscripciones obligatorias ni limitaciones de funciones.",
        "Toutes les applications PT2VHF sont 100 % gratuites, sans publicité, abonnement obligatoire ni limitation de fonctions.",
        "Alle PT2VHF-Anwendungen sind zu 100 % kostenlos, ohne Werbung, Pflichtabonnements oder Funktionseinschränkungen.",
        "Tutte le applicazioni PT2VHF sono gratuite al 100%, senza pubblicità, abbonamenti obbligatori o limitazioni delle funzioni.",
        "所有 PT2VHF 软件均 100% 免费，无广告、无强制订阅、无功能限制。"),
    "Sua contribuição voluntária ajuda a manter a infraestrutura, os equipamentos de teste e o desenvolvimento de novas funcionalidades.": (
        "Your voluntary contribution helps maintain the infrastructure, the test equipment and the development of new features.",
        "Tu contribución voluntaria ayuda a mantener la infraestructura, los equipos de prueba y el desarrollo de nuevas funciones.",
        "Votre contribution volontaire aide à maintenir l'infrastructure, le matériel de test et le développement de nouvelles fonctions.",
        "Ihr freiwilliger Beitrag hilft, die Infrastruktur, die Testgeräte und die Entwicklung neuer Funktionen zu erhalten.",
        "Il tuo contributo volontario aiuta a mantenere l'infrastruttura, le apparecchiature di prova e lo sviluppo di nuove funzioni.",
        "您的自愿捐助用于维护基础设施、测试设备以及开发新功能。"),
    "Verificando os meios de contribuição...": ("Checking the contribution methods...", "Verificando los medios de contribución...", "Vérification des moyens de contribution...", "Beitragsmöglichkeiten werden geprüft...", "Verifica dei metodi di contributo...", "正在检查捐助方式..."),
    "Contribuições temporariamente indisponíveis. As demais funcionalidades permanecem operacionais.": (
        "Contributions are temporarily unavailable. All other features remain operational.",
        "Contribuciones temporalmente no disponibles. Las demás funciones siguen operativas.",
        "Contributions temporairement indisponibles. Toutes les autres fonctions restent opérationnelles.",
        "Beiträge vorübergehend nicht verfügbar. Alle anderen Funktionen bleiben in Betrieb.",
        "Contributi temporaneamente non disponibili. Tutte le altre funzioni restano operative.",
        "捐助暂时不可用。其他所有功能照常运行。"),
    "Chave Pix": ("Pix key", "Clave Pix", "Clé Pix", "Pix-Schlüssel", "Chiave Pix", "Pix 密钥"),
    "Copiar chave Pix": ("Copy Pix key", "Copiar clave Pix", "Copier la clé Pix", "Pix-Schlüssel kopieren", "Copia chiave Pix", "复制 Pix 密钥"),
    "Chave Pix copiada. Cole no aplicativo do seu banco, na opção Pix.": (
        "Pix key copied. Paste it in your banking app, under Pix.",
        "Clave Pix copiada. Pégala en la aplicación de tu banco, en la opción Pix.",
        "Clé Pix copiée. Collez-la dans l'application de votre banque, à l'option Pix.",
        "Pix-Schlüssel kopiert. Fügen Sie ihn in Ihrer Banking-App unter Pix ein.",
        "Chiave Pix copiata. Incollala nell'app della tua banca, nell'opzione Pix.",
        "已复制 Pix 密钥。请粘贴到银行应用的 Pix 选项中。"),
    "Não foi possível copiar. Selecione a chave e copie manualmente.": (
        "Could not copy. Select the key and copy it manually.",
        "No se pudo copiar. Selecciona la clave y cópiala manualmente.",
        "Impossible de copier. Sélectionnez la clé et copiez-la manuellement.",
        "Kopieren nicht möglich. Markieren Sie den Schlüssel und kopieren Sie ihn manuell.",
        "Impossibile copiare. Seleziona la chiave e copiala manualmente.",
        "无法复制。请选中密钥后手动复制。"),
    "Beneficiário esperado:": ("Expected recipient:", "Beneficiario esperado:", "Bénéficiaire attendu :", "Erwarteter Empfänger:", "Beneficiario previsto:", "预期收款人："),
    "Antes de confirmar o Pix, confira o nome e os dados do beneficiário apresentados pelo seu banco.": (
        "Before confirming the Pix, check the recipient's name and details shown by your bank.",
        "Antes de confirmar el Pix, verifica el nombre y los datos del beneficiario que muestra tu banco.",
        "Avant de confirmer le Pix, vérifiez le nom et les données du bénéficiaire affichés par votre banque.",
        "Prüfen Sie vor der Bestätigung des Pix den Namen und die Daten des Empfängers, die Ihre Bank anzeigt.",
        "Prima di confermare il Pix, controlla il nome e i dati del beneficiario mostrati dalla tua banca.",
        "确认 Pix 前，请核对银行显示的收款人姓名和信息。"),
    "Outras formas de contribuir": ("Other ways to contribute", "Otras formas de contribuir", "Autres façons de contribuer", "Weitere Möglichkeiten zu unterstützen", "Altri modi per contribuire", "其他捐助方式"),
    "contribuição internacional": ("international contribution", "contribución internacional", "contribution internationale", "internationaler Beitrag", "contributo internazionale", "国际捐助"),
    "contribuição avulsa ou recorrente": ("one-time or recurring contribution", "contribución única o recurrente", "contribution ponctuelle ou récurrente", "einmaliger oder wiederkehrender Beitrag", "contributo singolo o ricorrente", "一次性或定期捐助"),
    "Os links abrem no navegador padrão do sistema. O pagamento é feito no site do serviço, nunca dentro do aplicativo.": (
        "Links open in your system's default browser. Payment happens on the service's website, never inside the app.",
        "Los enlaces se abren en el navegador predeterminado del sistema. El pago se hace en el sitio del servicio, nunca dentro de la aplicación.",
        "Les liens s'ouvrent dans le navigateur par défaut du système. Le paiement se fait sur le site du service, jamais dans l'application.",
        "Links öffnen sich im Standardbrowser des Systems. Die Zahlung erfolgt auf der Website des Dienstes, nie in der Anwendung.",
        "I link si aprono nel browser predefinito del sistema. Il pagamento avviene sul sito del servizio, mai all'interno dell'applicazione.",
        "链接会在系统默认浏览器中打开。付款在服务方网站完成，绝不在本软件内进行。"),
    "Obrigado pelo apoio! 73 de PT2VHF": ("Thank you for your support! 73 de PT2VHF", "¡Gracias por el apoyo! 73 de PT2VHF", "Merci pour votre soutien ! 73 de PT2VHF", "Danke für Ihre Unterstützung! 73 de PT2VHF", "Grazie per il sostegno! 73 de PT2VHF", "感谢您的支持！73 de PT2VHF"),
    "Fechar": ("Close", "Cerrar", "Fermer", "Schließen", "Chiudi", "关闭"),
}


from .i18n_catalog import CATALOG  # noqa: E402  (catálogo completo da interface)

for _key, _vals in CATALOG.items():
    WORDS.setdefault(_key, _vals)

_LANG = "pt"
_CACHE: dict = {}
_PATTERNS: list = []


def _build_patterns() -> None:
    """Frases com {} viram expressões: o valor entra no lugar e é traduzido se estiver no catálogo."""
    for key, vals in WORDS.items():
        if "{}" not in key:
            continue
        chunks = key.split("{}")
        rx = re.compile("^" + "(.+?)".join(re.escape(c) for c in chunks) + "$", re.S)
        anchor = max(chunks, key=len)
        _PATTERNS.append((len("".join(chunks)), anchor, rx, vals))
    _PATTERNS.sort(key=lambda item: -item[0])


_build_patterns()


def current_language() -> str:
    return _LANG


def set_language(code: str) -> None:
    global _LANG
    _LANG = code if code in LANG_INDEX else "pt"


def _lookup(text: str, i: int, depth: int = 0) -> str:
    item = WORDS.get(text)
    if item is not None:
        return item[i]
    s = text.strip()
    if s and s != text and s in WORDS:
        return text.replace(s, WORDS[s][i], 1)
    if depth > 3:
        return text
    for _n, anchor, rx, vals in _PATTERNS:
        if anchor not in text:
            continue
        m = rx.match(text)
        if m:
            return vals[i].format(*(_lookup(g, i, depth + 1) if depth < 3 else g
                                     for g in m.groups()))
    if depth < 2:
        for sep in ("\n", "<br>"):
            if sep in text:
                parts = text.split(sep)
                return sep.join(_lookup(part, i, depth + 1) if part else part for part in parts)
    return text


def translate(text: str, code: str | None = None) -> str:
    """Traduz um texto da interface; sem tradução no catálogo, devolve o original em português."""
    code = _LANG if code is None else code
    if code not in LANG_INDEX:
        code = "pt"
    if code == "pt" or not isinstance(text, str) or not text:
        return text
    key = (text, code)
    hit = _CACHE.get(key)
    if hit is None:
        if len(_CACHE) > 8000:
            _CACHE.clear()
        hit = _CACHE[key] = _lookup(text, LANG_INDEX[code] - 1)
    return hit


def tr(text: str) -> str:
    """Tradução no idioma atual da interface (texto montado em tempo de execução)."""
    return translate(text, _LANG)


def flag_icon(country: str) -> QIcon:
    """Desenha bandeiras pequenas; não requer fonte de emoji nem recursos externos."""
    pix = QPixmap(28, 18)
    pix.fill(Qt.transparent)
    painter = QPainter(pix)
    painter.setRenderHint(QPainter.Antialiasing, False)
    def fill(color, x=0, y=0, w=28, h=18):
        painter.fillRect(x, y, w, h, QColor(color))
    if country in ("FR", "IT"):
        a, b, c = ("#0055a4", "#ffffff", "#ef4135") if country == "FR" else ("#009246", "#ffffff", "#ce2b37")
        fill(a, 0, 0, 9, 18); fill(b, 9, 0, 10, 18); fill(c, 19, 0, 9, 18)
    elif country == "DE":
        fill("#000000", 0, 0, 28, 6); fill("#dd0000", 0, 6, 28, 6); fill("#ffce00", 0, 12, 28, 6)
    elif country == "ES":
        fill("#aa151b"); fill("#f1bf00", 0, 4, 28, 10)
    elif country == "CN":
        fill("#de2910")
        painter.setPen(QColor("#ffde00")); painter.drawText(3, 11, "★")
    elif country == "BR":
        fill("#009c3b")
        painter.setBrush(QColor("#ffdf00")); painter.setPen(Qt.NoPen)
        painter.drawPolygon(QPolygon([QPoint(14, 2), QPoint(26, 9), QPoint(14, 16), QPoint(2, 9)]))
        painter.setBrush(QColor("#002776")); painter.drawEllipse(9, 4, 10, 10)
    elif country == "GB":
        fill("#012169")
        painter.setPen(QColor("#ffffff")); painter.setPen(QColor("#ffffff"))
        painter.drawLine(0, 0, 28, 18); painter.drawLine(0, 18, 28, 0)
        fill("#ffffff", 10, 0, 8, 18); fill("#ffffff", 0, 6, 28, 6)
        fill("#c8102e", 12, 0, 4, 18); fill("#c8102e", 0, 8, 28, 3)
    else:
        fill("#999999")
    painter.end()
    return QIcon(pix)


# ---------------------------------------------------------------- aplicação nos widgets
# Cada texto traduzido guarda o original (português) numa propriedade do objeto e o texto
# exibido em "<propriedade>_shown". Se o programa trocar o texto depois, a diferença
# entre o exibido e o atual mostra que há um original novo; voltar ao PT restaura tudo.
_ROLE_ORIG = int(Qt.UserRole) + 0x5054
_ROLE_SHOWN = _ROLE_ORIG + 1
_ORIG: dict = {}


def _swap(obj, prop: str, getter, setter, code: str) -> None:
    current = getter()
    original = obj.property(prop)
    if original is None or current != obj.property(prop + "_shown"):
        if code == "pt" and original is None:
            return
        original = current
        obj.setProperty(prop, original)
    shown = translate(original, code)
    obj.setProperty(prop + "_shown", shown)
    if shown != current:
        setter(shown)


def source_text(obj, prop: str | None = None) -> str:
    """Texto original em português de um widget/ação (para lógica que compara rótulos)."""
    if prop is None:
        prop = ("_original_group_title" if isinstance(obj, QGroupBox) else
                "_original_label" if isinstance(obj, QLabel) else
                "_original_action" if isinstance(obj, QAction) else "_original_button")
    getter = obj.title if isinstance(obj, QGroupBox) else obj.text
    current, original = getter(), obj.property(prop)
    if original is not None and current == obj.property(prop + "_shown"):
        return original
    return current


def _combo_original(combo, i: int) -> str:
    current = _ORIG["QComboBox.itemText"](combo, i)
    original = combo.itemData(i, _ROLE_ORIG)
    if original is not None and current == combo.itemData(i, _ROLE_SHOWN):
        return original
    return current


def _translate_combo(combo, code: str) -> None:
    if combo.isEditable():
        return
    set_item = _ORIG["QComboBox.setItemText"]
    for i in range(combo.count()):
        original = _combo_original(combo, i)
        if code == "pt" and combo.itemData(i, _ROLE_ORIG) is None:
            continue
        shown = translate(original, code)
        combo.setItemData(i, original, _ROLE_ORIG)
        combo.setItemData(i, shown, _ROLE_SHOWN)
        if shown != _ORIG["QComboBox.itemText"](combo, i):
            set_item(combo, i, shown)


def _translate_headers(table, code: str) -> None:
    if isinstance(table, QTreeWidget):
        head = table.headerItem()
        cells = [(head, c) for c in range(table.columnCount())] if head is not None else []
    else:
        cells = [(table.horizontalHeaderItem(c), None) for c in range(table.columnCount())]
    for item, col in cells:
        if item is None:
            continue
        args = () if col is None else (col,)
        current = item.text(*args)
        original = item.data(*args, _ROLE_ORIG)
        if original is None or current != item.data(*args, _ROLE_SHOWN):
            if code == "pt" and original is None:
                continue
            original = current
            item.setData(*args, _ROLE_ORIG, original)
        shown = translate(original, code)
        item.setData(*args, _ROLE_SHOWN, shown)
        if shown != current:
            item.setText(*args, shown)


def _translate_tabs(tabs, code: str) -> None:
    set_tab = _ORIG["QTabWidget.setTabText"]
    for i in range(tabs.count()):
        page = tabs.widget(i)
        _swap(page, "_original_tab_title", lambda: tabs.tabText(i),
              lambda t: set_tab(tabs, i, t), code)
        _swap(page, "_original_tab_tip", lambda: tabs.tabToolTip(i),
              lambda t: tabs.setTabToolTip(i, t), code)


def _translate_action(act, code: str) -> None:
    _swap(act, "_original_action", act.text, lambda t: _ORIG["QAction.setText"](act, t), code)
    if act.property("_original_action_tip") is not None or act.toolTip() != act.text().replace("&", ""):
        _swap(act, "_original_action_tip", act.toolTip, lambda t: _ORIG["QAction.setToolTip"](act, t), code)


def no_translate(widget):
    """Marca um widget cujo texto é conteúdo (fala transcrita, dados de RF), não interface."""
    widget.setProperty("_i18n_skip", True)
    return widget


def translate_widget(w, code: str | None = None) -> None:
    """Traduz um único widget (sem descer nos filhos)."""
    code = _LANG if code is None else code
    if w.property("_i18n_skip"):
        return
    if isinstance(w, QLabel):
        _swap(w, "_original_label", w.text, lambda t: _ORIG["QLabel.setText"](w, t), code)
    elif isinstance(w, QAbstractButton):
        _swap(w, "_original_button", w.text, lambda t: _ORIG["QAbstractButton.setText"](w, t), code)
    elif isinstance(w, QGroupBox):
        _swap(w, "_original_group_title", w.title, lambda t: _ORIG["QGroupBox.setTitle"](w, t), code)
    elif isinstance(w, QComboBox):
        _translate_combo(w, code)
        _swap(w, "_original_placeholder", w.placeholderText,
              lambda t: _ORIG["QComboBox.setPlaceholderText"](w, t), code)
    elif isinstance(w, QTabWidget):
        _translate_tabs(w, code)
    elif isinstance(w, (QTableWidget, QTreeWidget)):
        _translate_headers(w, code)
    elif isinstance(w, QLineEdit):
        _swap(w, "_original_placeholder", w.placeholderText, w.setPlaceholderText, code)
    elif isinstance(w, (QTextEdit, QPlainTextEdit)):
        _swap(w, "_original_placeholder", w.placeholderText, w.setPlaceholderText, code)
    elif isinstance(w, (QSpinBox, QDoubleSpinBox)):
        _swap(w, "_original_suffix", w.suffix, w.setSuffix, code)
        _swap(w, "_original_prefix", w.prefix, w.setPrefix, code)
        _swap(w, "_original_special", w.specialValueText, w.setSpecialValueText, code)
    elif isinstance(w, QMenu):
        _swap(w, "_original_menu_title", w.title, w.setTitle, code)
        for act in w.actions():
            _translate_action(act, code)
    if w.toolTip():
        _swap(w, "_original_tooltip", w.toolTip, lambda t: _ORIG["QWidget.setToolTip"](w, t), code)
    if w.isWindow() and w.windowTitle():
        _swap(w, "_original_window_title", w.windowTitle,
              lambda t: _ORIG["QWidget.setWindowTitle"](w, t), code)


def apply_language(root, code: str) -> None:
    """Aplica o idioma a uma janela e a todos os filhos, com retorno confiável a PT-BR."""
    if root is None:
        return
    install()
    set_language(code)
    code = _LANG
    translate_widget(root, code)
    for w in root.findChildren(QWidget):
        translate_widget(w, code)
    for act in root.findChildren(QAction):
        _translate_action(act, code)


# ---------------------------------------------------------------- ganchos de Qt
def _hook(cls, name: str, factory) -> None:
    original = getattr(cls, name)
    _ORIG[f"{cls.__name__}.{name}"] = original
    setattr(cls, name, factory(original))


def _set_text_hook(prop):
    def factory(original):
        def wrapper(self, text, *args):
            if _LANG == "pt" or not isinstance(text, str) or self.property("_i18n_skip"):
                return original(self, text, *args)
            shown = translate(text)
            self.setProperty(prop, text)
            self.setProperty(prop + "_shown", shown)
            return original(self, shown, *args)
        return wrapper
    return factory


def _translated_args(original, *positions):
    def wrapper(*args, **kwargs):
        if _LANG != "pt":
            args = list(args)
            for p in positions:
                if p < len(args) and isinstance(args[p], str):
                    args[p] = translate(args[p])
        return original(*args, **kwargs)
    return wrapper


def _after(fn):
    def factory(original):
        def wrapper(self, *args, **kwargs):
            result = original(self, *args, **kwargs)
            if _LANG != "pt":
                fn(self, _LANG)
            return result
        return wrapper
    return factory


class _ShowTranslator(QObject):
    """Traduz janelas, diálogos, menus e widgets no momento em que aparecem."""

    def eventFilter(self, obj, event):  # noqa: N802 (Qt)
        if _LANG != "pt" and event.type() == QEvent.Show and isinstance(obj, QWidget):
            try:
                if obj.isWindow():
                    apply_language(obj, _LANG)
                else:
                    translate_widget(obj, _LANG)
            except RuntimeError:  # widget destruído durante o evento
                pass
        return False


_INSTALLED = False
_FILTER = None


def install(app=None) -> None:
    """Instala os ganchos de tradução (uma vez por processo)."""
    global _INSTALLED, _FILTER
    if not _INSTALLED:
        _INSTALLED = True
        _hook(QLabel, "setText", _set_text_hook("_original_label"))
        _hook(QAbstractButton, "setText", _set_text_hook("_original_button"))
        _hook(QGroupBox, "setTitle", _set_text_hook("_original_group_title"))
        _hook(QAction, "setText", _set_text_hook("_original_action"))
        _hook(QAction, "setToolTip", _set_text_hook("_original_action_tip"))
        _hook(QWidget, "setToolTip", _set_text_hook("_original_tooltip"))
        _hook(QWidget, "setWindowTitle", _set_text_hook("_original_window_title"))
        _hook(QComboBox, "setPlaceholderText", _set_text_hook("_original_placeholder"))
        _hook(QStatusBar, "showMessage", lambda o: lambda self, text, *a: o(self, translate(text), *a))
        _ORIG["QComboBox.itemText"] = QComboBox.itemText
        _ORIG["QTabWidget.setTabText"] = QTabWidget.setTabText
        for name in ("addItem", "addItems", "insertItem", "insertItems", "setItemText"):
            _hook(QComboBox, name, _after(_translate_combo))
        for name in ("addTab", "insertTab", "setTabText"):
            _hook(QTabWidget, name, _after(_translate_tabs))
        _hook(QTableWidget, "setHorizontalHeaderLabels", _after(_translate_headers))
        _hook(QTreeWidget, "setHeaderLabels", _after(_translate_headers))
        for name in ("getOpenFileName", "getSaveFileName", "getExistingDirectory"):
            setattr(QFileDialog, name, staticmethod(_translated_args(getattr(QFileDialog, name), 1)))
        _hook_combo_getters()
    app = app or QApplication.instance()
    if app is not None and _FILTER is None:
        _FILTER = _ShowTranslator(app)
        app.installEventFilter(_FILTER)


def _hook_combo_getters() -> None:
    """Combos exibem o texto traduzido, mas o programa continua lendo o original em português."""
    item_text, find_text = QComboBox.itemText, QComboBox.findText
    current_text, set_current_text = QComboBox.currentText, QComboBox.setCurrentText

    def item_text_pt(self, i):
        return item_text(self, i) if self.isEditable() else _combo_original(self, i)

    def current_text_pt(self):
        if self.isEditable() or self.currentIndex() < 0:
            return current_text(self)
        return _combo_original(self, self.currentIndex())

    def find_text_pt(self, text, flags=Qt.MatchExactly | Qt.MatchCaseSensitive):
        if not self.isEditable():
            for i in range(self.count()):
                if _combo_original(self, i) == text:
                    return i
        return find_text(self, text, flags)

    def set_current_text_pt(self, text):
        if not self.isEditable():
            i = find_text_pt(self, text)
            if i >= 0:
                self.setCurrentIndex(i)
                return
        set_current_text(self, text)

    QComboBox.itemText = item_text_pt
    QComboBox.currentText = current_text_pt
    QComboBox.findText = find_text_pt
    QComboBox.setCurrentText = set_current_text_pt
