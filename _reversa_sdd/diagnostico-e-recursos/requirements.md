# Diagnóstico de falhas e monitor de recursos

## Visão Geral
Evidência local de falhas do executável (sem telemetria) e um medidor compacto de CPU e RAM do próprio processo no cabeçalho. Inclui a sonda de encerramento nativo do Qt usada no CI para caçar o fechamento com falha no Windows (#8). 🟢

Base: tag `v1.0.9`.

## Responsabilidades
- Gravar em arquivo local os sinais fatais Python/nativos, exceções não tratadas e exceções em threads. 🟢
- Marcar as fases do ciclo de vida do Qt sem afirmar que o processo encerrou limpo. 🟢
- Mostrar CPU e RAM do processo a cada 2 s. 🟢
- Isolar, em subprocessos, qual etapa do teardown Qt/pyqtgraph derruba o processo. 🟢

## Regras de Negócio
- Arquivo `crash-diagnostics.log` na pasta de configuração; acima de 2 MiB é renomeado para `.1` antes de abrir (uma geração só). 🟢 `crash_diagnostics.py:20-21,42-47`
- `enable()` é chamado antes de importar o Qt; é idempotente; qualquer falha (pasta, arquivo, `faulthandler`) só registra um aviso e devolve `None`, sem impedir a abertura e sem deixar handle velho. 🟢 `crash_diagnostics.py:36-62`, `app.py:32-34`
- Cada linha tem carimbo UTC ISO; início grava `START pid= version= frozen=`. 🟢 `crash_diagnostics.py:26-33,49-51`
- `faulthandler` com `all_threads=True` no mesmo arquivo. 🟢 `crash_diagnostics.py:52`
- `sys.excepthook` e `threading.excepthook` são encadeados: escrevem `UNHANDLED` / `THREAD-ERROR name=` e o traceback, e só repassam ao gancho anterior se houver stderr. 🟢 `crash_diagnostics.py:64-88`
- Marcadores: `QT-ABOUT-TO-QUIT`, `QT-LOOP-RETURN code=`, `UPDATE-EXIT`, `WINDOW-CLOSE stage=begin|engine-stopped|audio-stopped|end ota= qt_spontaneous=`; todos dizem explicitamente que o teardown nativo não foi verificado. 🟢 `crash_diagnostics.py:92-116`
- 🟡 Na v1.0.9 só `QT-ABOUT-TO-QUIT` e `QT-LOOP-RETURN` são chamados (`app.py:49,63`). `mark_update_exit` e `mark_window_close` existem e têm teste, mas nenhum código do app os chama; o log não distingue fechamento por OTA.
- Nada sai da máquina: sem rede, sem envio. 🟢 `crash_diagnostics.py:1-6`
- CPU = tempo de CPU do processo ÷ (tempo de parede × núcleos lógicos), limitado a 0–100 %, como o Gerenciador de Tarefas. Primeira amostra ou intervalo ≤ 0 dá `None` (mostra "—"), nunca 0 % inventado. 🟢 `resource_monitor.py:68-89`
- RAM: working set no Windows (`GetProcessMemoryInfo`), `/proc/self/statm` no Linux, pico `ru_maxrss` no macOS; indisponível vira "—". 🟢 `resource_monitor.py:15-65`. 🟡 No macOS o valor é o pico, não o atual (o tooltip avisa).
- `ResourceMeter` 109×44 px no cabeçalho, entre o idioma e o relógio UTC, `QTimer` de 2 s na thread da UI, sem thread de coleta. Mostra `CPU 12.3%` e `RAM 245 MB`. 🟢 `ui/resource_meter.py:13-79`, `ui/main_window.py:377-381`
- Sonda `scripts/probe_qt_native_exit.py`: 18 cenários (bare, graphics, image, variantes de waterfall vazio, waterfall com quadros), saída `normal` ou `hard` (`os._exit`), cada execução em subprocesso offscreen; falha se o código de saída ≠ 0 ou faltar `CHILD-READY`. 🟢 `scripts/probe_qt_native_exit.py:21-29,160-198`
- O CI `qa-v1-platforms.yml` roda 20 repetições de `waterfall-empty` e `waterfall` em modo normal no Windows. 🟢 `.github/workflows/qa-v1-platforms.yml:57-60`. 🔴 Não usa SDR físico e não prova a causa do fechamento com falha em produção.

## Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| RF-01 | Log local de falhas antes do Qt | Must | Exceção não tratada aparece no arquivo com traceback |
| RF-02 | Nunca impedir a abertura | Must | Pasta sem permissão: app abre, `enable()` devolve `None` |
| RF-03 | Rotação em 2 MiB | Should | Arquivo grande vira `.1` |
| RF-04 | Marcadores de ciclo de vida sem alegar saída limpa | Must | Textos contêm "not verified"/"unverified" |
| RF-05 | Medidor CPU/RAM do processo | Should | Valores atualizam a cada 2 s; ausência mostra "—" |
| RF-06 | Sonda de encerramento nativo | Should | CI Windows sai 0 nos 40 subprocessos |

## Requisitos Não Funcionais

| Tipo | Requisito inferido | Evidência no código | Confiança |
|------|--------------------|---------------------|-----------|
| Privacidade | Sem telemetria, só arquivo local | `crash_diagnostics.py:1-6` | 🟢 |
| Desempenho | Medidor sem thread e sem I/O de rede | `ui/resource_meter.py:41-46` | 🟢 |
| Portabilidade | Sem psutil nem dylib extra | `resource_monitor.py:1-6,58-60` | 🟢 |

## Critérios de Aceitação

```gherkin
Dado o app iniciado com crash_diagnostics ativo
Quando uma thread lança exceção não tratada
Então o log ganha THREAD-ERROR com o nome da thread e o traceback

Dado um crash-diagnostics.log maior que 2 MiB
Quando o app abre
Então o arquivo vira crash-diagnostics.log.1 e um novo começa com START

Dado faulthandler.enable falhando
Quando enable() roda
Então devolve None e uma segunda chamada tenta de novo

Dado o medidor na primeira amostra
Quando refresh() roda
Então a CPU mostra "—"

Dado 4 núcleos e 2 s de CPU em 1 s de parede
Quando sample() roda
Então a CPU é 50 %
```

## Prioridade (MoSCoW)

| Requisito | MoSCoW | Justificativa |
|-----------|--------|---------------|
| Log de falhas, não bloquear abertura | Must | Investigação do P0 #8 |
| Medidor, rotação | Should | Diagnóstico do operador |
| Ligar `mark_window_close`/`mark_update_exit` | Should | Distinguir OTA de queda; decisão do mantenedor (28/11/2026) |

## Rastreabilidade de Código

| Arquivo | Função / Classe | Cobertura |
|---------|-----------------|-----------|
| `pt2vhf/crash_diagnostics.py` | `enable`, `mark_*` | 🟢 |
| `pt2vhf/resource_monitor.py` | `process_rss_bytes`, `ProcessResourceSampler` | 🟢 |
| `pt2vhf/ui/resource_meter.py` | `ResourceMeter` | 🟢 |
| `pt2vhf/app.py` | ganchos `enable`, `aboutToQuit`, `mark_qt_loop_return` | 🟢 |
| `scripts/probe_qt_native_exit.py` | `child`, `parent`, `SCENARIOS` | 🟢 |
| `tests/test_crash_diagnostics.py` | 5 testes | 🟢 |
| `tests/test_resource_meter.py` | 5 testes | 🟢 |
