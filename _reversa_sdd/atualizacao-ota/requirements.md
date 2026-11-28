# Atualização OTA

## Visão Geral
Base: tag `v1.0.9`.

Verifica no site oficial `www.pt2vhf.com` se há versão nova, baixa o pacote do tipo de instalação (instalador ou portátil), confere tamanho e SHA-256 e entrega a instalação a um auxiliar PowerShell que fecha o programa, instala e o reabre. Execução pelo código-fonte só avisa. 🟢
🔴 O fluxo ponta a ponta no Windows real **não está homologado** (issue #18 no BACKLOG da v1.0.9). O auxiliar PowerShell passa no CI com `-ProbeOnly`, o que não equivale a uma atualização completa entre duas versões. Clientes v0.13.0 precisam de uma atualização manual única.

## Responsabilidades
- Detectar o tipo de instalação. 🟢
- Consultar e validar o manifesto. 🟢
- Baixar com verificação estrita e redirecionamento controlado. 🟢
- Instalar automaticamente quando o programa estiver livre, ou perguntar. 🟢
- Mostrar o resultado da atualização anterior. 🟢

## Regras de Negócio
- Tipo: `source` se não congelado; `manual` em pacote congelado Linux/macOS (nunca executa `.exe`); `portable` se existir `portable.flag` ao lado do EXE ou o nome terminar em `-portable`; senão `installer`. `source` e `manual` não verificam sozinhos e, na verificação manual, só orientam a baixar o pacote da plataforma em www.pt2vhf.com/sdr. 🟢 `updater.py:66-79`, `ui/assist_panels.py:230-232,258-268`
- Consulta: `GET https://www.pt2vhf.com/update.php?product=sdr&platform=windows-x64[&kind=…]`, `User-Agent: PT2VHF-SDR-Tool/<versão>`, sem redirecionamento, resposta até 2 MB. 🟢 `updater.py:167-185`
- Manifesto aceito: `schema` 1, `product` "sdr", `status` "available", versão `X.Y.Z` (com `v` opcional) mais nova que a instalada. 🟢 `updater.py:136-148`
- Pacote aceito: `kind` igual ao da instalação; URL oficial (`https`, host exato, nome `[A-Za-z0-9_.-]+.exe`, caminho `/downloads/sdr-tool/<nome>` ou `/download.php?product=sdr&file=<nome>`, sem credenciais, fragmento ou `%`); `size` inteiro em 1 B–600 MB; `sha256` com 64 hex minúsculos. 🟢 `updater.py:81-99,149-164`
- Versão nova sem pacote válido: botão "Versão X · OTA indisponível" com o motivo; **nunca abre o navegador como substituto** (desde v0.13.3). 🟢 `ui/assist_panels.py:273-287`
- Download: único redirecionamento permitido é site → `github.com/alexpmr/PT2VHF-SDR-Tool/releases/download/vX.Y.Z/<nome>` → CDN de assets do GitHub. `Content-Length` divergente, excesso de bytes, tamanho final ou SHA-256 diferente apagam o arquivo e abortam. 🟢 `updater.py:107-133,188-226`
- Verificação automática 12 s após abrir e a cada 6 h; manual pelo botão de versão ou menu. Código-fonte não verifica sozinho. 🟢 `ui/main_window.py:734-737`, `ui/assist_panels.py:229-231`
- Com `auto_update` (padrão True): instala sozinho se o programa estiver livre; ocupado (gravação, transmissão sendo gravada, scanner, varredura de memórias, replay, diálogo modal) adia e tenta a cada 60 s. 🟢 `ui/assist_panels.py:297-310`, `ui/main_window.py:1693-1709`
- Falha de download marca `update_failed` e não tenta a mesma versão automaticamente por 6 h. 🟢 `ui/assist_panels.py:200,301-303,373`
- Sem `auto_update`: pergunta "Atualizar agora / Depois"; "Depois" adia 24 h a mesma versão (`update_prompt_snooze`); espera diálogos modais (5 s). 🟢 `ui/assist_panels.py:312-337`
- Aplicar só em Windows congelado: copia `apply-update.ps1` para junto do pacote e o inicia com `CREATE_NEW_PROCESS_GROUP | CREATE_NO_WINDOW | CREATE_BREAKAWAY_FROM_JOB` (sem breakaway se negado) e stdin/stdout/stderr explícitos para `%TEMP%\PT2VHF-SDR-Tool-ota-launch.log` (antes era `DETACHED_PROCESS`, que deixava o PowerShell 5.1 sem handles em PCs reais). 🟢 `updater.py:245-290`
- **Handshake READY:** o programa só fecha depois que o auxiliar grava `READY` num arquivo único `ota-helper-ready-<uuid>.txt`; espera até 25 s em thread separada (a UI não trava); resposta diferente, PowerShell encerrado antes ou tempo esgotado = `UpdateError`, o auxiliar é terminado e o programa **continua aberto**. 🟢 `updater.py:304-349`, `ui/assist_panels.py:366-400`
- Depois do READY, `quit_for_update` fecha o programa (saída forçada após 8 s). 🟢 `ui/main_window.py:1711-1725`
- Auxiliar: registra cada fase em `%TEMP%\PT2VHF-SDR-Tool-ota-helper.log` (LAUNCHED, READY, WAIT_PARENT, PARENT_EXITED, SETUP_START/EXIT ou PORTABLE_START, PACKAGE_DONE, ERROR, RESULT, RELAUNCH); espera só o processo principal por 25 s e, se preciso, força o fechamento **apenas** se o caminho do processo for o executável esperado (antes esperava toda a árvore por 90 s e matava filhos); Setup roda `/SILENT` (progresso visível) com `/CLOSEAPPLICATIONS /LOG`; Portable faz backup `.previous`, até 10 tentativas de cópia e restaura em falha; nunca toca `%APPDATA%`; grava `ok|erro`, versão e detalhe em `%TEMP%\PT2VHF-SDR-Tool-update-result.txt` e reabre o programa. 🟢 `scripts/apply-update.ps1`
- **Diagnóstico sem instalar:** "Testar auxiliar OTA (sem instalar)" em Configurações e no menu Ajuda roda o auxiliar real com `-ProbeOnly` sobre um EXE fictício em TEMP e confirma READY e saída 0; o aviso diz que o teste não comprova uma atualização completa. A opção oculta `--ota-helper-qa` faz o mesmo no CI. 🟢 `ui/assist_panels.py:402-450`, `ui/main_window.py:550-551,725`, `ui/settings_panel.py:100`, `app.py:16,29-30,68-…`
- Na abertura, o resultado é lido, apagado e mostrado. 🟢 `updater.py:352-364`, `ui/assist_panels.py:452-464`
- 🟡 A chave `check_updates` (DEFAULTS, padrão True) não é lida por ninguém; a que vale é `auto_update`, fora de DEFAULTS (dívida D8). A verificação automática (12 s após abrir e pelo timer) roda sem nenhuma chave que a controle. 🟢 `ui/main_window.py:734-736`
- Decisão do mantenedor (28/11/2026): manter a verificação; `check_updates` passa a ligar ou desligar a verificação automática, `auto_update` segue decidindo instalar sozinho ou perguntar, e a busca manual funciona sempre. 🟢 (ainda não implementado)

## Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| RF-01 | Detectar tipo de instalação | Must | installer, portable, source |
| RF-02 | Validar manifesto e pacote | Must | Regras acima; motivo em texto |
| RF-03 | Download verificado | Must | Tamanho e SHA-256 conferem ou nada é instalado |
| RF-04 | Redirecionamento restrito | Must | Só a release da mesma versão |
| RF-05 | Instalação automática quando livre | Should | Adia se `operation_busy` |
| RF-06 | Pergunta com soneca de 24 h | Should | "Depois" adia a mesma versão |
| RF-07 | Resultado da atualização anterior | Should | Mensagem na abertura |
| RF-08 | Sem navegador como substituto | Must | Teste `test_ota_no_browser.py` |
| RF-10 | Handshake READY antes de fechar | Must | Sem READY em 25 s o programa fica aberto 🟢 |
| RF-11 | Diagnóstico do auxiliar sem instalar | Should | `-ProbeOnly` confirma READY e saída 0 🟢 |
| RF-12 | Linux/macOS só atualização manual | Must | `install_kind = manual` 🟢 |
| RF-09 | Funcionar no Windows real | Must | 🔴 Homologação pendente |

## Requisitos Não Funcionais

| Tipo | Requisito inferido | Evidência no código | Confiança |
|------|--------------------|---------------------|-----------|
| Segurança | Origem única HTTPS, sem redirecionamento livre | `updater.py:81-133` | 🟢 |
| Segurança | Integridade por SHA-256 publicado no próprio site (sem assinatura de código) | `updater.py:222-225` | 🟡 |
| Segurança | `-ExecutionPolicy Bypass` no auxiliar | `updater.py:238` | 🟢 |
| Disponibilidade | Programa atual nunca é alterado se a verificação falha | `updater.py:218-225` | 🟢 |
| Responsividade | Rede em threads; UI por sinais | `ui/assist_panels.py:233-239,351-357` | 🟢 |

## Critérios de Aceitação

```gherkin
Dado um instalador v0.13.3 e o site anunciando 0.13.4 com pacote installer válido
Quando a verificação automática roda com o programa livre
Então o pacote é baixado, conferido, o auxiliar é iniciado e o programa fecha

Dado o pacote baixado com SHA-256 diferente do manifesto
Quando o download termina
Então o arquivo é apagado, aparece "SHA-256 ou tamanho não confere" e nada é instalado

Dado o site redirecionando o download para outro host
Quando o download começa
Então aparece "Redirecionamento fora da release oficial PT2VHF."

Dado uma gravação em andamento
Quando há versão nova
Então o botão mostra "instala ao ficar livre" e a tentativa se repete a cada 60 s

Dado o manifesto com versão nova sem pacote portable
Quando a instalação portátil verifica
Então o botão mostra "OTA indisponível" e o navegador não abre

Dado execução pelo código-fonte
Quando o operador verifica manualmente
Então recebe "atualização manual" e nada é baixado

Dado o pacote baixado e verificado
Quando o PowerShell não grava READY em 25 s
Então o auxiliar é terminado, aparece "não confirmou inicialização em 25 segundos" e o programa continua aberto

Dado o pacote Linux .deb da v1.0.9
Quando há versão nova
Então o botão indica atualização manual e nada é baixado

Dado o executável Windows
Quando o operador clica "Testar auxiliar OTA (sem instalar)"
Então o PowerShell confirma READY sobre um EXE fictício e nada é instalado
```

## Prioridade (MoSCoW)

| Requisito | MoSCoW | Justificativa |
|-----------|--------|---------------|
| Validação, integridade, redirecionamento | Must | Segurança da cadeia de atualização |
| Homologação no Windows | Must | P0 aberto |
| Automático e pergunta | Should | Experiência |

## Rastreabilidade de Código

| Arquivo | Função / Classe | Cobertura |
|---------|-----------------|-----------|
| `pt2vhf/updater.py` | `install_kind`, `is_official`, `select_update`, `check`, `download`, `apply`, `read_update_result`, `_PackageRedirect`, `_NoRedirect` | 🟢 |
| `pt2vhf/ui/assist_panels.py` | `UpdateController` | 🟢 |
| `pt2vhf/ui/main_window.py` | `operation_busy`, `quit_for_update`, agendamento | 🟢 |
| `pt2vhf/ui/settings_panel.py` | caixa `auto_update` | 🟢 |
| `scripts/apply-update.ps1` | auxiliar de instalação | 🟢 |
| `tests/test_ota_no_browser.py`, `tests/test_ota_site_release_redirect.py`, `tests/test_ota_helper_handshake_v1.py`, `tests/test_ota_launch_diagnostics_v103.py`, `tests/test_ota_manual_unix_v1.py` | regressões | 🟢 |
| `pt2vhf/app.py` | `ota_helper_qa` (`--ota-helper-qa`) | 🟢 |
