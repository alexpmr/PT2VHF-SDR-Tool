# Backlog — PT2VHF SDR Tool

## v1.0.20 — Período inteiro gravado e reproduzido; SDRplay RSP pela API oficial (25/12/2026)
- [x] Gravar a faixa inteira e reproduzir como ao vivo, com linha do tempo e hora original; mesmo formato no Android 0.12.0.
- [x] RSP direto pela `sdrplay_api` 3.x instalada pelo usuário, sem depender do SoapySDR, que não vem no pacote; diagnóstico por causa; `\n` literal corrigido (relato do PY1MHZ).
- [ ] Validar com RSP real: recepção, ganho, AGC, taxas e desconexão. Testado só com biblioteca simulada.
- [ ] Antena, filtros FM/DAB e Bias-T do RSP na interface.
- [ ] Gravação longa com RF real e disco lento.
- [ ] Mantenedor: responder ao PY1MHZ e perguntar se o conversor externo de 100 MHz está ligado de propósito.

## P1 — Data da versão ao lado do número (pedido 25/12/2026) — v1.0.19
- [x] Em todas as versões, a data de geração aparece entre parênteses e em fonte menor ao lado do número (cabeçalho, tela de abertura, Sobre e painel web). Fonte: `__date__` em `pt2vhf/__init__.py`, trocada junto com `__version__`; um teste exige a mesma data no `CHANGELOG.md`.
- [ ] Mesmo recurso no app Android (backlog do `sdr-android`).

## P0 — Atualização automática no padrão do Sat Tool (pedido 25/12/2026) — v1.0.19
- **Origem:** pedido do mantenedor de 25/12/2026, com o PT2VHF Sat Tool v1.10.2 como referência, e pedido de versão nova no mesmo dia. Base: `release/stable-v1.0.18-am-nr-zoom-20261215`.
- **Nomes:** AppMutex `PT2VHF_SDR_Tool_Running`, atualizador `PT2VHF_SDR_Tool_Updater`, canal `PT2VHF_SDR_Tool_Instance`; em `%TEMP%`: `PT2VHF-SDR-Tool-update-helper.log`, `-update-helper.out`, `-update-pending.json`, `-update-result.txt` e `-setup.log`; produto `sdr`; `win-setup-x64` e `win-portable-x64`.
- [x] Consulta, botão, modo automático, download, atualizador externo, instalador `/OTA`, instância única e renomeação do portátil.
- [x] Publicação por `scripts/publish_sdr_to_site.py`: Setup e Portable em partes no site. **A partir da 1.0.19 os pacotes Windows não podem mais usar `delivery: github-release`:** o atualizador recusa redirecionamentos.
- [x] CI Windows: atualizador simulado, programa real instalado, cópia aberta com dois atualizadores, atualizador da v1.0.18 com o Setup novo e pacote ausente.
- [ ] Mantenedor: conferir a atualização 1.0.18 → 1.0.19 num Windows de uso, com o SDR ligado, e a seguinte já pelo atualizador novo.
- [ ] Mantenedor: cadastrar o segredo `SITE_DEPLOY_TOKEN` neste repositório para o workflow `publish-site.yml` publicar sozinho.

## P2 — ISM 433/868 MHz via rtl_433 e alerta de jammer, estilo BlueWatch 2.0 (pedido 04/12/2026)
- Estado: **implementado e testado sem RF**, entra na v1.0.12 junto com Apoie o projeto (PR #43 → stable `release/stable-v1.0.12-apoie-ism-20261205`). Não homologado com RF real.
- Escopo: somente recepção, mesmo SDR, um modo por vez. LoRa (Meshtastic/MeshCore/LoRaWAN), ESP32/Wi-Fi e Remote ID ficam fora (exigem outro hardware).
- Aceite pendente: sensor 433,92 MHz real, TPMS real, medidor wM-Bus 868,95 MHz (se houver), alerta de jammer com fonte de ruído controlada e ganho fixo; autoteste do .exe Windows com o rtl_433 embarcado.

## Apoie o projeto (PT2VHF Support) — publicado na v1.0.12 (pedidos de 02 e 03/12/2026)

**Origem:** pedido do mantenedor de 02/12/2026 (referência Mesh Analyzer v0.7.0), revisto em 03/12/2026 para a referência **v0.7.1** e em 05/12/2026 para a **v0.7.5** ("quero igual ao Mesh"): cartão com marca Pix, QR Code de valor livre e chave embaixo, sem formulário. Issue #40, PR rascunho #41. Branch `claude/project-thread-ui9sul`, a partir de `release/stable-v1.0.11-cat-audio-20261201` (código da v1.0.11). Mesmo contrato, chave, configuração e endereços. Distribuição só pelo site (sem loja), então não há política de loja a considerar.

**Critérios de aceite:**
- [x] Nada é consultado antes de abrir a tela; consulta em segundo plano; falha nunca afeta o restante.
- [x] HTTPS com cadeia/nome conferidos, TLS 1.2+, 8 s, 16 KiB/1 KiB, sem redirecionamento, cookies ou identificador; User-Agent `PT2VHF-SDR-Tool/<versão>`.
- [x] Ed25519 sobre os bytes recebidos antes do JSON; `key_id` confiável e não revogado; algoritmo fixo.
- [x] JSON estrito, esquema fechado (inclui `suggested_amounts`), validade, anti-rollback/replay, cache de 24 h revalidado, bloqueio após falha de segurança, recuo 60 s → 1 h.
- [x] Pix como no Mesh v0.7.5: cartão branco com marca, QR Code de valor livre (da chave validada) e chave embaixo; beneficiário e aviso; sem campo de valor, formulário ou botão de copiar; chave fora do log.
- [x] Desenho do Mesh (introdução e links da v0.7.1, cartão do Pix da v0.7.3/v0.7.5): introdução em duas frases, bloco Pix com faixa `#77B6A8` e marca, "Outras formas de contribuir" lado a lado; tema claro/escuro e tela estreita sem rolagem horizontal.
- [x] Links por comparação exata, conferidos de novo ao abrir, no navegador padrão, com o servidor ao lado.
- [x] Botão no cabeçalho, em Ajuda e em Sobre; 7 idiomas; dados recebidos só como texto puro.
- [x] Painel web sem tela nem rota de apoio.
- [x] Testes portados da referência + chave de produção exata e revogadas vazias.
- [ ] CI aprovado (Linux offscreen e build Windows) na SHA do PR.
- [ ] Executável montado mostrando os meios da configuração publicada no site.
- [x] Mantenedor: colar a chave no aplicativo do banco e conferir o beneficiário (conferido pelo mantenedor em 05/12/2026).
- [ ] Mantenedor: ler o QR Code da tela com o aplicativo do banco e conferir o beneficiário.
- [ ] Marca Pix: conferir contra o arquivo do Banco Central e a necessidade de licença (issue 249 do Mesh Analyzer).

**Estado:** código e testes na branch (PR rascunho). Não homologado, não publicado.

## v1.0.10 — Limpeza e controle da busca de atualizações (28/11/2026)

**Origem:** branch `release/stable-v1.0.10-limpeza-20261128`, a partir da v1.0.9 publicada, com o PR #35 (decisões do mantenedor às perguntas 2, 3, 4 e 6 do Reversa). DCS (pergunta 5) fica para outra versão.

- Removidos `aprs_igate.py`, `ui/igate_panel.py`, `ui/satellite_panel.py` e `TrafficFeedsPanel`; `satellites.py` preservado.
- `check_updates` liga/desliga a busca automática; `auto_update` em `DEFAULTS`.
- `mark_window_close` e `mark_update_exit` ligados.
- **Evidência:** `tests/test_v1_cleanup_decisions.py`, suíte Linux offscreen e autoteste do executável Windows. **Fechamento no Windows real (#8) e OTA ponta a ponta continuam sem homologação.**

## v1.0.9 — Favoritos, Auto contínuo e zoom FFT do waterfall (27/11/2026)

**Origem:** branch `release/stable-v1.0.9-backlog-20261127`, a partir da v1.0.8 publicada. PR #32 (Reversa) e a branch experimental IQ/ONNX não foram incluídos.

- Favoritos em menu suspenso, ordenados por uso (`use_count`/`last_used` em `memories.json`).
- Waterfall: Auto piso/teto contínuo (liga/desliga, padrão ligado).
- Waterfall: zoom FFT (DDC da faixa visível) para resolução real com zoom alto (`pt2vhf/dsp/zoom.py`).
- ACARS e ADS-B: conferidos; já embarcados desde a v1.0.7.
- **Evidência:** `tests/test_v109_backlog.py`, suíte Linux offscreen e autoteste do executável Windows. **Homologação com SDR real (zoom em HF/UHF, CPU) e RF real de ACARS/ADS-B pendentes.**

## v1.0.8 — HF no RTL-SDR Blog V4/V4L (27/11/2026)

**Origem:** branch `release/stable-v1.0.8-v4l-hf-20261127`, a partir da v1.0.7 publicada, com a correção do PR #31 (aplicada sobre a v1.0.7, conflitos resolvidos preservando a troca automática HF/VHF). PR #32 (Reversa) e a branch experimental IQ/ONNX não foram incluídos.

- V4/V4L recebem HF pelo upconverter com o driver RTL-SDR Blog; amostragem direta recusada nesses modelos.
- **Evidência:** suíte Linux offscreen e autoteste do executável Windows. **Homologação com RF real no V4L (7,135 MHz LSB) pendente.**

## v1.0.7 — Decodificadores embarcados e splash do Sat Tool (23/11/2026)

**Origem:** branch `release/stable-v1.0.7-decoders-20261123`, a partir da v1.0.6 publicada (tag `v1.0.6`), com merge dos PRs #29 (decodificadores) e #28 (splash). Nada da branch experimental IQ/ONNX foi incluído.

- **RS41:** fsk_demod (LGPL-2.1) e rs41mod (GPL-3.0) compilados no CI e embarcados em `_internal/sonde_decoders`, com licenças e fonte correspondente; detecção automática (caminho do usuário > embarcado > PATH).
- **ADS-B:** decodificador Mode S nativo; sintoniza 1090 MHz e eleva a amostragem para 2,4 MS/s quando necessário.
- **AIS:** AIS-catcher v0.71 (GPL-3.0) embarcado, alimentado por rtl_tcp local 127.0.0.1 em porta efêmera.
- **ACARS:** decodificador nativo das três frequências 131,550/131,725/131,825 MHz; nova aba Decodificação > ACARS.
- Um modo por vez no mesmo SDR (decisão do mantenedor, sem segundo dongle).
- **Splash:** banner oficial igual ao do Sat Tool, não modal.
- **Evidência:** autoteste do executável Windows com sinais **sintéticos** (RS41, ADS-B, ACARS, AIS). **Homologação com RF real continua pendente** para os quatro modos; issue #1 (RS41) só fecha com IQ e telemetria reais. Crash #8, OTA #18 e RSP físico seguem abertos.

## v1.0.6 — Correções do waterfall e painel lateral (candidata em 22/11/2026)

**Escopo de entrega:** issues #23 e #24 e solicitação de recolher o painel direito do Receptor. Esta candidata **não encerra todo o backlog histórico**; crash Windows #8, OTA em equipamento do usuário #18, recepção RS41 #1, homologação RSP físico e IQ/ONNX experimental permanecem pendentes de evidências específicas.

- **#24 — resolução real do waterfall:** a FFT original (incluindo 32768 bins) permanece em histórico `float16` limitado a 400 linhas. Ao aplicar zoom, o gráfico seleciona os bins RF nativos efetivamente visíveis e os renderiza em colunas limitadas à resolução do viewport. Zooms estreitos deixam de perder resolução na redução global anterior de 32768→2048 bins. Quando necessário agregar bins para a largura da tela, usa média de potência linear em vez de máximo do grupo para evitar ruído artificialmente aumentado.
- **#23 — zoom sem bandas RF fictícias:** o zoom-out acionado manualmente é limitado à largura realmente amostrada (`fs`). Os atalhos de zoom respeitam a largura e os limites da banda recebida, mantendo pan para nova sintonia, VFO e alinhamento FFT/waterfall. Histórico nativo é reapresentado após zoom, pan e redimensionamento.
- **Painel à direita:** opção já existente em `Exibir → Painel de áudio/DSP` recebe botão permanente `Ocultar painel/Mostrar painel` ao lado da barra FFT/waterfall e atalho `Ctrl+Shift+A`. Mantém persistência existente de QSettings, permite expansão horizontal e não reinicia o SDR.
- **QA:** testes Qt com duas portadoras próximas, FFT 32768 / 2,88 MS/s, zoom 100 kHz, reamostragem pela energia média, reconstrução de histórico, limitação de zoom e persistência do painel. Regressão completa Windows/Linux, Setup/Portable, PowerShell OTA e smoke de instalação obrigatórios antes de publicar.
- **Limites:** amostragem real do RTL-SDR é respeitada, sem inventar RF fora de `fs`. A resolução vertical do waterfall depende também da velocidade de linhas e da altura de visualização; qualidade de recepção física ainda precisa de aprovação pelo operador.

**Estado:** alterações em branch `release/stable-v1.0.6-waterfall-20261122`. Não considerar publicado sem release e validação de OTA no domínio.

\n## v1.0.5 — Consolidação de código aprovado (19/11/2026)

- **Escopo:** preservar integralmente os recursos já aprovados e publicados na v1.0.4, partindo da tag v1.0.4, sem reescrever DSP, drivers ou OTA que passaram no CI.
- **Novo contrato de regressão:** `tests/test_v105_stable_contract.py` verifica metadados de versão, RTL/Soapy/RSP, OTA PowerShell `-ProbeOnly`, diagnósticos RS41, waterfall, display e exclusão intencional da IA IQ experimental.
- **Aceite obrigatório:** CI Linux/Windows da SHA exata v1.0.5, executáveis Setup/Portable, SHA-256, smoke tests e disponibilização pública GitHub. OTA Hostinger é aceite separado; não confundir commit no repositório do site com publicação de `update.php`.
- **Sem falso status:** RF real do RSP1 e RS41, integração de drivers nativos RSP, Windows crash #8 e OTA em computador real #18 NÃO foram homologados; PR IQ/ONNX #2 permanece experimental.
- **Notas de versão e evidências:** `docs/RELEASE_1.0.5_STABLE.md`.


## v1.0.4 — Entregas verificáveis e pendências (16/11/2026)

**Origem:** branch `release/stable-v1.0.4-backlog-20261116`, derivada da release v1.0.3 publicada; não confundir código novo com release homologada. Release só pode ser anunciada com testes CI Windows/Linux, instaladores, SHA256 e URLs públicos confirmados.

### Implementações desta candidata
- **P0 OTA — diagnóstico do auxiliar acessível:** botão em Configurações → Atualizações e Ajuda → Testar auxiliar OTA. Usa o PowerShell empacotado com `-ProbeOnly` para confirmar `READY` sem download, instalação, alteração de programas, reinício ou substituição do executável. Registra falhas em `%TEMP%/PT2VHF-SDR-Tool-ota-launch.log`; o resultado deixa explícito que o teste isolado não equivale à atualização completa entre versões. Requer execução em Windows de campo do operador antes de fechar issue #18.
- **P0 RS41 — diagnóstico dos pré-requisitos:** botão `Verificar decodificadores` localiza `fsk_demod` e `rs41mod` sem executá-los; diferencia binários externos ausentes de ausência de frames RF e permite copiar o log. Isso NÃO implementa um decodificador RS41 nativo nem comprova quadro RF válido. Issue #1 permanece aberta até IQ e telemetria reais.
- **P1 SDRplay/Mirics — diagnóstico do backend:** botão na aba Receptor lista identificadores de drivers SoapySDRPlay3 ou SoapyMiri detectados, e orienta quando não encontra nenhum. Não altera drivers USB, não inclui dependências nativas e não declara plug and play completo. Homologação física e empaquetamento seguem pendentes.
- **P1 formulários — dimensões compactas:** controles dos formulários de Áudio/DSP e Configurações deixam de crescer indefinidamente quando maximiza; mantém rolagem adaptativa em telas estreitas, maximizando legibilidade e evitando campos ocupando a largura inteira.
- **Regressões novas:** `tests/test_v104_backlog.py` cobre pré-requisitos RS41, cópia de diagnóstico, botão OTA, forma dos formulários e dois backends RSP. Manter testes pré-existentes e CI Windows com o script real de OTA.

### Bloqueios que NÃO devem ser anunciados como resolvidos
1. **Estabilidade Windows:** issue #8 sem conclusão confirmada em longas sessões de SDR físico.
2. **OTA:** v1.0.3 corrigida em CI, mas falta validação real no Windows do usuário e uma atualização efetiva entre duas versões.
3. **MSi-SDR RSP1:** SoapySDR/SoapySDRPlay3/SoapyMiri e USB drivers ausentes no pacote; recepção física não homologada.
4. **RS41 e outras radiossondas:** decodificadores externos ainda necessários e RF válido não comprovado.
5. **IQ/ONNX:** permanece experimental no PR #2, sem rótulos de RF reais suficientes; não integrar automaticamente.
6. **Mac/Linux:** ausência de pipelines de distribuição homologados e de imagem splash original. Banner textual é substituto temporário reconhecido, não requisito visual final.
7. **Histórico:** `main` ainda está na linha v0.13.x; release tag/PRs permanecem separados. Consolidar main e fechar PRs só após revisão de histórico e estratégia de merge.

---


## P0 — v1.0.1: checkbox do upconverter externo desabilitado durante recepção (14/11/2026)
- **Relato do mantenedor:** checkbox do conversor aparece desligado/inacessível na v1.0.0 quando o SDR está ligado. `ReceiverPanel.set_running(True)` desabilitava checkbox e spinbox por design, sem permitir reconfiguração enquanto recebia.
- **Correção candidata no PR #16:** controles continuam habilitados para fontes RTL-SDR/rtl_tcp/SoapySDR; alteração dispara debounce Qt de 400 ms e `stop_source()` seguido de `start_source(source_options())`, evitando mudar frequência de LO durante bloco IQ. Durante troca o scanner e gravação são interrompidos; os parâmetros são salvos e novo estado é indicado na barra de status.
- **Diagnóstico visível:** linha `RF: ... MHz | SDR: ... MHz` converte RF exibida para hardware com o offset opcional (por padrão 100 MHz, desabilitado). Tooltip explica reinício automático e diferença para conversor interno RTL-SDR Blog V4.
- **Validação:** testes Qt de estado em recepção, emissões, preview em +100/+125 MHz, fontes não suportadas e regressão de direct sampling com offset físico. CI Windows, instalação Setup/Portable e hardware RF real devem ser verificados antes da distribuição pública.
- **Versão corrigida:** v1.0.1, sem sobrescrever artefatos imutáveis da v1.0.0.
- **Site:** não confundir commit em `PT2VHF-Site/main/updates.json` com implantação em `www.pt2vhf.com`. Em 14/11 o endpoint real ainda anunciou 0.13.2 apesar de Git já conter v1.0.0.


## P1 — compensação de upconverter externo +100 MHz (PP5AX) — candidato v1.0 (14/11/2026)
- **Pedido:** PP5AX (Carlos) utiliza SDR Anauzer com conversor externo que soma nominalmente 100 MHz. Exibir 7,100 MHz quando o hardware estiver em 107,100 MHz.
- **Implementação candidata:** `pt2vhf/sources/frequency_translation.py` envolve a fonte RF e traduz `set_center_freq`/`check_freq`; a interface, o motor DSP, VFO, memórias e waterfall continuam operando em RF aparente. Controles `Usar conversor externo` e `Deslocamento externo` na aba Receptor, com valor padrão de 100 MHz mas função desativada por padrão; ajustes somente com recepção desligada.
- **Cálculo:** `f_hardware = f_RF + offset`; suportado deslocamento assinado de ±1500 MHz, sem inversão de espectro. SDRs de arquivo IQ e simulador não recebem a conversão. Correção de direct sampling prioriza frequência *do hardware*, evitando limitar VHF/UHF por uma configuração HF guardada.
- **Testes:** adaptação unitária determinística e GUI, regressão sem offset, limites da frequência física, caminho do driver real e waterfall. **Não homologado com Anauzer real.** Não confundir com o upconverter *interno* RTL-SDR Blog V4.
- **Limites conhecidos:** perfil ainda não segregado por dispositivo, necessidade de avaliar mistura com inversão de espectro, ensaio CAT/Scanner/Web/recordings e homologação RF. Somente candidato de código, **não considerar concluído/publicável**.
- **Issue:** https://github.com/alexpmr/PT2VHF-SDR-Tool/issues/13


## P1 — caixas de seleção desmarcadas invisíveis no tema escuro (12/11/2026)
- **Falha relatada com captura de tela:** checkboxes de **NB, NR e demais opções** quase desaparecem quando não selecionados; o estado marcado fica visível, mas a borda escura do desmarcado se confunde com o fundo do painel.
- **Correção candidata:** `STYLE` global de `pt2vhf/ui/main_window.py` define explicitamente `QCheckBox::indicator:unchecked` com borda clara de 2 px, interior contrastante, estado hover laranja e estilos separados para marcado/desabilitado. A regra abrange painéis de áudio, decodificadores e configurações, inclusive versões Windows/Linux/macOS.
- **Teste:** `tests/test_checkbox_dark_theme.py` verifica seletores QSS para estados marcado/desmarcado/desabilitado e alternância Qt. Necessária conferência visual em Windows real (tema escuro, DPI 100/125/150%) e nos demais sistemas para homologar contraste e marca de seleção.
- **Status:** correção implementada no PR #10 para v1.0.0; CI e validação visual ainda pendentes. O bloqueio P0 de encerramento inesperado impede release pública.

## P1 — pacotes Linux .deb/.tgz e macOS .app/.dmg (12/11/2026)
- **Distribuição solicitada:** além de Windows Setup/Portable, gerar e verificar **Linux x86_64 e ARM64** em formatos `.deb` e `.tgz`, e **macOS Apple Silicon (arm64) e Intel (x86_64)** em formatos `.app` (dentro de `.app.tgz`) e `.dmg`, com instalação independente e ícone.
- **Implementação:** `packaging/pt2vhf_unix.spec` produz binário nativo de cada plataforma com o splash original embutido; `packaging/package_unix.py` gera pacotes Debian, tarball portátil, bundle macOS e imagem DMG, com SHA-256; workflow `.github/workflows/qa-v1-platforms.yml` executa QA Windows/Linux/macOS em runners nativos e só empacota se o banner real estiver commitado.
- **Integridade e compatibilidade:** verificar o JPEG dentro de todos os pacotes, executável, pacote Debian e launchers .desktop; informar requisitos de driver/udev no Linux. No macOS informar status de assinatura e notarização Apple; não alegar binários assinados se não existirem certificados.
- **OTA:** não oferecer autoaplicação de `.deb`, `.tgz` ou `.dmg` até implementar e testar mecanismo específico seguro para essas plataformas. O OTA Windows seguirá com handshake e instalação controlada.
- **Aceite:** builds reais na matriz de arquiteturas, verificação de hashes/assinatura quando disponível, instalação e execução em hardware Linux/macOS, smoke de interface gráfica e dispositivo SDR. **Estado:** scripts e workflow de QA criados, compilação final bloqueada porque o JPEG do usuário ainda não foi carregado para o GitHub e porque a regressão P0 de crash permanece aberta.

## P0 — OTA baixa, fecha aplicativo, mas não executa instalador (12/11/2026)
- **Sintoma observado pelo usuário no Windows:** o OTA conclui o download e fecha a interface, porém a instalação aparentemente nunca se inicia. **Hipóteses, não causas confirmadas:** processo PyInstaller/SDR ainda vivo, auxiliar PowerShell não iniciado, espera silenciosa de até 90 segundos, instalação Inno Setup oculta (`/VERYSILENT`) ou falha antes de registrar resultado.
- **Código a investigar:** `pt2vhf/updater.py:apply()` cria `apply-update.ps1` por `subprocess.Popen` e `UpdateController._on_downloaded()` chama `quit_for_update()` sem protocolo de confirmação de inicialização do auxiliar; `scripts/apply-update.ps1` aguarda pai e descendentes até 90 s silenciosamente e só então executa o Setup; `quit_for_update()` agenda `QTimer.singleShot` **depois de `QApplication.quit()`**, quando o event loop já pode não disparar o watchdog. O Setup é silencioso, portanto a ausência de janela sozinha não comprova que ele não iniciou.
- **Correção P0 requerida:** handshake verificável entre app e auxiliar **antes** de fechar; log de fases em `%TEMP%\PT2VHF-SDR-Tool-ota-helper.log` (launch, wait, installer, exit code, relaunch); tempo de espera limitado, identificação rigorosa do PID antes de qualquer encerramento e nenhuma terminação arbitrária de outros programas; fallback com mensagem de erro e link manual se o auxiliar não iniciar. Após fechamento normal, instalador inicia automaticamente e aplicação reabre ou registra erro; evitar deadlock no PyInstaller onefile e no instalador.
- **QA obrigatório:** Windows real Setup/Portable e teste de atualização entre **duas versões diferentes** (não apenas reinstalar a mesma versão), com SDR ligado e desligado, processo filho persistente, falha do script, falta de permissões, arquivo em uso, driver RTL; confirmar logs e comportamento visível, rollback de portátil e SHA-256. Não prejudicar validação dos URLs/hashes e não reativar OTA público suspeito sem resolução.
- **Status:** incidente registrado; causa ainda depende dos logs da instalação do usuário e dos testes do novo protocolo. A v1.0.0 continua bloqueada pelos demais P0 (crash #8, artefato splash, QA de plataforma).

## P0 — próximo lançamento público: v1.0.0 (solicitação de 12/11/2026)
- **Versionamento obrigatório:** a próxima release pública do **PT2VHF SDR Tool** deverá se chamar **1.0** (tag e metadados SemVer **`v1.0.0`**, exibição pode ser **v1.0**). Não criar v0.13.4 como próxima versão pública. Preservar histórico antigo e a rota de migração OTA de 0.13.x.
- **Condição P0 de estabilidade:** não publicar v1.0.0, nem reativar v0.13.3 no site, até investigar e corrigir o encerramento inesperado registrado na issue #8; manter recomendação pública provisória da v0.13.2. IA IQ/ONNX continua experimental no PR #2 até RF real homologado.
- **Implementação:** versão `1.0.0` preparada apenas na branch `feature/splash-v1.0`; sem tag, release, merge ou alteração do catálogo da hospedagem antes de QA Windows/Linux e estabilidade de bancada.

## P0 — RTL-SDR R820T preso na faixa de amostragem direta (12/11/2026)
- **Sintoma relatado em Windows:** erro `Frequência fora do alcance` ao tentar sintonizar **155,930 MHz**, anunciando limite indevido **0,5–28,8 MHz**, apesar de o mesmo dispositivo operar em **433 MHz** em outro computador. O usuário informa que o modelo anuncia cobertura ampla de 0,1 MHz a 1,7 GHz; não generalizar 100 kHz como limite confiável de todo sintonizador R820T sem identificação do hardware.
- **Causa identificada no código:** `tuning_range()` restringe a 0,5–28,8 MHz quando `direct_sampling` I/Q está ativo. A preferência fica gravada e era reaplicada no início, bloqueando VHF/UHF mesmo com o tuner R820T funcional. Essa faixa é **do caminho de amostragem direta HF**, não da cobertura total dos modos do dispositivo.
- **Correção candidata no PR #10:** `select_direct_sampling_mode()` seleciona **tuner (modo 0)** automaticamente ao sair de HF para acima de 28,8 MHz; restaura ramo I/Q anteriormente escolhido quando retorna abaixo de 24 MHz, sem selecionar automaticamente uma entrada HF que nunca tenha sido habilitada pelo usuário. `MainWindow` sincroniza configuração e seletor visual, inclusive em reconexão/inicialização; botões VHF/UHF não ficam desabilitados pelo estado HF armazenado.
- **QA:** testes com fonte simulada de 155,930 MHz, 433,920 MHz, 14,2 MHz, inicialização com preferência antiga, mudança manual de modo e disponibilidade de 70 cm. Ainda **pendente teste em dongle físico** e no Windows do usuário. Testar também transição em scans, reinícios e bibliotecas padrão/Blog, sem perder IQ; analisar `source_msg` e logs se houver erro do driver.
- **Importante:** não ampliar cegamente o limite inferior para 0,1 MHz sem confirmar o hardware, biblioteca e caminho HF do dispositivo. **Status:** código e regressões adicionados à branch `feature/splash-v1.0`, CI em execução, aguardando homologação.
  
## P1 — medidor compacto de recursos no cabeçalho superior (12/11/2026)
- **Referência visual:** imagem enviada pelo usuário, bloco pequeno e escuro, duas linhas **CPU** e **RAM**, percentagem com uma casa decimal, consumo de memória em **MB**, etiquetas em ciano, valores claros e indicador verde, sem ocupar a área principal do LCD/waterfall.
- **Escopo:** medir **somente o processo PT2VHF SDR Tool**, não a CPU/RAM de todo o Windows; mostrar tooltip explicando a origem. CPU normalizada pela capacidade total dos núcleos lógicos, RAM = memória física residente (working set/RSS; no macOS o fallback nativo informa pico de RSS).
- **Posição:** lado direito do cabeçalho superior, entre o seletor de idioma e a hora UTC, sem retirar funções existentes. Deve seguir o cabeçalho quando o modo apresentação o oculta.
- **Atualização/eficiência:** coleta leve em intervalo de **2 segundos**, sem serviço externo, rede, dependência adicional nem thread de sondagem. Sem dados disponíveis, exibir travessão, não um valor fictício; limitar CPU a 0–100%.
- **Implementação candidata:** `pt2vhf/resource_monitor.py` (CPU via relógio de CPU e tempo real; RSS via API nativa Windows, /proc no Linux e fallback macOS) e `pt2vhf/ui/resource_meter.py` (componente Qt compacto). Integrado a `MainWindow._build_header` na branch `feature/splash-v1.0`.
- **Aceite:** testes de cálculo, dados ausentes, renderização Qt, posição no cabeçalho e atualização de valores; conferir visualmente em monitor pequeno e com SDR real, inclusive se o processo ultrapassar 1 GB de RAM. **Estado:** implementação e testes adicionados ao PR #10; CI e homologação visual pendentes. Não liberar v1.0.0 enquanto a regressão P0 de encerramento espontâneo não estiver resolvida.

## P1 — splash de abertura com banner PT2VHF (12/11/2026)
- **Referência:** copiar a experiência do splash do `alexpmr/PT2VHF-Sat-Tool` **v1.7.2** (`sat_tool/app.py`, `show_official_site_notice`).
- **Imagem:** arquivo do usuário *Powered by www.PT2VHF.com* com sete aplicativos (APRS Client for PC/Android, SAT Tool, QSL Manager, SDR Tool, Mesh Analyzer, Prop Tool HF e Prog Tool), convertido offline para JPEG **1200 × 675 px**, sem cortes. Armazenar em `pt2vhf/assets/branding/welcome-banner.jpg`.
- **Comportamento:** substituir o aviso textual atual pelo banner completo, clicável para `https://www.pt2vhf.com`; rodapé com link, botão **Fechar**, contador discreto `⏱ 10 s` e barra laranja decrescente, fechamento automático após 10 s ou imediato pelo botão.
- **Compatibilidade:** manter a política de abertura já existente em `MainWindow._wire` (agendamento de 1800 ms e respeito a `PT2VHF_NO_STARTUP_DIALOGS`), seguido pelo aviso da última atualização; não interferir nos modos `--selftest` e `--screenshot`.
- **Pacotes:** JPEG obrigatório em todas as distribuições Python/setuptools e PyInstaller, incluindo Windows Setup/Portátil e builds futuros Linux/macOS. `pt2vhf.spec` deve falhar se o asset não estiver presente; verificar o arquivo em ambos os executáveis no CI.
- **QA:** testes Qt de clique, escala proporcional, temporização e fechamento; smoke de empacotamento e screenshot real com o banner. **Estado:** código/testes e preparação da release na branch `feature/splash-v1.0`; upload do JPEG para GitHub, CI e homologação ainda pendentes. Não declarar concluído apenas com layout implementado.

## P1 — duplo clique no waterfall: sintonizar e centralizar (11/11/2026)
- **Solicitação:** dois cliques sobre um ponto válido do waterfall devem **sintonizar o VFO naquela frequência e centralizar essa frequência na área visível**, mantendo o nível atual de zoom. Isso deve atualizar LCD, passband e marcadores sem mudar o modo nem alterar indevidamente a frequência central RF do dispositivo.
- **Comportamento anterior:** `SpectrumWaterfall._clicked()` executava `reset_zoom()` para todo duplo clique, sem emitir sintonia. Por isso o comando não sintonizava nem centralizava a frequência selecionada.
- **Implementado para revisão na branch `fix/waterfall-double-click-center`:** evento `centerTuneRequested` envia a frequência calculada da posição do cursor, ajustada ao passo do canal; `MainWindow.select_transmission_centered()` primeiro valida/sintoniza, depois chama `center_on_vfo()`, preservando zoom. O duplo clique no **espectro superior** continua restaurando o zoom total, comportamento preexistente. Cliques simples e arraste do passband continuam inalterados.
- **Restrições:** não executar se o ponto estiver fora do IQ efetivamente recebido, nem centralizar se a sintonia for rejeitada pela fonte SDR. Sem IQ adquirido, não alterar VFO.
- **Aceite:** testes Qt em monitor pequeno, com pan/zoom e RF válido/inválido, incluindo recepção real; conferir que VFO/LCD e visualização estão sincronizados. **Estado:** código e testes enviados ao PR experimental de UI; aguardar CI e homologação visual/SDR antes de liberar como concluído.

## P0 — OTA redireciona ao navegador em clientes antigos (11/11/2026)
- **Falha reproduzida por inspeção do código da v0.13.0:** `is_official()` somente aceita o caminho direto `/downloads/sdr-tool/<arquivo>` sem query; o servidor `update.php` entrega `/download.php?product=sdr&file=<arquivo>`, o que deixa `UpdateInfo.file=None`. O método `UpdateController._on_checked()` então chama `QDesktopServices.openUrl()` em vez de baixar/instalar. É uma incompatibilidade de protocolo, não uma falha do usuário.
- **Correção de compatibilidade já lançada no cliente v0.13.1:** reconhece `download.php` e permite apenas redirecionamentos seguros para o asset exato da release GitHub, com SHA-256 e tamanho obrigatórios. O servidor ao vivo oferece tipos instalador e portátil para v0.13.1.
- **Limite de migração:** clientes v0.13.0 compilados não podem receber retroativamente a nova validação de URL; requerem uma **instalação manual única** da v0.13.1 ou superior, salvo se for criada e homologada uma ponte legada no servidor que sirva o pacote sem redirecionamento. Não alegar OTA recuperado na v0.13.0.
- **Prevenção de regressão (PR #5):** não abrir navegador como substituto silencioso do OTA; diagnosticar URL, hash, tamanho ou ausência de pacote, manter o executável intacto e testar o comportamento da GUI Qt em modo manual e automático.
- **Aceite futuro:** testar atualização real `0.13.1 → próximo estável` no Windows Setup e Portable através do manifesto público, incluindo download completo, SHA-256, reinício, notas e backup/rollback.

## Release estável v0.13.2 — progresso no waterfall (11/11/2026)
- **Branch candidata:** `release/stable-v0.13.2`, derivada da v0.13.1 na `main`; **não mesclar o PR neural experimental #2**.
- **Waterfall, clique e arraste:** reforçado o filtro de eventos de mouse para permitir sintonia somente na faixa IQ adquirida. Cliques no espaço vazio por pan/zoom não mudam o VFO; passband arrastado para fora da faixa é restaurado. Implementado em código, **aguardando testes CI Linux/Windows e conferência em SDR real**.
- **Regressão:** novo `tests/test_waterfall_click_to_tune.py` cobre mapeamento cena→frequência, arredondamento, passband e limites de sinal.
- **OTA da v0.13.1:** correção do download e testes Windows já fazem parte da main; não confundir com site público sincronizado. Issue Hostinger/GitHub→site: https://github.com/alexpmr/PT2VHF-Site/issues/18.
- **Para release:** conferir PR/CI (inclusive job Windows verdadeiro), gerar assets com SHA-256 e só declarar publicação após validar atualização do site, `updates.json`, `update.php` e links. IA IQ/ONNX segue fora do produto estável.

Itens registrados pelo mantenedor. Implementar somente com solicitação de versão; distinguir código, testes, homologação e publicação.

## Handoff para Claude Code — 09/11/2026 (revisão de backlog e testes)
- **Escopo desta revisão:** documentação somente; sem alterações no DSP/UI, treinamento, build, release ou publicação.
- **Branch estável:** `main`; último commit documental identificado: `03e06eccb7599eec3fafa7dac5cf63f84ef6dd3a`. Release Windows v0.13.0 conforme registro existente acima. Não confundir com PR #2.
- **P0 OTA:** atualizar automaticamente (download, integridade, aplicação, restart e notas da versão uma única vez). O manifesto do site e a validação de URL do cliente são incompatíveis; download manual não satisfaz o aceite. Exigir teste de ponta a ponta em Windows Setup e Portable, com redirect autorizado, falhas, rollback e SHA-256.
- **P0/P1 recepção real:** RS41 reconhecida no waterfall mas ainda sem prova de decodificação válida; S-meter corrigido em código, sem calibração RF; bandas/LCD com escala e filtragem de capacidade implementadas, aguardando testes físicos e visuais; transcrição/RNNoise sem homologação de qualidade/latência/CPU.
- **Nova solicitação:** clique no ponto escolhido do **waterfall** deve sintonizar o receptor nessa frequência. Implementar conversão pixel→frequência conforme centro, span, zoom e pan; tratar inversão/offset do espectro, waterfall redimensionado, cliques e arrastos; não sintonizar em regiões fora de faixa/capacidade do SDR; atualizar VFO/LCD/marcadores com teste Qt determinístico e confirmação com hardware.
- **IQ/ONNX:** branch `feature/iq-signal-classifier`, PR #2 (draft/aberto, head `8cc7fb278c0e80a76750256c662b13373d840cc6`). O workflow experimental define treinamento/export de candidatos sintéticos v2–v5, paridade ONNX, ensaios de estresse/OOD e smoke WAV sintético. **Definição de pipeline não é execução comprovada:** o único run vinculado ao SHA do PR encontrado nesta revisão foi `Testes (build Windows sob demanda)` #270 (success); não foi comprovado o sucesso do workflow experimental de treinamento/export nesse SHA. Não relatar pesos/modelos homologados apenas por existirem scripts e testes.
- **Testes já descritos no código/docs:** suíte de unitários IQ, contratos de reamostragem, workers, auditoria de captura/holdout/sessões, geradores sintéticos, comparação de modelos v2–v5 e checksums; os resultados detalhados de execução recente do workflow experimental não foram obtidos nesta revisão. Marcar como **previstos/documentados** até recuperar logs e artefatos.
- **Bloqueios ONNX:** sem conjunto independente de IQ RF real rotulado, sem métricas de confusão/recall por classe em RF, sem validação robusta de UNKNOWN/OOD e WFM, sem aferição de CPU/latência com SDR em uso. Não integrar modelo ao VFO automaticamente nem publicar como detector operacional. Requer aprovação do operador dos rótulos e logs de CI da SHA exata.
- **Prioridade de retomada:** (1) corrigir e testar OTA; (2) verificar logs/artifacts e falhas do workflow experimental na branch do PR #2; (3) obter dataset privado IQ RF em WAV PCM16 estéreo 48 kHz, com sessões independentes e auditoria; (4) avaliar v2–v5 nos mesmos dados reais; (5) implementar clique-to-tune waterfall com testes; (6) homologar RS41, S-meter, LCD e transcrição em bancada.
- **Sem falsa conclusão:** "implementado em código", "CI aprovado", "testado sinteticamente", "homologado em RF real" e "publicado" são estados distintos. Não mesclar PR #2 na `main` ou promover modelo experimental sem critérios de aceite.
- **Retomada no Claude Code:** leia `CLAUDE.md`, `BACKLOG.md` e este handoff, confira `git status`, SHA/branch, PR #2, logs do Actions e evidências atuais antes de codificar. Registre testes com comando, saída, run URL, versão, ambiente e resultado.

## P0 — restaurar OTA automático com instalação e notas da versão (09/11/2026)
- **Falha confirmada:** ao detectar uma versão nova, o programa anuncia a atualização, mas abre a página no navegador em vez de baixar e instalar. O site publica `download.php?product=sdr&file=...` (com entrega/redirect da release), enquanto `updater.is_official()` aceita apenas caminho `/downloads/sdr-tool/<arquivo>` sem query/redirecionamento. `UpdateController._on_checked()` utiliza o navegador quando `UpdateInfo.file` é `None`.
- **Comportamento solicitado:** nos builds Windows instalador e portátil, a verificação automática detecta nova versão, inicia **download no próprio aplicativo**, exibe progresso/estado, valida tamanho e SHA-256, aguarda janela segura para aplicação, encerra o processo, aplica Setup silencioso ou substitui EXE portátil com backup e reabre a versão nova. Preservar configuração, memórias, dados e poder recuperar a edição portátil anterior se falhar.
- **Novidades após atualizar:** **na primeira abertura da nova versão instalada**, exibir uma única vez um diálogo com versão, data e notas de lançamento oficiais (texto não executável), registrando a última versão cujas novidades foram exibidas. Não reapresentar em cada abertura nem confundir o anúncio institucional de abertura com as novidades da release.
- **Contrato seguro de download:** corrigir compatibilidade site/cliente e validar URL/domínio/arquivo/versão antes do download; se houver redirecionamento, restringir estritamente a origem e o caminho esperado da release GitHub, com arquivo/tamanho/hash correspondentes ao manifesto do site. Rejeitar destinos arbitrários, alteração de esquema, hash ausente, download incompleto, substituição de executável sem validação ou downgrade involuntário. Não enfraquecer assinatura/controle de integridade para corrigir o OTA.
- **Falhas/aceite:** erro de rede, arquivo corrupto, HTTP 302, proxy e ausência de permissão devem gerar diagnóstico e opção de tentar novamente, sem abrir navegador como fluxo padrão. Diferenciar instalação normal, portable e código-fonte (sem auto-instalação para fonte). Testar 0.12.0 → 0.13.0 em Windows real e fluxo completo de próxima versão, inclusive retomada/rollback, histórico de novidades, reinício automático, progresso e `update.php` público. **Status: backlog, ainda sem implementação ou homologação.**

## Estado da v0.13.0 — 09/11/2026
- **Publicado:** GitHub Release v0.13.0 com Setup/Portable Windows x64, hashes SHA-256 e build CI Windows/Linux aprovado (SHA `067920719c69eda68b5c5c850d09ca731f257fae`).
- **Site:** catálogo público `updates.json` e endpoint `update.php?product=sdr` anunciam v0.13.0. Downloads passam pelo site e seguem até a release do GitHub. O workflow de segmentação dos arquivos no repositório do site falhou antes de executar os passos.
- **Pendente P1 — OTA:** `update.php` fornece URLs `download.php?product=sdr&file=...`, mas o `updater.py` somente aceita `/downloads/sdr-tool/...` e não segue redirecionamentos. **Atualização automática não homologada**; manter SHA-256/tamanho/origem oficial ao corrigir. Download manual disponível na página oficial.
- **Pendente de homologação:** testes com SDR real (RS41, bandas, S-meter), interface Windows em monitores diversos e qualidade de transcrição. Decodificadores RF adicionais seguem no backlog.


## P1 — tamanho ajustável do LCD e ocultação de bandas incompatíveis (09/11/2026)
- **Redimensionamento pelo usuário:** permitir aumentar ou reduzir o tamanho do display LCD diretamente na interface ou em `Configurações → Display`, com controle claro e previsível; salvar a **última dimensão/escala escolhida** nas preferências e restaurá-la após reiniciar o aplicativo.
- **Escala uniforme:** redimensionar proporcionalmente todos os elementos do LCD — frequência, fontes, segmentos, S-meter, indicadores, teclas de modo, matriz de bandas e áreas clicáveis — sem distorção, recorte, sobreposição ou perda de cliques. Preservar a proporção original ao maximizar/restaurar, trocar monitor, reduzir a janela ou usar modo apresentação; limitar temporariamente a escala ao espaço disponível sem substituir o tamanho preferido salvo.
- **Bandas incompatíveis não aparecem:** na matriz de seleção rápida dentro do LCD, **ocultar completamente** as bandas fora do alcance do SDR atualmente selecionado/conectado; não exibir botões esmaecidos ou clicáveis para essas bandas. Determinar a compatibilidade por capacidades efetivas do dispositivo/fonte (incluindo direct sampling, conversores e limitações do driver), sem tratar ausência de suporte como autorização para sintonizar.
- **Atualização dinâmica:** recalcular os botões visíveis ao conectar/desconectar, trocar fonte ou receptor, alterar direct sampling ou atualizar as capacidades reportadas pelo driver. Exibir apenas a interseção entre bandas configuradas pelo usuário e bandas realmente disponíveis; não apagar da configuração as preferências de bandas ocultadas. Sem capacidade conhecida, não inventar suporte; apresentar estado de receptor/capacidade ainda não identificada.
- **Layout/aceite:** reorganizar a grade de até 5 colunas conforme a quantidade de bandas disponíveis sem espaços vazios ou controles sobrepostos; verificar RTL-SDR V3/V4 (inclusive HF), simulador, rtl_tcp e SoapySDR quando houver hardware; conferir persistência após reinício, monitores de tamanhos diferentes, os 5 temas, modo apresentação e cliques após escala. Testes Qt automatizados e homologação visual em Windows.
- **Precedência:** este pedido substitui a regra anterior de `bandas indisponíveis esmaecidas`; o redimensionamento automático existente não atende sozinho à exigência de **ajuste manual persistente**.
- **Status:** escala persistente e ocultação de bandas implementadas na v0.13.0, com CI e build Windows aprovados e catálogo publicado no site; faltam homologação visual/SDR real e correção do OTA.

## Legendas ao vivo — atualização de interface (09/11/2026)
- **Implementado no código (sem nova release):** a aba `Legendas ao vivo` sai de Scanner e passa a `Ferramentas → Legendas ao vivo`, reservada a histórico e exportação CSV.
- **Ferramentas → Transcrição:** download e escolha de modelo Whisper, idioma, habilitação de legendas e opção de transcrever gravações do Scanner concentrados no mesmo lugar.
- **Popup de transcrição:** quando legendas são habilitadas, abrir a aba principal `Receptor` e sobrepor janela contrastante com **somente o texto reconhecido** (sem frequência, horário, indicativos ou modo). Mostrar mensagem de espera antes da primeira fala; remover imediatamente o popup ao desativar. Atualizar os trechos reconhecidos a cada resultado do worker sem bloquear RF/áudio.
- **Navegação complementada em código:** `Decodificação` reúne ADS-B, Sondas Meteorológicas, AIS e APRS/DTMF/CTCSS; aba principal Satélites removida sem apagar biblioteca orbital.
- **Falta homologar:** testes Linux/Qt, teste visual Windows pequeno/máximo, recepção com fala real, desempenho de CPU e publicação de novo instalador/site/OTA. Não declarar liberado sem CI e artefato verificados.

## Reorganização da navegação — solicitada em 09/11/2026
- **Criar aba principal `Decodificação`** e agrupar nela, como subabas, **ADS-B**, **Sondas Meteorológicas** e **AIS**, retirando essas três abas da navegação principal sem perder suas telas e funcionalidades.
- **Remover a aba principal `Satélites`** da interface, sem deixar guia ou página vazia. O pedido é de remoção da aba; não autoriza, por si só, apagar dados ou módulos de previsão e controle de satélites do código.
- **Critérios de aceite:** as três seções de decodificação continuam acessíveis em `Decodificação`, com estados e recursos preservados; `Satélites` desaparece da navegação principal; conferir layout estreito, modo apresentação e traduções dos títulos.
- **Precedência:** este pedido substitui a orientação anterior do backlog que determinava manter ADS-B, AIS e Sondas Meteorológicas como abas principais separadas.

### Ferramentas e sinais auxiliares — 09/11/2026
- **Criar a aba principal `Ferramentas`**, caso ainda não exista, e nela a subaba **`Transcrição`**. Centralizar nessa subaba as **configurações de transcrição de áudio** atualmente expostas em `Scanner → Legendas ao vivo` (escolha de modelo Whisper tiny/base/small, download e status do modelo, idioma/detecção automática e parâmetros de transcrição existentes). Evitar opções de configuração duplicadas em outras abas.
- **Preservar a experiência de legendas em tempo real** sob o LCD quando ativadas. Manter acessíveis as legendas reconhecidas, histórico e exportação CSV; a reorganização não deve desativar recursos já funcionais.
- **Mover `APRS / DTMF / CTCSS` de `Scanner` para `Decodificação`**, como quarta subaba, preservando seus controles e decodificação. O protocolo correto é **DTMF** (não "DTML").
- **Navegação desejada em `Decodificação`:** ADS-B | Sondas Meteorológicas | AIS | APRS / DTMF / CTCSS.
- **Aceite:** os controles de transcrição aparecem em `Ferramentas → Transcrição`; `Scanner` não apresenta mais abas duplicadas de configuração ou `APRS / DTMF / CTCSS`; quatro subabas operacionais em `Decodificação`; manter recursos, estado, ajustes persistidos, traduções e responsividade.

## Revisão v0.12.0 — IA neural e transcrição
- **IA neural na fonia:** RNNoise (RNN) em worker 48 kHz, ativa em NFM/AM/USB/LSB/DSB, com controle de intensidade e fila limitada. Não interfere nos dados IQ, APRS nem no S-meter.
- **Transcrição local:** faster-whisper/CTranslate2 no empacotamento e modelos tiny/base/small baixados por solicitação explícita. Recepção ao vivo gera legendas com frequência, horário, idioma e indicativos; WAV do Scanner usa o mesmo modelo.
- **Testes:** mock RNNoise, buffering, fila sob sobrecarga, bypass digital, modelo local sem rede, transcrição em worker e autoteste de dependências nos executáveis.
- **Ainda pendente:** homologação SDR/RF real, análise de latência e CPU no Windows, tradução de voz, IA de IQ/filtragem adaptativa, CW neural, métricas SNR comparativas e demais decodificadores RF. Não confundir inclusão da IA de áudio com conclusão total de IA descrita no backlog.
- **Distribuição:** versão pronta somente após build Windows completo, publicação e SHA-256; site e OTA verificados separadamente.

## Revisão da v0.11.0 — status por evidência
- **LCD responsivo e matriz de bandas (implementados em código):** desenho em escala uniforme, botões em 5 colunas na área solicitada, sem banda abaixo dos modos. Faltam screenshots/homologação pelo operador em Windows e monitor pequeno.
- **S-meter preso em sete barras (correção em código):** o valor inicial de -127 dBm acendia 7 segmentos mesmo antes de amostra válida. Agora o medidor inicia sem barras, exige leitura IQ recente, recalcula segmentos e informa dBFS/dBm no tooltip. Falta validar com antena/receptor físico e calibração.
- **RS41 (hipótese técnica corrigida, P0 ainda aberto):** corrigida janela incompatível do fsk_demod (FI +12 kHz, máscara ±5 kHz); agora centro em 0 Hz e busca -5/+5 kHz. Teste de recepção de RS41 real continua obrigatório. A instalação fsk_demod/rs41mod continua separada.
- **Não concluídos:** além da homologação RS41, continuam IA neural, SSTV, DMR/D-STAR/C4FM, ADS-B/AIS nativos, tradução integral da interface e voz, ACARS/POCSAG, NOAA/Meteor, KiwiSDR e demais itens descritos abaixo. Não declarar "100% do backlog atendido".
- **Site:** não considerar publicação/OTA concluídos sem manifesto e arquivos públicos verificados.

## Falha P1 — S-meter / intensidade de sinal fixa em sete barras vermelhas (08/11/2026)
- **Relato do operador:** o indicador gráfico de intensidade de sinal permanece exibindo **sete barras na cor vermelha**, sem acompanhar variações reais de intensidade ou a mudança de frequência, mesmo recebendo transmissões distintas. Tratar como **falha funcional aberta**, ainda sem causa comprovada.
- **Fluxo existente a inspecionar:** `Receiver.process()` mede a potência do IQ filtrado em `rx.signal_db` (`pt2vhf/dsp/receiver.py`); `SDREngine.process_block()` publica `status["signal_db"]`; `MainWindow._tick()` converte `dbfs_to_s_units(..., s_meter_cal)` e chama `LCDDisplay.set_signal()`; `LCDDisplay._draw_smeter()` desenha a barra colorida e a indicação de pico. Investigar cada estágio para determinar se o valor congela no DSP, status, conversão/calibração, atualização do widget ou pintura; não presumir falha visual sem comparar medições.
- **Diagnóstico de escala:** verificar a inconsistência entre o comentário de faixa do S-meter e o limite efetivo da escala (`lo=-147 dBm`, `S9=-93 dBm`, `hi=-33 dBm`), o offset `s_meter_cal`, arredondamento do número de segmentos, retenção de pico (`_peak`) e regiões de cor vermelha. O medidor deve ser proporcional ao valor medido, não a uma quantidade fixa de barras ou ao squelch/AGC do áudio.
- **Testes reproduzíveis:** comparar sem sinal/antena, ruído de fundo, portadora fraca, média e forte; trocar de frequência, modo, ganho e fonte (RTL-SDR real e simulador). Registrar amostras de `signal_db` (dBFS), dBm calibrado, unidade S e `lit/peak` em segmentos por segundo. Confirmar atualização contínua do valor digital e da barra, inclusive em tema âmbar e nos demais temas.
- **Aceite:** o número de segmentos acesos sobe e desce acompanhando a potência do canal selecionado; o trecho vermelho só aparece ao ultrapassar o nível correspondente da escala; o marcador de pico decai no tempo correto; os valores numéricos e gráfico representam a **mesma leitura**. Ausência de sinal deve mostrar leitura baixa e sinal forte deve aumentar; testes automatizados com níveis IQ conhecidos e teste de bancada com SDR real.
- **Status:** **pendente de correção e homologação**. Não marcar como resolvido apenas com alterações de aparência ou com testes do simulador.

## Ajuste P1 — grade de bandas no espaço direito do LCD e escala responsiva (08/11/2026)
- **Referência visual:** imagem do mantenedor de 08/11/2026, com área delimitada em azul **à direita dos dígitos da frequência, acima do S-meter**, na porção livre do painel âmbar.
- **Alteração de posição:** retirar a grade de bandas atualmente desenhada como duas fileiras **abaixo das teclas de modos**. Colocar as teclas diretamente na região marcada, **dentro do mesmo LCD**, sem barra/painel independente e sem esconder as teclas AUTO/NFM/WFM/AM/USB/LSB/CW/DSB/RAW/A-SINT.
- **Grade de até 5 colunas**, com tantas linhas quanto necessárias para as bandas **habilitadas nas configurações e suportadas pelo SDR atual**; ordenar conforme o plano de bandas. Cada tecla deve ter o mesmo estilo visual das **teclas de modo do LCD** (contorno, preenchimento ativo, tipografia, cantos e contraste), sem parecer um widget Qt separado ou uma faixa solta. Bandas indisponíveis ficam **ocultas**, não esmaecidas; preservar destaque da banda ativa e tooltips das disponíveis.
- **Layout do painel direito:** reorganizar a área do LCD para que a matriz não se sobreponha aos dígitos, unidade MHz, S-meter, indicadores BUSY/MEM/banda/CTCSS, hora ou dBm. Onde necessário, compactar/mover os indicadores secundários sem perder informação.
- **Responsividade obrigatória:** quando a janela, o monitor, uma tela remota ou o modo apresentação dispuser de menos largura/altura, **reduzir o LCD inteiro proporcionalmente** (frequência, segmentos, S-meter, indicadores, fontes, teclas de modo, matriz de bandas, hitboxes), mantendo a proporção original e **sem cortar/podar** elementos, números ou controles. Ajustar o widget em resizeEvent/sizeHint/heightForWidth e usar escala única de desenho/layout; preservar o mapeamento correto de cliques/roda do mouse às coordenadas escaladas. Se necessário, usar margens internas/letterboxing em vez de crop/overflow.
- **Aceite:** em janela larga, janela estreita e modo apresentação, todos os itens do LCD continuam visíveis; matriz completa com 5 colunas na região marcada; botões clicáveis e feedback de seleção; nenhum botão de banda abaixo da fileira de modos; evidências visuais/screenshot nos 5 temas; regressões automatizadas Qt para resize e clique em coordenadas escaladas.
- **Status:** correção implementada em código da v0.11.0; validação visual em monitores pequenos e no Windows permanece pendente.

## Revisão da v0.10.0 — implementação e critérios de aceite
- **Interface (implementado em código):** abas principais ADS-B, AIS e Sondas Meteorológicas separadas; APRS/DTMF/CTCSS preservados dentro do Scanner; retirada a aba iGate RX. Confirmar em Windows Setup/Portable e resolução estreita.
- **LCD (implementado em código):** teclas de bandas estão no contorno do LCD, com layout e cores dependentes do tema, mantendo teclas de modo e estados. Confirmar redimensionamento, modo apresentação e visualização em monitor estreito.
- **Sondas (diagnóstico implementado; P0 ainda aberto):** exibição de perdas de IQ, quadros JSON, falhas dos subprocessos, linhas sem GPS e captura IQ por 20s. **Não afirmar que a RS41 já decodifica em RF real:** instalar e validar fsk_demod/rs41mod e realizar teste com gravação RS41.
- **Rastros (implementado em código):** histórico/OSM/GPX/KML para sondas, ADS-B e AIS; feeds ADS-B/AIS continuam externos.
- **Infraestrutura de publicação:** versionamento GitHub, artefatos Windows, atualização do manifesto/OTA no site com contagem cumulativa; site só é concluído quando live.

## Interface LCD — integrar teclas de seleção de bandas ao próprio display (registrado em 08/11/2026)
- **Solicitação:** mover os botões de seleção rápida de bandas, atualmente exibidos em uma barra independente **abaixo** do display LCD, **para dentro do contorno/painel visual do LCD** (referência: imagem enviada pelo mantenedor em 08/11/2026).
- **Layout:** inserir uma fileira ou duas fileiras compactas de teclas de banda na região inferior do LCD, compatíveis com a fileira existente de modos (AUTO/NFM/WFM/AM/USB/LSB/CW/DSB/RAW/A-SINT), **sem substituir as teclas de modos**, sem cobrir frequência, indicadores, medidor S, horário ou demais leituras. Priorizar largura fluida, displays pequenos e modo apresentação; se necessário, oferecer agrupamento/alternância de bandas sem rolagem horizontal obrigatória.
- **Identidade visual:** as teclas passam a pertencer ao painel LCD, com fundo, bordas, tipografia, contraste e estado ativo coerentes com os temas visuais existentes (inclusive tema âmbar apresentado); evitar uma segunda barra escura solta na página.
- **Comportamento preservado:** bandas configuradas como visíveis **e suportadas pelo SDR**, seleção e destaque da banda ativa, sintonia e restauração de frequência/modo por banda, tooltips e atualização ao trocar dispositivo devem continuar funcionando. Bandas incompatíveis **não aparecem na matriz**, sem apagar as preferências salvas.
- **Aceite:** nenhuma barra independente de bandas abaixo do LCD; todos os botões de bandas visíveis na área interna do LCD, sem sobreposição de controles ou perda de informações, com screenshot em monitor normal e estreito e testes de tema/navegação.
- **Status:** implementado no código da v0.10.0; **homologação visual em Windows ainda pendente**.

## Prioridade P0 — RS41 não decodifica sinal real (registrado em 08/11/2026)
- **Relato confirmado pelo operador:** a transmissão de uma radiossonda **Vaisala RS41** aparece no waterfall do SDR Tool v0.9.0, na frequência correta, porém **nenhum quadro ou telemetria é decodificado**. Isso não é um caso de protocolo de sonda diferente. Status: **falha funcional aberta / sem homologação**. O pipeline IQ adicionado na v0.9.0 não atende ao critério de aceite.
- **Reproduzir:** ligar o SDR, sintonizar RS41 ativa de 400–406 MHz, abrir o monitor de IQ e iniciar a decodificação; waterfall exibe emissões, tabela permanece vazia. Registrar frequência, taxa de amostragem, ganho, PPM, SNR, estado do decoder e existência/caminho das ferramentas fsk_demod/rs41mod.
- **Instrumentar ponta a ponta:** adicionar indicadores de IQ entrando, amostras descartadas, centro IQ e deslocamento real do canal, taxa/ganho, estado dos subprocessos e logs de stderr, símbolo/FSK sincronizado, quadros detectados, CRC/FEC válido, JSON emitido, JSON descartado e causa. Atualmente stderr é descartado e frames sem coordenadas podem ser silenciosamente filtrados.
- **Investigar:** compatibilidade das opções CLI e executáveis instalados de fsk_demod/rs41mod, sentido do deslocamento de FI, filtragem e decimação (continuidade entre blocos), frequência real/PPM, saturação, demodulação FSK e saída de telemetria. Comparar com cadeia de referência radiosonde_auto_rx usando **a mesma gravação IQ**, para diferenciar problema de entrada SDR, DSP, FSK, protocolo e interpretação JSON. Não presumir que testes sintéticos comprovam decodificação RF.
- **Corrigir experiência de usuário:** avisar sobre ferramentas ausentes, processo terminado, falta de sincronismo/CRC e status "sinal detectado, sem quadros válidos". Não mostrar falso status "decodificando" só porque o processo iniciou.
- **Aceite obrigatório:** ao menos uma gravação IQ RS41 real de referência com serial, nº do frame, horário, latitude, longitude e altitude válidos; teste com emissão RS41 física usando o SDR Tool; regressão Windows Setup e Portable; demonstrar que a telemetria chega à tabela e ao mapa, sem processos travados, com métricas de erro visíveis. Até cumprir, manter **RS41 = não funcional / P0**.

## Prioridade P1 — Reorganização das abas do SDR Tool (registrada em 08/11/2026)
- **Remover a aba principal "Decodificadores"** como contêiner genérico; redistribuir os recursos existentes, preservando APRS/DTMF/CTCSS que ainda forem utilizados em uma área apropriada de recepção/sinais.
- **Remover "APRS iGate RX" da navegação e das funcionalidades expostas**, sem ativação automática nem tráfego APRS-IS; revisar dependências e não deixar componentes órfãos.
- **Substituir a aba intitulada "RS41 · IQ ao vivo" por uma aba principal "Sondas Meteorológicas"**, com suporte à RS41 e arquitetura para outros modelos sem mudar novamente o nome.
- **Centralizar em "Sondas Meteorológicas"** tanto a recepção/decodificação do IQ quanto a importação de telemetria JSON, status, frequências, identificação do modelo, lista de sondas, mapa, gráficos e registros.
- **Separar "ADS-B" e "AIS" em abas independentes**, removendo a aba híbrida "ADS-B / AIS / Sondas". A aba ADS-B só contém aeronaves e a AIS só embarcações, sem subtela "Sonda".
- **Aceite UI:** não haver abas duplicadas de sonda, nem abas "Decodificadores", "RS41 · IQ ao vivo" ou "APRS iGate RX"; todos os recursos preservados devem ser acessíveis em seu novo local; navegação, níveis de interface e traduções devem refletir os novos títulos; testes Qt e screenshots de homologação.

## Revisão v0.9.0
- **Incidente radiossonda:** na v0.8.0 só havia importação JSON, por isso ver o waterfall não produzia decodificação. Na v0.9.0 há pipeline do IQ do próprio SDR para fsk_demod + rs41mod, mas ainda depende de executáveis externos e só suporta RS41. A correção não está homologada com sinal RF real nem cobre modelos diferentes.
- **Satélites:** SGP4 e Doppler RX com TLE local, sem controle rotor ou decodificação de imagens.
- **APRS:** iGate RX-only opcional, exige passcode verificado; validação em rede real pendente.
- **Idiomas:** seletor com 7 bandeiras e catálogo parcial; tradução completa continua no backlog.
- **Ainda pendente:** decodificação nativa multissonda (DFM, M10/M20, RS92 etc.), IA neural, SSTV, DMR/D-STAR/C4FM, ACARS, RDS, tradução local integral, ADS-B/AIS IQ, NOAA APT/Meteor LRPT, POCSAG/FLEX, KiwiSDR remoto, previsão de queda e ajustes restantes.

## Pendentes

> Revisão do backlog em 0.8.0 (08/11/2026): foram adicionadas interfaces para
> feeds **externos** ADS-B, AIS e radiossondas, CAT Hamlib e mapas de posição;
> os demoduladores RF internos, o Doppler, RS41 IQ, tradução, IA neural e fonia
> digital continuam pendentes. O fato de existir integração de arquivo **não**
> conclui o pedido de decodificação direto no SDR. A v0.7.0 já foi aprovada.
>
> Revisão da versão 0.7.0 (08/11/2026): a 0.6.0 já incorporou teclas de banda,
> memória por banda, centralização, padrões do receptor, prévias LCD e seleção das bandas exibidas.
> A 0.7.0 adicionou instrumentos S/VU analógicos, mapa de detecções RF 24 h,
> perfil de escuta "Sinal fraco" por DSP convencional, mapa APRS local sem iGate e legendas locais com
> faster-whisper **opcional**. Permanecem pendentes: IA neural, tradução,
> decodificadores avançados, radiossondas e internacionalização integral.
> Os detalhamentos abaixo permanecem como backlog até validação completa.

### AM com mais chiado que o OnAir, NR comum sem efeito e zoom por pinça que quebra o waterfall (15/12/2026)
- **Relato:** Otto (e-mail de 15/12/2026, macOS 27.0.1, RTL-SDR Blog V4, SDR Tool 1.0.17). (1) Em AM 6 kHz, 9,435 MHz, mesmo ganho manual (OnAir 35, SDR Tool 38) e mesma antena, o OnAir soa mais limpo; o SDR Tool "tem mais ruído". As capturas mostram nível praticamente igual (~-53 dBFS no OnAir, ~-55 dBFS no SDR Tool), então a diferença está no áudio. (2) O controle do NR comum não muda nada no som; o NR de voz (RNNoise) funciona e ajudou no SSB. (3) Zoom com dois dedos no waterfall funciona até certo ponto e depois a imagem "quebra" (vídeo prometido).
- **Causas encontradas no código (v1.0.17):** (1) no AM o AGC por pico da modulação subia o ganho nas pausas da fala e bombeava o chiado (~6–8 dB a mais nas pausas em simulação), e não havia passa-baixas depois do detector de envoltória; (2) o piso de ruído do NR comum (mínimo seguido sem correção de viés) ficava em ~1% do ruído real, então o ganho espectral ficava em ~1 (−0,2 a −1 dB em ruído branco, qualquer posição do controle); (3) o zoom manual não tinha largura mínima e, em zoom alto, a FFT do zoom levava segundos para encher a cada passo da pinça (ex.: 2,7 s em 1 kHz de largura), enquanto o waterfall voltava às poucas colunas largas da FFT nativa; a pinça nativa do trackpad (QNativeGestureEvent) não era tratada.
- **Estado (15/12/2026):** implementado e testado com sinais sintéticos na 1.0.18 (`tests/test_v1018_am_nr_zoom.py`): AGC do AM pela portadora + passa-baixas pós-detecção; NR com correção de viés e controle que muda sobre-subtração e atenuação máxima (−4 a −19 dB em ruído branco); zoom limitado a 1 kHz, FFT do zoom enche em até 0,25 s, a imagem do zoom é mantida enquanto enche, pinça do macOS tratada. Homologação com o V4 real no macOS (comparação com OnAir e o vídeo do zoom) pendente.

### macOS sem o driver RTL-SDR Blog: não sintoniza HF/SSB no V4 (13/12/2026)
- **Relato:** Otto (formulário do site, macOS 27.0.1) elogiou o programa e informou que não consegue sintonizar as bandas de SSB porque falta o driver RTL-SDR Blog; não há como selecioná-lo no macOS. Em resposta, informou: RTL-SDR Blog V4, SDR Tool 1.0.16; as bandas são 80 m, 40 m e 20 m; no mesmo Mac, SDR++ e OnAir recebem essas bandas sem problema. Gostou de sintonizar 4 frequências ao mesmo tempo e da varredura rápida.
- **Causa provável:** a biblioteca do driver RTL-SDR Blog só é baixada e empacotada no build Windows (packaging/rtlsdr_blog, passo "Driver RTL-SDR Blog" do build.yml) e rtlsdr_source.py só a carrega com sys.platform == "win32". No macOS e no Linux o programa usa sempre a librtlsdr padrão, com a qual o V4/V4L não recebe HF (abaixo de 24 MHz) pelo conversor interno. A opção Configurações → Biblioteca do RTL-SDR aparece no macOS, mas "Driver RTL-SDR Blog" não tem efeito, e a mensagem de aviso manda escolher uma opção que não existe nessa plataforma.
- **Estado (14/12/2026):** implementado na 1.0.17 (`packaging/prepare_rtlsdr_blog.sh`, carregamento em `rtlsdr_source.py` nos três sistemas, autoteste dos pacotes); homologação com V4 real no macOS pendente.
- **Resolver:** incluir a librtlsdr do driver RTL-SDR Blog (dylib arm64) no pacote macOS e (.so) no Linux, e carregá-la como no Windows, com retorno à biblioteca padrão se não abrir; ajustar a mensagem e a opção de Configurações conforme a plataforma; documentar em requisitos. Testar com RTL-SDR Blog V4 real em macOS Apple Silicon.


### Teclas de banda no display (um botão por banda) (registrado em 08/11/2026)
- **Atualização de requisito (09/11/2026; substitui esmaecimento de 08/11):** **ocultar** as teclas de bandas que o SDR em uso não suporta, conforme a faixa real do dispositivo/sintonizador e modo (ex.: R820T sem amostragem direta não recebe HF; V4 pode receber HF pelo conversor; demais fontes segundo capacidade real informada pelo driver). Atualizar ao trocar de fonte/dispositivo ou alterar amostragem direta. Nenhuma banda incompatível deve aparecer como botão clicável; sem receptor identificado, não pressupor capacidade de recepção.
- Hoje a banda só se escolhe na lista "Bandas" em Configurações → Modo / Filtro.
- Colocar no **display** uma fileira de teclas de banda, como num transceptor: **160, 80, 60, 40, 30, 20, 17, 15,
  12, 10, 6, 2 m, 70 cm** (e outras faixas úteis para escuta, ex.: PX/11 m, FM broadcast, aviação, marítimo),
  um clique por banda.
- Ao clicar, ir para a banda com o modo adequado (LSB abaixo de 10 MHz, USB acima, FM em VHF/UHF, conforme o plano
  de bandas) e **lembrar a última frequência/modo usados em cada banda** (band stacking), voltando nela no
  próximo clique; segundo clique na mesma banda pode alternar entre posições salvas (CW / SSB / digital).
- Destacar a banda atual; **ocultar** do LCD bandas fora do alcance do dispositivo (ex.: HF no RTL-SDR sem amostragem direta ou conversor HF). Manter a preferência salva para quando houver SDR compatível.
- Escolher em Configurações quais bandas aparecem (radioamador, escuta ou personalizadas) e respeitar os níveis
  de interface e o modo apresentação; caber sem rolagem (quebra em duas linhas ou "mais…").

### Botão "Centralizar" no waterfall (registrado em 08/11/2026)
- Botão na barra do waterfall (e atalho de teclado) que **centraliza a visão no cursor/VFO**: traz a frequência
  sintonizada para o meio do espectro/waterfall, mantendo o zoom atual (útil depois de arrastar ou dar zoom).
- Se o VFO estiver fora da faixa recebida, recentralizar também o receptor nele.
- Opção "manter centralizado" (acompanhar o VFO ao sintonizar), desligada por padrão.

### Padrões da primeira execução: SDR físico, configuração do SDR e interface Avançada (registrado em 08/11/2026)
- **Fonte padrão = SDR físico (RTL-SDR)**, não o Simulador. O Simulador continua disponível na lista, só deixa de
  ser o padrão.
- **Ao abrir sem o SDR configurado** (primeira execução ou nenhuma fonte física configurada/salva), levar o
  usuário direto para **Configurações → Receptor**, com uma mensagem curta explicando o que escolher (fonte,
  dispositivo, taxa) e o botão Ligar; procurar dispositivos automaticamente e, se não houver nenhum, oferecer
  Preparar RTL-SDR (driver WinUSB) e Diagnóstico. Considerar configurado depois do primeiro Ligar com sucesso.
- **Nível de interface padrão = Avançado** (hoje é Intermediário) para novas instalações; quem já escolheu um
  nível mantém o seu.
- Combinar com o item já entregue "reconectar ao abrir" (0.5.0): uma vez configurado, as aberturas seguintes
  reconectam o SDR físico normalmente.

### Novos painéis analógicos com VU meter / S-meter de ponteiro (registrado em 08/11/2026)
- Além do display LCD atual, oferecer **painéis no estilo analógico**, simulando rádios clássicos: instrumentos com
  **ponteiro** (agulha) e escala iluminada.
- Instrumentos: **S-meter** (S1…S9+60, dBm), **VU meter** do áudio (nível de saída, com escala em dB e zona
  vermelha), e opcionalmente medidores de SNR/desvio (FM) e nível do squelch; movimento realista da agulha
  (inércia, subida rápida e retorno suave, retenção de pico opcional).
- Mostrador de frequência analógico/vintage (ex.: dial com escala deslizante ou "nixie"), mantendo a leitura
  digital precisa e as teclas de modo clicáveis.
- Vários estilos para escolher (ex.: rádio valvulado âmbar, receptor militar/profissional, VU de estúdio),
  com **exemplo de cada um para escolher** em Configurações → Display (mesmo seletor do item de temas do display).
- Escalável e nítido em qualquer tamanho (desenho vetorial), leve na CPU, funcionando também no modo apresentação
  e, se possível, na interface web.

### Idioma do programa com bandeiras, como nos demais programas PT2VHF (registrado em 08/11/2026)
- Hoje o SDR Tool só existe em português.
- Escolha do idioma da interface num **menu suspenso (pull-down) com a bandeira de cada país** ao lado do nome
  nativo do idioma, no mesmo padrão dos demais programas PT2VHF e do site (pt-BR, en, es, fr, de, it, zh);
  em Configurações e acessível também pelo cabeçalho; aplica na hora (ou após reiniciar, com aviso) e fica salvo.
- Traduzir toda a interface (abas, menus, painéis, mensagens, dicas, diálogos de atualização e anúncio de abertura).
- Esse idioma é o **idioma padrão** usado pela transcrição/tradução da fonia.
- Conferir o seletor e as bandeiras dos outros programas PT2VHF/site antes de implementar, para ficar idêntico.

### Tratamento com IA para melhorar sinais fracos (débeis) (registrado em 08/11/2026)
- Objetivo: tornar inteligível a fonia (e melhorar sinais de CW/dados) que chega fraca, perto do ruído.
  Amplia o subitem "Limpeza de ruído com IA no áudio" de "Recursos sugeridos".
- **Áudio (voz):** redução de ruído por rede neural treinada para voz (ex.: RNNoise, DeepFilterNet ou similar),
  removendo chiado, estática e QRM sem o som "metálico" da subtração espectral atual; intensidade ajustável e
  comparação liga/desliga em tempo real.
- **Antes da demodulação (IQ):** filtro adaptativo que segue o sinal (largura e centro do passband automáticos),
  supressão de interferências estreitas (portadoras/batimentos) e de ruído impulsivo por IA, e AGC que não
  "bombeia" com o ruído.
- **CW:** realce do tom e filtro estreito automático; opção de decodificar CW fraco para texto.
- **Indicador** de melhoria (SNR estimado antes/depois) e um botão único "Sinal fraco" que liga o conjunto
  adequado ao modo atual.
- Funcionar **localmente, sem internet**, sem travar a recepção (segundo plano, baixa latência) e combinável com a
  transcrição em tempo real; avaliar CPU/GPU, tamanho do pacote e licenças dos modelos antes de implementar.

### Transcrição de voz em tempo real, em todos os modos (registrado em 08/11/2026)
- **Acréscimo (08/11/2026):** o texto pode sair **no idioma original** da fonia ou **traduzido para o idioma
  padrão escolhido pelo usuário** (o idioma do programa); opção em Configurações e alternância rápida na legenda
  (original × traduzido), mantendo o original no histórico/exportação. Tradução local, sem internet.
- Hoje existe só a transcrição local **opcional e depois da gravação** (coluna do Scanner, gravações por atividade,
  requer `pip install faster-whisper`).
- Pedido: transcrever **em tempo real** a fonia da transmissão que está sendo ouvida, em **todos os modos de voz**
  (NFM, WFM, AM, USB, LSB, DSB e, quando houver, voz digital), para facilitar o entendimento.
- Mostrar o texto ao vivo numa área legível (legenda sob o display/waterfall e painel com histórico), com horário,
  frequência e modo de cada trecho; separar por transmissão (squelch/VOX); destacar indicativos reconhecidos.
- Idioma automático ou escolhido (pt/en/es…); funcionar **localmente, sem internet**, já incluído no instalador
  (sem exigir pip), com escolha de modelo (rápido × preciso) e uso de GPU quando houver; não pode travar a
  recepção nem o áudio (processamento em segundo plano, latência de poucos segundos).
- Também na interface web e no modo apresentação (legenda); salvar/exportar o texto (TXT/CSV) junto com as
  gravações; ligar/desligar por botão e em Configurações.
- Avaliar o tamanho do pacote e o desempenho em PCs modestos antes de implementar (ex.: modelo baixado sob
  demanda pelo www.pt2vhf.com).

### Decodificadores: ADS-B, AIS, DMR, D-STAR, C4FM e SSTV da ISS (registrado em 08/11/2026)
- Pedido explícito do mantenedor (reforça e prioriza parte do item "Recursos sugeridos"):
  - **ADS-B** (1090 MHz): aviões no mapa com indicativo, altitude, velocidade, rumo e rastro; tabela de aeronaves.
  - **AIS** (161,975 / 162,025 MHz): navios no mapa com nome, MMSI, tipo, rumo e velocidade; tabela de embarcações.
  - **Voz digital DMR, D-STAR e C4FM (YSF)**: decodificar e mostrar os metadados (ID/indicativo, talkgroup,
    slot, mensagens, GPS quando houver) e, se possível, o áudio; o codec AMBE/IMBE tem questões de patente —
    avaliar opções legais (ex.: decodificação de áudio opcional por componente externo instalado pelo usuário)
    antes de implementar.
  - **SSTV da ISS** (145,800 MHz, eventos ARISS): receber e montar as imagens automaticamente (modos PD120,
    PD180, Robot36, Martin, Scottie…), com galeria das imagens recebidas, data/hora e salvamento; aviso de
    passagem da ISS e correção Doppler quando houver.
- Mostrar as informações de forma amigável e, quando houver posição, no mapa (o mesmo das radiossondas/APRS).

### Configuração do display na aba Configurações → Display, com exemplos para escolher (registrado em 08/11/2026)
- Hoje o tema do display aparece em dois lugares: "Display:" na barra do waterfall e "Tema do display" em
  Configurações → Geral.
- Mover a configuração do display para uma sub-aba própria **Configurações → Display** (tirar da barra do waterfall).
- Mostrar **um exemplo de cada tema** (Âmbar, Verde, Azul (negativo), Noturno, Branco e os que vierem) como
  miniatura do display real (frequência, S-meter, indicadores), para escolher clicando no exemplo; o selecionado
  fica destacado e aplica na hora.
- Reunir ali os demais ajustes visuais do display, se houver (ex.: relógio local/UTC, calibração do S-meter).

### Recursos sugeridos ainda não implementados (registrado em 08/11/2026)
Registrados "de acordo com as sugestões" dadas ao mantenedor (resposta "O que mais um programa de SDR de 0–2 GHz
deveria ter" e roteiro do README). Implementar conforme viabilidade; a ordem pode ser decidida no pedido de versão.
- **Decodificadores para escutas:**
  - **ADS-B** (aviões no mapa, 1090 MHz) e **AIS** (navios no mapa, 161,975/162,025 MHz);
  - **ACARS** (mensagens de aeronaves, ~131 MHz);
  - **POCSAG/FLEX** (pagers);
  - **imagens de satélites meteorológicos** NOAA APT e Meteor LRPT, com **previsão de passagens**;
  - voz digital (DMR, D-STAR, YSF): só após avaliar as questões de patente/licença do codec AMBE.
- **Mapa APRS** (estações recebidas, rastros e objetos) e **iGate somente RX** (envio ao APRS-IS, opcional).
- **WFM estéreo e RDS** (nome da emissora, texto e música).
- **Mapa de atividade em 24 h**: em que horários cada frequência/faixa fica ocupada (a partir do scanner).
- **Banco de memórias por região**: escolher cidade/região e carregar o que se ouve ali (repetidoras, aviação por
  aeroporto, rádios FM/AM locais), aproveitando bases públicas exportáveis em CSV do CHIRP.
- **Limpeza de ruído com IA no áudio** (ex.: RNNoise/DeepFilterNet), opcional, além da redução de ruído atual.
- **Satélites**: previsão de passagens e **correção Doppler** automática na sintonia.
- **Controle CAT (Hamlib)** para sincronizar frequência/modo com o rádio.
- **Cliente para receptores KiwiSDR remotos** (usar um KiwiSDR da internet como fonte de sinal).

### Decodificador de radiossondas meteorológicas (RS41 e outras) com mapa e previsão de trajetória (registrado em 07/11/2026)
- Decodificar sondas meteorológicas na faixa de 400–406 MHz (e 1680 MHz quando o hardware permitir):
  **Vaisala RS41** (prioridade) e outras comuns, ex.: RS92, Graw DFM-06/09/17, Meteomodem M10/M20,
  Intermet iMet-4, Meisei, LMS6 — conforme viabilidade.
- **Informações em tempo real, de forma amigável**: tudo o que a sonda transmitir, como número de série/ID,
  frequência, posição (lat/lon), altitude, velocidade vertical (subida/descida) e horizontal, rumo,
  temperatura, umidade, pressão, ponto de orvalho, bateria, quadro/contador, satélites GPS, tempo de voo,
  fase (subida, estouro do balão, descida) e qualidade da recepção; unidades claras e gráficos simples
  (altitude, temperatura e umidade × tempo).
- **Mapa** com a posição atual, o rastro percorrido, a sua estação (locator) e distância/azimute até a sonda.
- **Previsão de trajetória e do ponto de queda** (subida até o estouro e descida), atualizada durante o voo,
  com estimativa de horário e local de pouso — para quem gosta de buscar sondas.
- Detectar e sintonizar sondas automaticamente (ex.: scanner na faixa de radiossondas), aviso ao surgir uma
  nova, histórico de sondas recebidas e exportação (CSV/KML/GPX).
- Verificar viabilidade e licença de reaproveitar decodificadores e serviços abertos (ex.: projetos tipo
  radiosonde_auto_rx/RS1729, previsores de trajetória como o Tawhiri/SondeHub) antes de implementar;
  envio opcional dos dados ao SondeHub.
- Mostrar também na interface web (mapa e dados da sonda no navegador).

### Campos de configuração com a largura do conteúdo, não da página inteira (registrado em 07/11/2026)
- Hoje, nas abas de configuração (Configurações → Receptor, Modo / Filtro, Geral · Web · Atualizações e demais
  ajustes), as listas suspensas e campos se esticam por toda a largura da janela — ex.: **Fonte**, **Dispositivo**,
  Amostragem, Nível da interface, Tema, Biblioteca do RTL-SDR.
- Pedido: cada menu/campo com a largura suficiente para o texto que mostra (o item mais longo da lista), sem ocupar
  a largura toda da página; rótulo e campo alinhados à esquerda, como nos demais programas PT2VHF.
- Vale para **todas** as opções de configurações e ajustes (incluindo os painéis Áudio / DSP, Scanner,
  Decodificadores e Receptores extras quando tiverem o mesmo problema); conferir também em janela maximizada e
  com o painel estreito (sem cortar texto nem criar rolagem horizontal).

## Concluídos
- 0.8.0 (código) — leituras de tráfego ADS-B via JSON readsb/dump1090, AIS NMEA com MMSI,
  radiossondas por JSON, tabela e mapa unificados, CSV, CAT Hamlib rigctld sem PTT,
  bancos de memórias por região/cidade com importação CHIRP CSV.
  **Dependem de decodificadores externos** e não substituem as implementações de RF nativas.
- 0.5.0 — itens registrados em 07/11/2026: RTL-SDR voltou a abrir (dithering -1 + LIBUSB_ERROR_ACCESS da 0.4.1);
  abas superiores (Receptor, Memórias/Varredura, Scanner, Decodificadores, Receptores extras, Configurações com
  sub-abas Receptor e Modo/Filtro) sem botões de modo duplicados; indicador de versão/atualização no topo;
  interface web pelo IP sem chave (somente rede privada, chave opcional); lembrar o receptor ligado e reconectar ao
  abrir; modo apresentação (F11).
- 0.4.1 — 0.4.0 não abria o RTL-SDR (LIBUSB_ERROR_ACCESS): recurso automático para a biblioteca padrão (a da 0.3.0),
  opção de biblioteca em Configurações, espera do fechamento antes de reabrir e erro com diagnóstico do driver.
- 0.4.0 — todos os itens registrados em 07/11/2026: travamento ao mudar de banda (V4) com recuperação automática e
  driver RTL-SDR Blog; auto-sintonizar; modo AUTO; transmissão vizinha ◀▶; modos no display; três níveis de
  interface; waterfall arrastável; painel de áudio sem rolagem; VOX; Configurações + interface web com áudio;
  anúncio ao abrir; OTA e instalador no padrão dos demais programas.
- 0.3.0 — IA/assistente para SSB (auto-sintonia pelos harmônicos da voz, detecção de modo e banda lateral,
  filtro adaptativo, transcrição local opcional), voltar no tempo, receptores extras, instalador/portátil
  Windows e atualização automática pelo www.pt2vhf.com.
- 0.2.0 — memórias prontas, favoritos, scanner por espectro e gravação por atividade.
- 0.1.0 — primeira versão.
