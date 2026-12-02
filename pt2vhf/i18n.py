"""Menu de idiomas PT2VHF com bandeiras vetoriais e traduções parciais declaradas.

Traduções operam somente em texto de apresentação. Identificadores internos de
modos, valores de configuração e nomes dos grupos usados na lógica permanecem
em português. Qualquer termo ausente mantém o texto original, sem tradutor online.
"""
from __future__ import annotations

from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QAction, QColor, QIcon, QPainter, QPixmap, QPolygon
from PySide6.QtWidgets import QAbstractButton, QGroupBox, QLabel, QTabWidget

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
    "Atualizar agora": ("Refresh now", "Actualizar ahora", "Actualiser", "Jetzt aktualisieren", "Aggiorna ora", "立即更新"),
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
    # PT2VHF Support (tela Apoie o projeto). EN/ES iguais aos do PT2VHF Mesh Analyzer v0.7.0.
    "Apoie o projeto": ("Support the project", "Apoya el proyecto", "Soutenir le projet", "Projekt unterstützen", "Sostieni il progetto", "支持本项目"),
    "♥ Apoie o projeto": ("♥ Support the project", "♥ Apoya el proyecto", "♥ Soutenir le projet", "♥ Projekt unterstützen", "♥ Sostieni il progetto", "♥ 支持本项目"),
    "♥ Apoie o projeto…": ("♥ Support the project…", "♥ Apoya el proyecto…", "♥ Soutenir le projet…", "♥ Projekt unterstützen…", "♥ Sostieni il progetto…", "♥ 支持本项目…"),
    "Apoie o projeto: contribuição voluntária. O aplicativo é e continuará gratuito.": (
        "Support the project: voluntary contribution. The app is and will remain free.",
        "Apoya el proyecto: contribución voluntaria. La aplicación es y seguirá siendo gratuita.",
        "Soutenir le projet : contribution volontaire. L'application est et restera gratuite.",
        "Projekt unterstützen: freiwilliger Beitrag. Die Anwendung ist und bleibt kostenlos.",
        "Sostieni il progetto: contributo volontario. L'applicazione è e resterà gratuita.",
        "支持本项目：自愿捐助。本软件现在免费，将来也免费。"),
    "Todos os aplicativos PT2VHF são 100% gratuitos, sem publicidade, assinaturas obrigatórias ou limitações de funcionalidades. Sua contribuição voluntária ajuda a manter a infraestrutura, os equipamentos de teste e o desenvolvimento de novas funcionalidades.": (
        "All PT2VHF applications are 100% free, with no advertising, mandatory subscriptions or feature limitations. Your voluntary contribution helps maintain the infrastructure, the test equipment and the development of new features.",
        "Todas las aplicaciones PT2VHF son 100% gratuitas, sin publicidad, suscripciones obligatorias ni limitaciones de funciones. Tu contribución voluntaria ayuda a mantener la infraestructura, los equipos de prueba y el desarrollo de nuevas funciones.",
        "Toutes les applications PT2VHF sont 100 % gratuites, sans publicité, abonnement obligatoire ni limitation de fonctions. Votre contribution volontaire aide à maintenir l'infrastructure, le matériel de test et le développement de nouvelles fonctions.",
        "Alle PT2VHF-Anwendungen sind zu 100 % kostenlos, ohne Werbung, Pflichtabonnements oder Funktionseinschränkungen. Ihr freiwilliger Beitrag hilft, die Infrastruktur, die Testgeräte und die Entwicklung neuer Funktionen zu erhalten.",
        "Tutte le applicazioni PT2VHF sono gratuite al 100%, senza pubblicità, abbonamenti obbligatori o limitazioni delle funzioni. Il tuo contributo volontario aiuta a mantenere l'infrastruttura, le apparecchiature di prova e lo sviluppo di nuove funzioni.",
        "所有 PT2VHF 软件均 100% 免费，无广告、无强制订阅、无功能限制。您的自愿捐助用于维护基础设施、测试设备以及开发新功能。"),
    "Verificando os meios de contribuição...": ("Checking the contribution methods...", "Verificando los medios de contribución...", "Vérification des moyens de contribution...", "Beitragsmöglichkeiten werden geprüft...", "Verifica dei metodi di contributo...", "正在检查捐助方式..."),
    "Contribuições temporariamente indisponíveis. As demais funcionalidades permanecem operacionais.": (
        "Contributions are temporarily unavailable. All other features remain operational.",
        "Contribuciones temporalmente no disponibles. Las demás funciones siguen operativas.",
        "Contributions temporairement indisponibles. Toutes les autres fonctions restent opérationnelles.",
        "Beiträge vorübergehend nicht verfügbar. Alle anderen Funktionen bleiben in Betrieb.",
        "Contributi temporaneamente non disponibili. Tutte le altre funzioni restano operative.",
        "捐助暂时不可用。其他所有功能照常运行。"),
    "Pix — contribuição em reais": ("Pix — contribution in Brazilian reais", "Pix — contribución en reales", "Pix — contribution en réals brésiliens", "Pix — Beitrag in brasilianischen Real", "Pix — contributo in real brasiliani", "Pix — 以巴西雷亚尔捐助"),
    "Escolha um valor para gerar o QR Code e o Pix Copia e Cola.": ("Choose an amount to generate the QR code and the Pix copy-and-paste code.", "Elige un valor para generar el código QR y el Pix Copia y Pega.", "Choisissez un montant pour générer le QR code et le code Pix à copier-coller.", "Wählen Sie einen Betrag, um den QR-Code und den Pix-Code zum Kopieren zu erzeugen.", "Scegli un importo per generare il codice QR e il codice Pix da copiare e incollare.", "选择金额以生成二维码和 Pix 复制粘贴代码。"),
    "Outro valor (R$)": ("Other amount (R$)", "Otro valor (R$)", "Autre montant (R$)", "Anderer Betrag (R$)", "Altro importo (R$)", "其他金额（R$）"),
    "Gerar Pix": ("Generate Pix", "Generar Pix", "Générer le Pix", "Pix erzeugen", "Genera Pix", "生成 Pix"),
    "Valor livre": ("Open amount", "Valor libre", "Montant libre", "Freier Betrag", "Importo libero", "自定金额"),
    "Valor livre (informado por você no aplicativo do banco)": ("Open amount (you enter it in your banking app)", "Valor libre (lo indicas tú en la aplicación del banco)", "Montant libre (saisi par vous dans l'application bancaire)", "Freier Betrag (Sie geben ihn in der Banking-App ein)", "Importo libero (lo inserisci tu nell'app della banca)", "自定金额（在银行应用中自行输入）"),
    "Mínimo": ("Minimum", "Mínimo", "Minimum", "Minimum", "Minimo", "最低"),
    "máximo": ("maximum", "máximo", "maximum", "Maximum", "massimo", "最高"),
    "Beneficiário esperado:": ("Expected recipient:", "Beneficiario esperado:", "Bénéficiaire attendu :", "Erwarteter Empfänger:", "Beneficiario previsto:", "预期收款人："),
    "Valor:": ("Amount:", "Valor:", "Montant :", "Betrag:", "Importo:", "金额："),
    "Pix Copia e Cola": ("Pix copy and paste", "Pix Copia y Pega", "Pix copier-coller", "Pix zum Kopieren", "Pix copia e incolla", "Pix 复制粘贴"),
    "Copiar código Pix": ("Copy Pix code", "Copiar código Pix", "Copier le code Pix", "Pix-Code kopieren", "Copia codice Pix", "复制 Pix 代码"),
    "Como pagar: abra o aplicativo do seu banco, escolha Pix e leia o QR Code, ou cole o código em Pix Copia e Cola.": (
        "How to pay: open your banking app, choose Pix and scan the QR code, or paste the code under Pix copy and paste.",
        "Cómo pagar: abre la aplicación de tu banco, elige Pix y escanea el código QR, o pega el código en Pix Copia y Pega.",
        "Comment payer : ouvrez l'application de votre banque, choisissez Pix et scannez le QR code, ou collez le code dans Pix copier-coller.",
        "So bezahlen Sie: Öffnen Sie Ihre Banking-App, wählen Sie Pix und scannen Sie den QR-Code oder fügen Sie den Code unter Pix zum Kopieren ein.",
        "Come pagare: apri l'app della tua banca, scegli Pix e scansiona il codice QR, oppure incolla il codice in Pix copia e incolla.",
        "付款方式：打开您的银行应用，选择 Pix 并扫描二维码，或在 Pix 复制粘贴中粘贴代码。"),
    "Antes de confirmar o Pix, confira o nome e os dados do beneficiário apresentados pelo seu banco.": (
        "Before confirming the Pix, check the recipient's name and details shown by your bank.",
        "Antes de confirmar el Pix, verifica el nombre y los datos del beneficiario que muestra tu banco.",
        "Avant de confirmer le Pix, vérifiez le nom et les données du bénéficiaire affichés par votre banque.",
        "Prüfen Sie vor der Bestätigung des Pix den Namen und die Daten des Empfängers, die Ihre Bank anzeigt.",
        "Prima di confermare il Pix, controlla il nome e i dati del beneficiario mostrati dalla tua banca.",
        "确认 Pix 前，请核对银行显示的收款人姓名和信息。"),
    "O aplicativo nunca pede senha, token, código de autenticação ou dados de cartão, e não acompanha nem confirma pagamentos.": (
        "The app never asks for passwords, tokens, authentication codes or card details, and it does not track or confirm payments.",
        "La aplicación nunca pide contraseñas, tokens, códigos de autenticación ni datos de tarjeta, y no sigue ni confirma pagos.",
        "L'application ne demande jamais de mot de passe, de jeton, de code d'authentification ni de données de carte, et ne suit ni ne confirme les paiements.",
        "Die Anwendung fragt nie nach Passwörtern, Tokens, Authentifizierungscodes oder Kartendaten und verfolgt oder bestätigt keine Zahlungen.",
        "L'applicazione non chiede mai password, token, codici di autenticazione o dati della carta, e non traccia né conferma i pagamenti.",
        "本软件绝不会索要密码、令牌、验证码或银行卡信息，也不跟踪或确认任何付款。"),
    "contribuição internacional": ("international contribution", "contribución internacional", "contribution internationale", "internationaler Beitrag", "contributo internazionale", "国际捐助"),
    "contribuição avulsa ou recorrente": ("one-time or recurring contribution", "contribución única o recurrente", "contribution ponctuelle ou récurrente", "einmaliger oder wiederkehrender Beitrag", "contributo singolo o ricorrente", "一次性或定期捐助"),
    "Os links abrem no navegador padrão do sistema. O pagamento é feito no site do serviço, nunca dentro do aplicativo.": (
        "Links open in your system's default browser. Payment happens on the service's website, never inside the app.",
        "Los enlaces se abren en el navegador predeterminado del sistema. El pago se hace en el sitio del servicio, nunca dentro de la aplicación.",
        "Les liens s'ouvrent dans le navigateur par défaut du système. Le paiement se fait sur le site du service, jamais dans l'application.",
        "Links öffnen sich im Standardbrowser des Systems. Die Zahlung erfolgt auf der Website des Dienstes, nie in der Anwendung.",
        "I link si aprono nel browser predefinito del sistema. Il pagamento avviene sul sito del servizio, mai all'interno dell'applicazione.",
        "链接会在系统默认浏览器中打开。付款在服务方网站完成，绝不在本软件内进行。"),
    "Site oficial": ("Official website", "Sitio oficial", "Site officiel", "Offizielle Website", "Sito ufficiale", "官方网站"),
    "Obrigado pelo apoio! 73 de PT2VHF": ("Thank you for your support! 73 de PT2VHF", "¡Gracias por el apoyo! 73 de PT2VHF", "Merci pour votre soutien ! 73 de PT2VHF", "Danke für Ihre Unterstützung! 73 de PT2VHF", "Grazie per il sostegno! 73 de PT2VHF", "感谢您的支持！73 de PT2VHF"),
    "Código Pix copiado. Copiar não confirma o pagamento: conclua no aplicativo do seu banco.": (
        "Pix code copied. Copying does not confirm the payment: complete it in your banking app.",
        "Código Pix copiado. Copiar no confirma el pago: complétalo en la aplicación de tu banco.",
        "Code Pix copié. Copier ne confirme pas le paiement : finalisez-le dans l'application de votre banque.",
        "Pix-Code kopiert. Das Kopieren bestätigt keine Zahlung: Schließen Sie sie in Ihrer Banking-App ab.",
        "Codice Pix copiato. Copiare non conferma il pagamento: completalo nell'app della tua banca.",
        "已复制 Pix 代码。复制不代表付款已确认：请在银行应用中完成付款。"),
    "Não foi possível copiar. Selecione o código e copie manualmente.": ("Could not copy. Select the code and copy it manually.", "No se pudo copiar. Selecciona el código y cópialo manualmente.", "Impossible de copier. Sélectionnez le code et copiez-le manuellement.", "Kopieren nicht möglich. Markieren Sie den Code und kopieren Sie ihn manuell.", "Impossibile copiare. Seleziona il codice e copialo manualmente.", "无法复制。请选中代码后手动复制。"),
    "Informe um valor.": ("Enter an amount.", "Indica un valor.", "Indiquez un montant.", "Geben Sie einen Betrag ein.", "Inserisci un importo.", "请输入金额。"),
    "Valor inválido.": ("Invalid amount.", "Valor no válido.", "Montant invalide.", "Ungültiger Betrag.", "Importo non valido.", "金额无效。"),
    "Valor fora da faixa permitida.": ("Amount outside the allowed range.", "Valor fuera del rango permitido.", "Montant hors de la plage autorisée.", "Betrag außerhalb des zulässigen Bereichs.", "Importo fuori dall'intervallo consentito.", "金额超出允许范围。"),
    "Fechar": ("Close", "Cerrar", "Fermer", "Schließen", "Chiudi", "关闭"),
}


def translate(text: str, code: str) -> str:
    if code not in LANG_INDEX:
        code = "pt"
    if code == "pt":
        return text
    item = WORDS.get(text)
    return item[LANG_INDEX[code] - 1] if item else text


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


def apply_language(root, code: str) -> None:
    """Traduz catálogo nos controles existentes, com retorno confiável a PT-BR."""
    for widget in (root.findChildren(QLabel) + root.findChildren(QAbstractButton) +
                   root.findChildren(QGroupBox)):
        if isinstance(widget, QGroupBox):
            getter, setter, key = widget.title, widget.setTitle, "_original_group_title"
        elif isinstance(widget, QLabel):
            getter, setter, key = widget.text, widget.setText, "_original_label"
        elif isinstance(widget, QAbstractButton):
            getter, setter, key = widget.text, widget.setText, "_original_button"
        else:
            continue
        original = widget.property(key)
        if original is None:
            original = getter()
            widget.setProperty(key, original)
        if original in WORDS:
            setter(translate(original, code))
    for tabs in root.findChildren(QTabWidget):
        for i in range(tabs.count()):
            page = tabs.widget(i)
            orig = page.property("_original_tab_title")
            if orig is None:
                orig = tabs.tabText(i)
                page.setProperty("_original_tab_title", orig)
            tabs.setTabText(i, translate(orig, code))
    for act in root.findChildren(QAction):
        orig = act.property("_original_action")
        if orig is None:
            orig = act.text()
            act.setProperty("_original_action", orig)
        if orig in WORDS:
            act.setText(translate(orig, code))
