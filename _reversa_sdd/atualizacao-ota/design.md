# Atualização OTA, Design Técnico

## Interface

| Símbolo | Assinatura | Retorno | Observação |
|---------|-----------|---------|------------|
| `install_kind` | `(exe_path=None, frozen=None)` | `"installer"\|"portable"\|"manual"\|"source"` | |
| `is_official` | `(url, name)` | `bool` | Contrato de URL oficial |
| `select_update` | `(manifest, kind, current, allow_test_host=False)` | `UpdateInfo \| None` | `UpdateError` em manifesto inválido |
| `check` | `(kind=None, base_url=UPDATE_URL, timeout=20)` | `UpdateInfo \| None` | |
| `download` | `(info, progress=None, dest_dir=None, timeout=60)` | `Path` | Verificado |
| `apply` | `(path, kind, version, *, probe_only=False)` | `None` | Só Windows congelado; bloqueia até READY (25 s) |
| `read_update_result` | `(temp_dir=None)` | `(status, versão, detalhe) \| None` | Apaga após ler |
| `UpdateController` | `(window, button)` | — | `check`, `try_auto`, `maybe_prompt`, `start`, `show_last_result` |

Contratos HTTP e do auxiliar em [contracts.md](contracts.md).

## Fluxo Principal

```mermaid
sequenceDiagram
    participant UI as UpdateController
    participant U as updater
    participant S as www.pt2vhf.com
    participant G as GitHub Release
    participant P as apply-update.ps1
    UI->>U: check(kind) (thread)
    U->>S: GET /update.php?product=sdr…
    S-->>U: manifesto JSON
    U-->>UI: UpdateInfo (sinal)
    UI->>UI: operation_busy()? adia 60 s
    UI->>U: download(info) (thread)
    U->>S: GET pacote
    S-->>U: 302 para a release vX.Y.Z
    U->>G: GET asset (CDN)
    U-->>UI: Path verificado
    UI->>U: apply(path)
    U->>P: Popen sem janela, log em TEMP
    P-->>U: READY (arquivo único)
    U-->>UI: sinal _helper_ack
    UI->>UI: quit_for_update()
    P->>P: espera PID, instala, grava resultado, reabre
```

## Fluxos Alternativos
- **Erro de rede ou manifesto:** mensagem só em verificação manual. 🟢
- **Pacote inválido:** "OTA indisponível" com motivo. 🟢
- **Falha de download:** `update_failed` por 6 h; botão "Falha ao atualizar · tentar novamente". 🟢
- **`apply` falha ou sem READY:** diálogo "Atualização não aplicada" com o caminho do log; o programa continua aberto. 🟢
- **Auxiliar falha:** resultado de erro mostrado na próxima abertura e arquivo `…-update-error.txt` em %TEMP%. 🟢

## Dependências
- Site oficial (`update.php`, `/downloads/sdr-tool/`, `/download.php`) e GitHub Releases. 🟢 `integrations.md`
- PowerShell do Windows e Inno Setup (instalador). 🟢

## Decisões de design
- Auxiliar externo em vez de autossubstituição: o EXE em uso não pode ser sobrescrito. 🟢 ADR (Detetive)
- Sem fallback de navegador para não mascarar falha de OTA. 🟢 `ui/assist_panels.py:274-276`

## Lacunas
- 🔴 Homologação ponta a ponta no Windows real.
- 🟡 Sem assinatura de código (Authenticode) conferida pelo cliente.
- 🟡 `check_updates` morto; `auto_update` fora de DEFAULTS.
