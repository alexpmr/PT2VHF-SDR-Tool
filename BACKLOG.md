# Backlog — PT2VHF SDR Tool

## Paridade com o app Android (registrada em 24/12/2026)
- **Regra do mantenedor (24/12/2026):** todo recurso novo entra no backlog dos dois apps, este e o `BACKLOG.md` de `alexpmr/sdr-android`. Implementar somente com solicitação de versão.
- A situação no PC foi conferida no código da v1.0.18, sem teste com RF real.

### Falta no PC
- [ ] **Squelch automático contínuo** (Android 0.8.0): o limiar acompanha o ruído medido no espectro. O botão Auto do PC mede o ruído uma vez, por 0,5 s, e fixa o valor.
- [ ] **USB/LSB automático ao sintonizar em HF** (Android 0.8.0): LSB até 10 MHz e USB acima, sem desfazer a escolha manual dentro da mesma banda. No PC, só as teclas de banda trocam o modo.
- [ ] **Portadoras fixas no scanner** (Android 0.9.0): aprender na primeira passagem as portadoras sem modulação, como as do próprio dongle, listá-las sem parar nelas e voltar a parar se surgir modulação. O PC tem bloqueio manual e tempo máximo no canal.
- [ ] **Varredura rápida de memórias e do FRS** (Android 0.9.0): canais próximos medidos juntos no mesmo espectro, cada um no seu modo e largura. `Varrer categoria` no PC sintoniza um canal por vez e depende do squelch.
- [ ] **IQ antigo após trocar de trecho** (Android 0.9.0): descartar o que ainda estava na fila do dongle. Avaliar se o descarte de 2 linhas do scanner do PC basta com RTL-SDR real.
- [ ] **WAV IQ em float de 32 bits e centro desconhecido** (Android 0.10.0): o app Android abre também WAV IQ em ponto flutuante e pergunta o centro quando ele não está no nome do arquivo. O PC só abre PCM e assume 100 MHz.
- [ ] **AUTO que espera o sinal** (Android 0.11.0): sem sinal, repete a análise até ele aparecer. Não passa para CW em portadora sem modulação (repetidora calada ou portadora do dongle), não pula para o canal a 12,5 kHz e ignora o pico de DC. O PC analisa uma vez por sintonia, aceita sinais a até 15 kHz e trata portadora estreita como CW.

### Já existe no PC
- [x] Modo AUTO, que detecta o modo do sinal sintonizado (chegou ao Android na 0.11.0).
- [x] Bandas de 433 MHz e 915 MHz, paletas e níveis automáticos do waterfall, zoom por pinça.
- [x] Canais FRS prontos, no pacote `Rádio comunicador (FRS e PMR446)`.
- [x] Scanner que para nos sinais e varre faixa personalizada.
- [x] Gravação de áudio e IQ, WAV IQ em PCM, CSV do CHIRP, redução de ruído, notch, equalizador, APRS, DTMF e CTCSS (chegaram ao Android na 0.10.0).
- [x] Data da versão ao lado do número: prevista para a 1.0.19 no PC, na 0.10.0 no Android.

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

### SDRplay RSP não detectado no Windows e "\n\n" literal no Diagnóstico RSP (25/12/2026)
- **Estado:** implementado na v1.0.20 (PR #65), com acesso direto à API SDRplay 3.x instalada pelo usuário. Testado só com uma biblioteca simulada; **RSP real pendente**. Faltam na interface a antena, os filtros FM/DAB e o Bias-T do RSP.
- **Relato:** PY1MHZ, por foto da tela encaminhada pelo mantenedor em 25/12/2026. Com a fonte `SDRplay / MSi-SDR (RSP)`, a lista mostra "(Nenhum RSP detectado — SDRplay API ou Mirics)" e o botão Diagnóstico RSP responde "Nenhum backend RSP/Mirics encontrado pelo SoapySDR". A caixa exibe `\n\n` escrito no texto, no lugar das quebras de linha.
- **Não informado:** modelo do RSP, versão do SDR Tool (cortada na foto), versão do Windows, se a API SDRplay está instalada e se o receptor funciona em outro programa (SDRuno, SDRconnect, SDR++).
- **Causa da detecção (conferida no código da v1.0.19, sem teste com RSP real):** o RSP só é procurado pelo módulo Python `SoapySDR` (`pt2vhf/sources/mirics.py`), e nem o SoapySDR nem o SoapySDRPlay3 são instalados ou empacotados no build (`pt2vhf.spec`, `packaging/`, workflows, requisitos). No instalador e no portátil a importação falha, `_enumerate` devolve lista vazia sem avisar, e nenhum RSP deve aparecer, mesmo com a API SDRplay instalada. A mensagem atribui o problema às dependências do usuário e manda usar `SoapySDRUtil`, que também não vem no pacote.
- **Causa do `\n\n` (confirmada no código):** `show_rsp_diagnostics`, em `pt2vhf/ui/panels.py`, usa `\\n` nas strings em vez de `\n`, nos dois casos (com e sem receptor encontrado).
- **Resolver:**
  - [x] Fazer o RSP funcionar no pacote Windows: empacotar SoapySDR e SoapySDRPlay3, ou acessar a API SDRplay 3.x diretamente. A API em si continua instalada pelo usuário; conferir as licenças antes de distribuir qualquer parte. Avaliar Linux e macOS depois.
  - [x] Separar no diagnóstico: SoapySDR ausente no programa, plugin ausente, API ou serviço SDRplay ausente, e receptor não conectado. Dizer o que fazer em cada caso.
  - [x] Trocar `\\n` por `\n` e conferir a caixa nos 7 idiomas, com teste de regressão que recuse `\n` literal no texto.
  - [ ] Validar recepção com RSP real antes de dar como resolvido.
- **Conferir com o usuário:** na foto, a sintonia mostra RF 144,475 MHz e SDR 244,475 MHz, com conversor externo de 100 MHz. Se ele não usa upconverter, precisa desligar essa opção para receber na frequência certa.
- [ ] **Responder ao PY1MHZ** pedindo os dados que faltam e, depois da correção, avisar a versão que a contém.
- **Android:** não se aplica. É defeito da versão PC, e o app Android só usa RTL-SDR no USB.

### Gravar um período inteiro e reproduzir como se fosse ao vivo (registrado em 25/12/2026)
> backlog versão pc, uma forma de se gravar um período para dar replay depois, mas não só o áudio, tudo e poder dar zoom, mudar frequencia, etc.. como se fosse ao vivo

- **Estado:** implementado na v1.0.20 (PR #65) e no Android 0.12.0, com o mesmo formato de arquivo (WAV/RF64 com os trechos no próprio arquivo, sem dividir em partes). Testado com sinais sintéticos.
- [ ] **Falta o aceite:** 1 h com RTL-SDR real.
- **Pedido:** gravar o IQ de toda a faixa recebida, não só o áudio, e reabrir depois com o receptor completo: waterfall, zoom, troca de frequência e de modo, filtros, squelch e decodificadores.
- **O que já existe (conferido no código da `main`, sem teste com RF real):** `Gravar IQ` salva a faixa inteira em WAV PCM16, e a fonte `Arquivo IQ` a reproduz em repetição, com VFO, modo e zoom livres dentro da largura gravada. `Voltar no tempo` guarda até 60 s em memória, com botões só para voltar 10 s, voltar 30 s e retornar ao vivo, e se perde ao fechar.
- **O que falta:**
  - [x] Controles de reprodução: linha do tempo com horário original, pausa, salto para qualquer ponto e repetição opcional. Ao saltar, limpar o estado do DSP e dos decodificadores.
  - [x] Gravações longas: o WAV para em 4 GB, cerca de 15 min a 1,2 MS/s. Dividir em partes reproduzidas como uma só, ou usar um formato sem esse limite. Avaliar 8 bits por componente, como no `Voltar no tempo` (1 h a 1,2 MS/s: cerca de 17 GB em 16 bits e 8,6 GB em 8 bits).
  - [x] Metadados da sessão: início, taxa, ganho, PPM e cada mudança da frequência central. Hoje só o centro inicial fica no nome do arquivo, e mudar o centro durante a gravação deixa as frequências erradas no replay.
  - [x] Escrita em disco fora da thread de DSP, com estimativa de tamanho e tempo restante, aviso de disco cheio e registro de blocos perdidos.
  - [x] Salvar em arquivo o que está no buffer do `Voltar no tempo`.
- **Limite:** no replay só dá para sintonizar dentro da faixa que o SDR recebia no momento da gravação; fora dela não há sinal gravado.
- **Aceite:** gravar pelo menos 1 h com RTL-SDR real, com uma mudança de centro no meio; reabrir, saltar para um horário e ouvir dois sinais em frequências e modos diferentes, com frequências corretas e sem blocos perdidos.
- **Android:** mesmo recurso registrado no `BACKLOG.md` de `alexpmr/sdr-android`.

### SDRplay RSP1B: taxa de amostragem limitada a 2,8 MS/s — 29/12/2026
- **Relato:** Otto (thread Gmail 1a271242d02c2277), em 28/12/2026: na 1.0.20 no macOS o SDRplay RSP1B foi reconhecido e funciona (confirmação com hardware real), mas o programa só oferece até 2,8 MS/s, enquanto o RSP1B aceita até 10 MS/s. Ele acha que a lista de taxas ainda é a do RTL-SDR.
- **Causa provável:** a lista de taxas de amostragem não é montada conforme o receptor; a fonte SDRplay herda os limites do RTL-SDR.
- **Resolver:** oferecer as taxas suportadas pelo receptor SDRplay (até 10 MS/s no RSP1B), avaliando o impacto em CPU e no waterfall.

### NR com pouca variação no slider e passa-baixa de AF sem efeito audível no macOS (1.0.18) — 19/12/2026
- **Relato:** Otto (Mau PuraVida), RTL-SDR Blog V4, macOS 27.0.1, SDR Tool 1.0.18. Refez o teste em AM numa estação internacional com as configurações corretas (vídeo InternationalStationTest_AM, na pasta 1.0.18 do Google Drive dele). Com as configurações padrão, o áudio do SDR Tool e o do OnAir soam praticamente iguais nas mesmas estações. O NR ajuda, mas mover o slider de um extremo ao outro quase não muda o resultado. O filtro Neural Voice ajuda, um pouco melhor que o NR comum. Os filtros passa-baixa de AF parecem não fazer diferença (ele diz não conhecer bem esses filtros). Complemento (28/12/2026, thread Gmail 1a271242d02c2277): na 1.0.20 o NR está igual a antes, ou seja, ajuda um pouco, mas mover o controle de um extremo ao outro quase não muda o resultado.
- **Causa provável:** a faixa do slider do NR está estreita ou não chega ao estágio de redução em AM; os passa-baixa de AF podem não estar sendo aplicados em AM, ou as frequências de corte ficam acima da banda de áudio útil com filtro de 6 kHz.
- **Resolver:** conferir a curva do slider do NR (mínimo a máximo) em AM; conferir se os passa-baixa de AF entram na cadeia de áudio em AM e se os cortes são audíveis; atualizar o item de ruído em AM maior que o OnAir, que na 1.0.18 o Otto considera equivalente ao OnAir com as configurações padrão. Rever a curva do controle do NR para que mínimo e máximo tenham diferença audível clara.

### Áudio AM de onda curta menos claro que no OnAir/SDR++ com o mesmo nível de RF (RTL-SDR Blog V4, macOS) (15/12/2026)
- **Relato:** Otto (formulário do site, macOS 27.0.1, RTL-SDR Blog V4, SDR Tool 1.0.17). Depois da 1.0.17 sintoniza SSB no macOS (80 m e 40 m testados, funcionando bem). Relatou que emissoras de onda curta em AM ficam fracas ou menos claras: sinal horário em 5.000 MHz, faixa de 49 m e 9.435 MHz; no SDR++ e no OnAir, no mesmo Mac e na mesma antena, são ouvidas melhor. Enviou capturas em 9.435 MHz: OnAir com ganho 35 dB, AM 6 kHz, 2 Msps, -53,0 dBFS, SNR 10,2 dB; SDR Tool com ganho manual 38,9 dB, AGC do tuner desligado, amostragem direta desligada, sem conversor externo, AM 6 kHz, 1,92 MS/s, S-meter -54,6 dBFS (aprox. -99,6 dBm, S7), AGC Lento, NR desligado, sem passa-baixa de AF. O cabeçalho mostra "RTL-SDR R828D · biblioteca RTL-SDR Blog". Em 15/12/2026 (segunda mensagem) informou que a diferença é ruído: o SDR Tool tem mais ruído que o OnAir na mesma emissora AM. Ainda vai testar outro ajuste de AGC e o passa-baixa de AF. Complemento (16/12/2026): Otto avisou que, no teste dos vídeos da 1.0.18, o modo estava em LSB por engano, não em AM. A comparação de áudio com o OnAir e a avaliação do NR daquele teste não valem para AM; ele vai repetir em AM numa estação com sinal melhor. Aguardar o novo teste antes de concluir. Complemento (16/12/2026): Otto avisou que alguns vídeos da pasta PT2VHF_videos têm som, mas o sinal da estação estava ruim (e o modo estava em LSB); vai repetir com sinal melhor e em AM.
- **Causa provável:** o nível de RF é praticamente igual nos dois programas, então driver e ganho do tuner estão corretos; a diferença está na cadeia de áudio. Hipóteses: detector AM por envelope sem remoção adequada de portadora/DC ou sem detecção síncrona; AGC de áudio Lento respondendo mal ao desvanecimento de onda curta; filtro de canal de 6 kHz com resposta diferente (mais ruído fora da banda) ou falta de passa-baixa de AF por padrão; decimação a partir de 1,92 MS/s reduzindo a relação sinal/ruído. Aguardando do Otto: se o áudio é mais baixo, mais ruidoso ou distorcido, e o efeito de outro ajuste de AGC, do NR e do passa-baixa de AF.
- **Resolver:** comparar o áudio AM com o SDR++/OnAir no mesmo V4 e na mesma antena em 5.000 MHz, 49 m e 9.435 MHz; revisar o demodulador AM (remoção de portadora, opção de AM síncrono), o AGC de áudio em sinais com desvanecimento e a filtragem de AF padrão em AM. Testar com V4 real em macOS Apple Silicon.
- **Observações de interface vistas nas mesmas capturas (interface em inglês):** (a) o cabeçalho mostra "biblioteca RTL-SDR Blog" em português; (b) em Configurações > Receptor > Tuner, o texto de "RF / SDR tuning" aparece cortado na segunda linha ("(no converter)" ilegível); (c) o usuário procurou a escolha do driver RTL-SDR Blog na lista Fonte e não encontrou onde conferir a biblioteca em uso, fora o cabeçalho.

### NR (controle deslizante) sem efeito audível em AM de onda curta (macOS) (15/12/2026)
- **Relato:** Otto (formulário do site, macOS 27.0.1, RTL-SDR Blog V4, SDR Tool 1.0.17). Ouvindo emissoras na faixa de 49 m, moveu o controle deslizante do NR e não percebeu nenhum efeito no áudio. O "NR voice" funciona e ajudou em SSB. Em 15/12/2026 confirmou: o NR estava ligado e o controle não tem efeito audível em toda a faixa, do mínimo ao máximo. Em 16/12/2026 informou que, na versão nova para Mac (número não informado; a publicada é a 1.0.18), o NR agora parece funcionar, mas com pouco efeito ("doesn't really do much"). Na comparação de AM em emissora internacional achou mais ou menos igual, mas o OnAir também estava com dificuldade no sinal, então a comparação ficou inconclusiva. Pedido a ele: se com o NR no máximo, em AM, o chiado cai claramente, e nova comparação com emissora que o OnAir receba bem. Complemento (16/12/2026): Otto avisou que, no teste dos vídeos da 1.0.18, o modo estava em LSB por engano, não em AM. A comparação de áudio com o OnAir e a avaliação do NR daquele teste não valem para AM; ele vai repetir em AM numa estação com sinal melhor. Aguardar o novo teste antes de concluir. Complemento (16/12/2026): Otto avisou que alguns vídeos da pasta PT2VHF_videos têm som, mas o sinal da estação estava ruim (e o modo estava em LSB); vai repetir com sinal melhor e em AM.
- **Causa provável:** a confirmar. Hipóteses: o NR comum não está sendo aplicado na cadeia de áudio do modo AM (só em SSB/FM); o controle deslizante altera o parâmetro mas o NR não está ativado e a interface não deixa claro que é preciso ligar; efeito pequeno demais na faixa do controle com sinal AM com desvanecimento. Aguardando do Otto: modo em uso (AM), se o NR estava ligado e se não há efeito em toda a faixa do controle.
- **Resolver:** testar o NR em AM, SSB e FM no macOS e conferir se o controle atua em todos os modos; se o controle depende de o NR estar ligado, deixar isso visível (desabilitar o controle com o NR desligado ou ligar o NR ao mover). Revisar a intensidade do efeito em AM. Confirmar com ele a versão em uso e conferir, com os vídeos, se a faixa de redução do NR (cerca de -4 dB a -19 dB na 1.0.18) está chegando ao áudio em AM no macOS.

### Cascata "quebra" ao aproximar o zoom com dois dedos no trackpad (macOS) (15/12/2026)
- **Relato:** Otto (formulário do site, macOS 27.0.1, RTL-SDR Blog V4, SDR Tool 1.0.17). Ao dar zoom na cascata com dois dedos, funciona até certo ponto e depois a cascata "quebra", sem zoom exagerado. Disse que é difícil de descrever e que vai tentar enviar um vídeo. Em 15/12/2026 confirmou que, ao reduzir o zoom, a cascata volta ao normal (não precisa reiniciar). Em 16/12/2026 informou que, depois de instalar a versão nova para Mac (número não informado; a publicada é a 1.0.18, que mudou o zoom por pinça), o problema da cascata continua. Enviou vídeos numa pasta do Google Drive (PT2VHF_videos, compartilhada com o mantenedor). Pedido a ele: versão do cabeçalho, largura do span quando quebra e se volta ao normal ao reduzir o zoom. Complemento (16/12/2026): Otto confirmou que o teste dos vídeos foi na 1.0.18 (macOS, RTL-SDR Blog V4), ou seja, o problema continua na 1.0.18. Diz que quebra com pouco zoom manual; há um vídeo específico mostrando isso na pasta do Drive que ele compartilhou (PT2VHF_videos), com os vídeos renomeados por assunto. Complemento (19/12/2026): refez o teste do waterfall usando os botões de zoom em vez do zoom com dois dedos: o waterfall quebra em 200k, 50k e 10k. Em 500k funciona bem. Alternar entre 200k, 50k e 10k não traz o waterfall de volta ao normal; voltando para 500k ou Total ele volta ao normal (SDR Tool 1.0.18). Complemento (28/12/2026, thread Gmail 1a271242d02c2277): na versão 1.0.20 no macOS o problema de zoom do waterfall continua e agora acontece também no span de 500k (na 1.0.18 só quebrava em 200k, 50k e 10k; 500k e Total ficavam normais). Enviou captura de tela. Perguntado se ocorre com o RTL-SDR Blog V4 e com o SDRplay RSP1B, quais spans ficam normais e a taxa de amostragem usada; aguardando resposta. Complemento (31/12/2026, thread Gmail 1a271242d02c2277): na 1.0.20 no macOS o waterfall quebra no span de 500k com os dois receptores (RTL-SDR Blog V4 e SDRplay RSP1B) e com qualquer taxa de amostragem; só o span Total fica normal. Enviou duas capturas de tela (500k.png e Total.png, na thread). Comentou que talvez seja só exigência dele com a aparência. Confirmou também que a recepção do RSP1B a 2,8 MS/s está boa (áudio, waterfall e sintonia em HF e VHF).
- **Causa provável:** a confirmar com o vídeo. Hipóteses: a partir de certo nível de zoom o número de bins da FFT por pixel fica menor que 1 e o desenho da cascata falha (faixas, deslocamento ou linhas antigas em escala diferente das novas); gesto de pinça do trackpad do macOS gerando passos de zoom fora dos limites; histórico da cascata não redesenhado ao mudar o span. Atualização (19/12/2026): o problema não está no gesto de pinça e sim no desenho do waterfall em spans de 200 kHz para baixo (reamostragem ou mapeamento das linhas da FFT para a largura exibida quando o span fica bem menor que a taxa de amostragem), no build do macOS. Atualização (29/12/2026): a correção da 1.0.18 (zoom por pinça, limite de 1 kHz) não cobre o caso dele; pode haver relação com a taxa de amostragem ou com a nova fonte SDRplay, já que piorou na 1.0.20. Atualização (01/01/2027): como não depende do receptor nem da taxa de amostragem, o defeito está no desenho do waterfall com zoom (lado da exibição), não na fonte de sinal.
- **Resolver:** reproduzir no macOS com gesto de pinça no trackpad, aproximando aos poucos até falhar; limitar o zoom máximo ao que a FFT resolve ou interpolar; redesenhar ou limpar o histórico da cascata ao mudar o zoom. Ver os vídeos do Otto e reproduzir com o V4 real no macOS (o teste com V4 real no macOS ficou pendente na 1.0.18). Aguardando do Otto: largura aproximada do span quando quebra. Reproduzir no macOS com os botões 200k, 50k e 10k; conferir o cálculo dos bins e da textura do waterfall nesses spans; validar que o waterfall fica correto em todos os spans e ao alternar entre eles. Reproduzir no macOS com os spans 500k/200k/50k/10k nas taxas disponíveis para RTL-SDR e SDRplay e corrigir o desenho do waterfall com zoom. Reproduzir no macOS em 500k/200k/50k/10k com qualquer receptor, comparar com as capturas do Otto e corrigir o desenho do waterfall com zoom.

### macOS sem o driver RTL-SDR Blog: não sintoniza HF/SSB no V4 (13/12/2026)
- **Relato:** Otto (formulário do site, macOS 27.0.1) elogiou o programa e informou que não consegue sintonizar as bandas de SSB porque falta o driver RTL-SDR Blog; não há como selecioná-lo no macOS. Em resposta, informou: RTL-SDR Blog V4, SDR Tool 1.0.16; as bandas são 80 m, 40 m e 20 m; no mesmo Mac, SDR++ e OnAir recebem essas bandas sem problema. Gostou de sintonizar 4 frequências ao mesmo tempo e da varredura rápida.
- **Causa provável:** a biblioteca do driver RTL-SDR Blog só é baixada e empacotada no build Windows (packaging/rtlsdr_blog, passo "Driver RTL-SDR Blog" do build.yml) e rtlsdr_source.py só a carrega com sys.platform == "win32". No macOS e no Linux o programa usa sempre a librtlsdr padrão, com a qual o V4/V4L não recebe HF (abaixo de 24 MHz) pelo conversor interno. A opção Configurações → Biblioteca do RTL-SDR aparece no macOS, mas "Driver RTL-SDR Blog" não tem efeito, e a mensagem de aviso manda escolher uma opção que não existe nessa plataforma.
- **Resolver:** incluir a librtlsdr do driver RTL-SDR Blog (dylib arm64) no pacote macOS e (.so) no Linux, e carregá-la como no Windows, com retorno à biblioteca padrão se não abrir; ajustar a mensagem e a opção de Configurações conforme a plataforma; documentar em requisitos. Testar com RTL-SDR Blog V4 real em macOS Apple Silicon.
- **Atualização (15/12/2026):** o Otto confirmou com RTL-SDR Blog V4 real no macOS e SDR Tool 1.0.17: 80 m e 40 m recebidos, SSB funcionando.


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
