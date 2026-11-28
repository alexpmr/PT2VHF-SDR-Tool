# Relatório de Confiança — PT2VHF SDR Tool

> Gerado pelo Revisor em 28/11/2026 e refeito na re-extração sobre a tag `v1.0.9` (SHA b64aebe), a versão publicada.

---

## Resumo Geral

Contagem dos marcadores nas 23 units (74 arquivos), sem contar as notas de revisão.

| Nível | Quantidade | Percentual |
|-------|-----------|------------|
| 🟢 CONFIRMADO | 1138 | 89,7% |
| 🟡 INFERIDO   | 60 | 4,7% |
| 🔴 LACUNA     | 71 | 5,6% |
| **Total**     | 1269 | 100% |

**Confiança geral:** 92% (🟢 + metade dos 🟡).

A confiança mede o quanto as specs batem com o código da v1.0.9. Os 🔴 restantes são quase todos homologação com RF ou Windows real, que nenhuma leitura de código resolve.

---

## Por Spec

| Spec | 🟢 | 🟡 | 🔴 | Confiança |
|------|----|----|-----|-----------|
| `acars` | 34 | 3 | 4 | 87% |
| `aprs-packet` | 53 | 1 | 2 | 96% |
| `assistente-de-sintonia` | 45 | 1 | 2 | 95% |
| `atualizacao-ota` | 53 | 8 | 7 | 84% |
| `boas-vindas-e-splash` | 38 | 2 | 0 | 98% |
| `cat-rigctl` | 41 | 2 | 2 | 93% |
| `demodulacao-e-audio` | 68 | 1 | 2 | 96% |
| `diagnostico-e-recursos` | 42 | 7 | 3 | 88% |
| `display-e-instrumentos` | 45 | 0 | 4 | 92% |
| `espectro-e-waterfall` | 69 | 1 | 2 | 97% |
| `gravacao-e-timeshift` | 53 | 2 | 1 | 96% |
| `idiomas-e-configuracoes` | 52 | 11 | 1 | 90% |
| `igate-aprs` | 31 | 1 | 4 | 88% |
| `legendas-e-transcricao` | 45 | 2 | 4 | 90% |
| `memorias-e-favoritos` | 60 | 4 | 3 | 93% |
| `painel-web` | 49 | 5 | 2 | 92% |
| `radiossonda-rs41` | 56 | 1 | 8 | 87% |
| `recepcao-sdr` | 78 | 4 | 5 | 92% |
| `reducao-de-ruido-neural` | 36 | 0 | 4 | 90% |
| `satelites` | 41 | 1 | 3 | 92% |
| `scanner-e-ocupacao` | 54 | 2 | 2 | 95% |
| `tons-dtmf-ctcss` | 32 | 0 | 2 | 94% |
| `trafego-adsb-ais` | 63 | 1 | 4 | 93% |

---

## Lacunas Pendentes 🔴

Detalhadas em [gaps.md](gaps.md). Resumo:
- **Homologação com RF e Windows real** — RS41, OTA, ADS-B/AIS, ACARS, HF do V4/V4L, SDRplay, S-meter, CAT e o fechamento com falha no Windows (#8).
- **Decisões do mantenedor** — iGate órfão, painéis órfãos, `check_updates`, DCS, marcadores de fechamento sem chamador. `questions.md#pergunta-2` a `#pergunta-6`

---

## Recomendações

- [x] Decidir a base (Pergunta 1): v1.0.9.
- [ ] `radiossonda-rs41` e `atualizacao-ota` têm os P0 abertos; priorizar a homologação real.
- [ ] `memorias-e-favoritos` — tratar JSON corrompido na abertura (`memory.py:131-143`, risco de o programa não abrir).
- [ ] Unificar `check_updates`/`auto_update` e levar as chaves soltas para `DEFAULTS` (D8).
- [ ] Ligar `mark_window_close`/`mark_update_exit` para investigar o #8 (Pergunta 6).

---

## Revisão Cruzada
- Engine externa consultada: nenhuma (plugin do Codex indisponível nesta sessão).

---

## Histórico de Reclassificações

| De | Para | Afirmação | Evidência |
|----|------|-----------|-----------|
| 🟡 | 🟢 | SoapySDR importado sob demanda | `sources/network_sources.py:121` |
| 🟡 | 🟢 | Engine só trata `False` de `set_center_freq` | `engine.py:195,227` |
| 🟡 | 🟢 | RNNoise desliga o backend após falha e segue sem tratamento | `neural_audio.py:131-138` |
| 🟡 | 🟢 | `SatellitePanel` fora das abas | `ui/main_window.py:300,675` |
| 🟡 | 🟢 | `TrafficFeedsPanel` órfão | `ui/traffic_panel.py:236` |
| 🟡 | 🟢 | OTA adiado durante scanner e varredura | `ui/main_window.py:1702-1705` |
| 🟡 | 🟢 | Painéis de memórias em `panels.py` | `ui/panels.py:714,779` |
| 🟡 | 🟢 | Faixa do CAT é a dívida D3 | `ui/main_window.py:1884` |
| 🟡 | 🟢 (corrigido) | `app.py` não baixa modelos; só confere o empacotamento no autoteste | `app.py:252-258` |
| 🟡 | 🟢 (corrigido) | Painel do scanner fica em `ui/listening.py`, não em `panels.py` | `ui/listening.py:193` |

Na re-extração v1.0.9 as citações das units sem mudança foram remapeadas linha a linha (difflib) e as 24 que não casaram foram conferidas à mão.
