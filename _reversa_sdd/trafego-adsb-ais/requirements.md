# Tráfego ADS-B e AIS

## Visão Geral
Base: tag `v1.0.9`.

Mostra aeronaves (ADS-B), navios (AIS) e radiossondas com tabela, mapa e exportação CSV/GPX/KML. Desde a v1.0.6 há **recepção pelo próprio SDR**, um modo por vez: ADS-B por decodificador nativo em NumPy e AIS pelo AIS-catcher embarcado. Arquivos de decodificadores externos (readsb/dump1090, rtl_ais/AIS-catcher, radiosonde_auto_rx) continuam aceitos. ACARS tem feature própria ([acars](../acars/requirements.md)). 🟢

## Responsabilidades
- Ler `aircraft.json` (ADS-B), log NMEA VDM (AIS) e JSON de sondas. 🟢
- Converter unidades e validar coordenadas. 🟢
- Decodificar AIS tipos 1/2/3/18/19 (posição) e 5 (nome). 🟢
- Atualizar manual ou automaticamente a cada 5 s. 🟢
- Receber ADS-B e AIS ao vivo do IQ do SDR atual. 🟢
- Exportar CSV, mapa HTML, GPX e KML. 🟢

## Regras de Negócio
- `traffic.py` só interpreta dados já decodificados e não conecta a servidores públicos; a recepção RF fica em `decoders/modes.py`, `ais_rx.py` e `sonde_rx.py`. 🟢 `traffic.py:1-8`
- ADS-B: velocidade em nós → km/h (×1,852), altitude em pés → metros (×0,3048), preferindo `alt_geom` a `alt_baro`; descarta aeronaves sem posição, com `seen_pos` < 0 ou > 120 s, ou com `hex` vazio ou > 12 caracteres; carimbo = `now − seen_pos`. 🟢 `traffic.py:57-90`
- Sondas: aceita `{sondes}`, `{telemetry}`, objeto único ou lista; campos alternativos (`lat`/`latitude`, `id`/`serial`/`sonde_id`, `vel_v`/`ascent_rate` etc.); fase subida se vertical > 0,3 m/s, descida se < −0,3. 🟢 `traffic.py:93-135`
- AIS: aceita `!AIVDM`, `!AIVDO`, `!BSVDM`; checksum NMEA verificado; mensagens em até 9 fragmentos; mais de 100 fragmentos pendentes zera o buffer; velocidade 1023 e rumo 3600 = indisponível; posição fora de ±181°/±91° descartada. 🟢 `traffic.py:163-240`
- AIS lê só os últimos 2 MB do arquivo (descarta a 1ª linha parcial); JSON maior que 8 MB é recusado com orientação para rotacionar o arquivo. 🟢 `traffic.py:250-273`
- `Track` valida coordenadas (finitas e dentro dos limites). 🟢 `traffic.py:24-46`
- O painel guarda até 5000 posições de histórico. 🟢 `ui/traffic_panel.py:160`
- Mapa HTML usa Leaflet 1.9.4 (unpkg) e tiles OSM; texto escapado; GPX e KML com escape XML. 🟢 `traffic.py:284-362`
- `TrafficFeedsPanel` (painel agrupado) existe mas não está ligado à janela; os painéis em uso são `SourceTab` ADS-B, AIS e Sonda. 🟢 `ui/traffic_panel.py:236`, `ui/main_window.py:171-188`
- **Modo ao vivo, um por vez:** iniciar ADS-B, AIS ou ACARS para o modo anterior e a sonda; exige receptor físico ligado (não simulador); sintoniza a faixa (ADS-B 1090 MHz, AIS 161,975 MHz em NFM) e conecta o decodificador como ouvinte do IQ (`engine.iq_listeners`). O SDR sai da faixa anterior enquanto o modo roda. 🟢 `ui/main_window.py:1791-1865`, `engine.py:60,364-368`
- **ADS-B nativo:** exige ≥ 2,4 MS/s; se a taxa for menor e a fonte for sintonizável, o SDR é reaberto a 2,4 MS/s; o centro vai para 1090 MHz exatos. Detecção de preâmbulo na magnitude, PPM 1 Mbit/s por integral fracionária, CRC-24 (polinômio 0xFFF409) com correção de 1 bit fora do campo DF; só DF17/DF18. Decodifica identificação (TC 1–4), altitude barométrica (TC 9–18, bit Q) e geométrica (TC 20–22), posição CPR global com par par/ímpar em até 10 s e velocidade (TC 19 subtipos 1/2). Publica um snapshot no formato `aircraft.json` no máximo 1 vez/s, reaproveitando `parse_adsb`; aeronaves somem após 120 s. Sem DF4/5/20/21 nem altitude Gillham. 🟢 `decoders/modes.py:1-333`, `ui/main_window.py:1805-1825`
- **AIS ao vivo:** o IQ é canalizado para 162,000 MHz a 288 kS/s e servido como CU8 ao AIS-catcher (GPL-3.0) por um servidor rtl_tcp mínimo só em 127.0.0.1, porta efêmera, um cliente, que recusa origem não local e ignora comandos de sintonia; o stdout NMEA `!AIVDM` vai ao `AISDecoder` local. Não usa stdin porque o AIS-catcher para Windows lê stdin em modo texto. Binário: caminho do usuário > cópia embarcada > PATH; ausente = "AIS-catcher indisponível … Reinstale". Sem shell; `terminate` e `kill` ao parar. 🟢 `ais_rx.py:1-232`, `sonde_rx.py:60-78`
- Cada receptor ao vivo roda em thread própria com fila limitada (ADS-B 16, AIS 24 blocos); fila cheia, taxa diferente ou SDR fora da faixa contam em `dropped`. 🟢 `decoders/modes.py:266-331`, `ais_rx.py:136-146`

## Requisitos Funcionais

| ID | Requisito | Prioridade | Critério de Aceite |
|----|-----------|-----------|-------------------|
| RF-01 | Ler ADS-B de `aircraft.json` | Must | Aeronaves com posição listadas |
| RF-02 | Ler AIS de log NMEA | Must | Navios com nome após tipo 5 |
| RF-03 | Ler telemetria de sondas | Should | Sondas com fase |
| RF-04 | Atualização automática de 5 s | Should | `traffic_<tipo>_auto` |
| RF-05 | Exportar CSV, mapa, GPX, KML | Should | Arquivos válidos |
| RF-06 | Mensagens de erro de arquivo | Must | Arquivo ausente ou inválido mostra o motivo |
| RF-07 | ADS-B nativo pelo SDR | Should | Aeronave sintética decodificada com posição 🟢 |
| RF-08 | AIS pelo AIS-catcher embarcado | Should | Navio sintético decodificado 🟢 |
| RF-09 | Um modo ao vivo por vez | Must | Iniciar outro para o anterior 🟢 |
| RF-10 | Homologação com RF real | Must | 🔴 pendente |

## Requisitos Não Funcionais

| Tipo | Requisito inferido | Evidência no código | Confiança |
|------|--------------------|---------------------|-----------|
| Responsividade | Lê só a cauda de 2 MB do AIS | `traffic.py:255-264` | 🟢 |
| Limite | JSON até 8 MB | `traffic.py:265-266` | 🟢 |
| Privacidade | Nenhuma conexão externa | `traffic.py:7` | 🟢 |
| Segurança | Servidor IQ do AIS só em loopback, porta efêmera, um cliente | `ais_rx.py:49-93` | 🟢 |
| Responsividade | Decodificação fora da thread DSP, filas limitadas | `decoders/modes.py:266-317`, `ais_rx.py:96-170` | 🟢 |
| Segurança | Escape HTML/XML nas exportações | `traffic.py:284-362` | 🟢 |

## Critérios de Aceitação

```gherkin
Dado um aircraft.json com uma aeronave a 35000 pés e 450 nós
Quando o painel ADS-B atualiza
Então aparece altitude 10668 m e velocidade 833,4 km/h

Dado uma aeronave com seen_pos 300
Quando o arquivo é lido
Então ela não aparece

Dado uma linha AIS com checksum errado
Quando o log é lido
Então ela é ignorada

Dado um JSON de 9 MB
Quando o painel tenta ler
Então aparece "JSON maior que 8 MB: configure rotação no decodificador externo"

Dado o receptor RTL-SDR ligado a 1,2 MS/s
Quando o operador clica "Receber ADS-B pelo SDR (1090 MHz)"
Então o SDR é reaberto a 2,4 MS/s em 1090 MHz e a tabela passa a receber aeronaves

Dado o AIS-catcher ausente da instalação
Quando o operador inicia o AIS
Então aparece "AIS-catcher indisponível" e nada é executado

Dado o ADS-B ao vivo rodando
Quando o operador inicia o AIS
Então o ADS-B para antes do AIS começar
```

## Prioridade (MoSCoW)

| Requisito | MoSCoW | Justificativa |
|-----------|--------|---------------|
| Leitura ADS-B e AIS | Must | Núcleo |
| Sondas externas, exportação, auto | Should | Complementos |
| ADS-B e AIS ao vivo | Should | Entregues na v1.0.6 |

## Rastreabilidade de Código

| Arquivo | Função / Classe | Cobertura |
|---------|-----------------|-----------|
| `pt2vhf/traffic.py` | `Track`, `parse_adsb`, `parse_radiosondes`, `AISDecoder`, `parse_ais`, `load_traffic`, `export_csv`, `export_map`, `export_gpx`, `export_kml` | 🟢 |
| `pt2vhf/ui/traffic_panel.py` | `SourceTab`, `TrafficFeedsPanel` (órfão) | 🟢 |
| `pt2vhf/ui/main_window.py` | `adsb_panel`, `ais_panel`, `sonde_feed`, `_start_live`, `_stop_live`, `_handle_live_event` | 🟢 |
| `pt2vhf/decoders/modes.py` | `ModeSDemodulator`, `ADSBDecoder`, `ADSBReceiver`, `crc24`, `correct_single_bit`, `cpr_global`, `synth_adsb_iq` | 🟢 |
| `pt2vhf/ais_rx.py` | `AISReceiver`, `LocalIQServer`, `find_ais_catcher`, `build_ais_command`, `to_cu8`, `synth_ais_iq` | 🟢 |
| `tests/test_v106_live_decoders.py` | ADS-B, AIS, modo único | 🟢 |
