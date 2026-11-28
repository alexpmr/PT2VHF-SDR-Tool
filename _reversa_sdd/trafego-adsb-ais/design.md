# Tráfego ADS-B e AIS, Design Técnico

## Interface

| Símbolo | Assinatura | Retorno | Observação |
|---------|-----------|---------|------------|
| `Track` | `source, ident, lat, lon, label="", altitude_m, speed_kmh, course_deg, vertical_ms, timestamp, details` | — | Valida coordenadas |
| `parse_adsb` | `(data: dict, now=None)` | `list[Track]` | `ValueError` se não for objeto |
| `parse_radiosondes` | `(data, now=None)` | `list[Track]` | |
| `AISDecoder.ingest` | `(line, now=None)` | `Track \| None` | Guarda `names` e `tracks` |
| `parse_ais` | `(lines: str, now=None)` | `list[Track]` | |
| `load_traffic` | `(path, kind: "ADS-B" \| "AIS" \| "Sonda")` | `list[Track]` | `FileNotFoundError`, `ValueError` |
| `export_csv` / `export_map` / `export_gpx` / `export_kml` | `(tracks, path)` | — | |
| `SourceTab` | `(kind, cfg)` | — | `refresh(force)`, `add_live_record(record)`, `set_live_records(records)`, `live_running(on)`, `open_map()`; sinais `liveStartRequested`, `liveStopRequested` |
| `ADSBReceiver` | `(sample_rate, on_update, on_status=None)` | — | `start`, `feed(iq, center, fs)`, `stop`, `diagnostics()` |
| `AISReceiver` | `(sample_rate, on_track, on_status=None, binary_path="")` | — | Idem; `FileNotFoundError` sem binário |
| `LocalIQServer` | `(timeout=15)` | — | rtl_tcp mínimo em 127.0.0.1 |

## Fluxo Principal
1. O operador escolhe o arquivo do decodificador externo (`traffic_<tipo>_path`). 🟢
2. `refresh` chama `load_traffic`; erros de arquivo aparecem no painel. 🟢 `ui/traffic_panel.py:131-160`
3. Os registros preenchem a tabela e o histórico (até 5000). 🟢
4. Com auto ligado, repete a cada 5 s. 🟢
5. Exportações sob demanda. 🟢

## Fluxos Alternativos
- **Arquivo grande de AIS:** só a cauda. 🟢
- **Mensagem AIS fragmentada:** junta fragmentos pela chave (sentença, id, canal, contagem). 🟢
- **RS41 interno:** `sonde_feed.add_live_record` recebe registros do `RS41Receiver` (ver `radiossonda-rs41`). 🟢

## Dependências
- `json`, `csv`, `html`, `xml.sax.saxutils`. 🟢
- Leaflet/OSM no navegador. 🟢
- Decodificadores externos instalados pelo operador. 🟢

## Decisões de Design Identificadas

| Decisão | Evidência no código | Confiança |
|---------|---------------------|-----------|
| Tráfego só por arquivos externos (ADR 009), **superado na v1.0.6** pela recepção ao vivo; arquivos seguem aceitos | `traffic.py:1-8` | 🟢 |
| Mesmo SDR, um modo por vez, sem segundo dongle | `ui/main_window.py:1791-1796` | 🟢 |
| AIS por rtl_tcp local em vez de stdin (Windows) | `ais_rx.py:1-11` | 🟢 |
| Decodificador AIS próprio sobre NMEA | `traffic.py:163-240` | 🟢 |

## Estado Interno
`AISDecoder.fragments`, `names`, `tracks`; `SourceTab.history`; config `traffic_<tipo>_path` e `traffic_<tipo>_auto`. 🟢

## Observabilidade
Texto de status no painel com contagem e erro. 🟢

## Riscos e Lacunas
- 🟢 `TrafficFeedsPanel` órfão: definido em `ui/traffic_panel.py:236` e não usado em nenhum outro arquivo [Revisão: 🟡→🟢]. Decisão do mantenedor (28/11/2026): remover.
- 🟢 Divergência resolvida: re-extração sobre a v1.0.9 confirma ADS-B nativo e AIS embarcado.
- 🔴 ADS-B e AIS ao vivo só testados com IQ sintético; homologação com antena e RF real pendente.
- 🟡 O AIS-catcher é um binário de terceiros (GPL-3.0) empacotado pelo CI (`packaging/prepare_ais_catcher.sh`).
