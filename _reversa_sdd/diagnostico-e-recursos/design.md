# Diagnóstico de falhas e monitor de recursos, Design Técnico

## Interface

| Símbolo | Assinatura | Retorno | Observação |
|---------|-----------|---------|------------|
| `crash_diagnostics.enable` | `()` | `Path \| None` | Idempotente |
| `mark_qt_quit_requested` | `()` | `None` | `aboutToQuit` |
| `mark_qt_loop_return` | `(code)` | `None` | Após `app.exec()` |
| `mark_update_exit` | `()` | `None` | 🟡 Sem chamador na v1.0.9 |
| `mark_window_close` | `(stage, *, ota, spontaneous)` | `None` | 🟡 Sem chamador; estágio inválido vira `unknown` |
| `process_rss_bytes` | `()` | `int \| None` | Por SO |
| `ProcessResourceSampler.sample` | `()` | `(cpu%, rss)` | Relógios injetáveis para teste |
| `ResourceMeter` | `(parent, *, sampler=None)` | `QFrame` | `refresh()` a cada 2 s |

## Fluxo Principal
1. `app.main` configura logging e chama `enable()` antes de importar PySide6. 🟢 `app.py:32-34`
2. `enable` abre o arquivo em modo linha, grava `START`, liga `faulthandler` e encadeia os excepthooks. 🟢
3. `aboutToQuit` → `QT-ABOUT-TO-QUIT`; retorno do laço → `QT-LOOP-RETURN code=`. 🟢 `app.py:49,63`
4. Se o processo cair no teardown nativo, o `faulthandler` grava a pilha no mesmo arquivo. 🟡 Depende do sinal chegar ao Python; heap corrompido pode não deixar rastro.
5. O cabeçalho cria `ResourceMeter`, que lê relógio de CPU e RSS a cada 2 s. 🟢

## Fluxos Alternativos
- **Sem pasta de configuração gravável:** aviso no log normal e o app segue. 🟢
- **Sem stderr (.exe com janela):** ganchos não repassam ao gancho anterior, para não falhar ao escrever. 🟢
- **RSS indisponível:** "—". 🟢

## Decisões de design
- Arquivo local com rotação simples em vez de telemetria. 🟢
- Marcadores não alegam encerramento limpo, porque o bug #8 acontece depois do laço Qt. 🟢
- Sonda em subprocesso para ler o código de saída real do Windows, que o pytest em processo não vê. 🟢 `scripts/probe_qt_native_exit.py:1-9`

## Lacunas
- 🟡 `mark_window_close` e `mark_update_exit` órfãos.
- 🔴 Causa do fechamento com falha no Windows (#8) não está provada; a sonda cobre só Qt sintético.
