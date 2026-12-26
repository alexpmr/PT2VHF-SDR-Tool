# SDRplay RSP e compatíveis MSi-SDR

Vale a partir da v1.0.20. Fonte `SDRplay / MSi-SDR (RSP)`, na aba Receptor.

## SDRplay (RSP1, RSP1A, RSP1B, RSP2, RSPduo, RSPdx, RSPdx-R2)
1. Instale a API 3.x no site oficial, https://www.sdrplay.com/, e reinicie o computador. A biblioteca e o serviço são da SDRplay e não vêm no PT2VHF SDR Tool.
2. Conecte o receptor e feche o SDRuno, o SDRconnect e outros programas que o usem.
3. Escolha a fonte, clique em ↻ e em **Ligar**.

O programa usa `sdrplay_api` direto (`pt2vhf/sources/sdrplay_api.py`), em FI zero, com o conversor a partir de 2 MS/s e decimação da própria API nas taxas menores. O RSPduo trabalha com um sintonizador, o A. Referência: [SDRplay API Specification v3.15](https://sdrplay.com/wp-content/uploads/2026/04/SDRplay_API_Specification_v3.15.pdf).

## Compatíveis MSi-SDR (Mirics)
Usam o SoapySDR com o módulo [SoapyMiri](https://github.com/ericek111/SoapyMiri), instalados à parte e acessíveis ao mesmo Python do programa. O executável Windows não enxerga módulos de outro Python. O nome "RSP1" na caixa não garante que a API da SDRplay aceite o receptor.

## Se não aparecer
Clique em **Diagnóstico RSP**: ele separa API não instalada, serviço parado, versão incompatível, receptor não conectado ou em uso e SoapySDR ausente. Nenhum driver USB é instalado ou trocado; não troque um driver que já funciona em outro programa.

## O que falta validar
- Recepção com um RSP real, em HF, 2 m e 70 cm: sensibilidade, ganho, AGC, taxas e desconexão.
- Escolha de antena, filtros de entrada (FM/DAB) e Bias-T, ainda sem controle na interface.
