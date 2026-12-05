rtl_433 embarcado no PT2VHF SDR Tool
====================================

rtl_433 (c) Benjamin Larsson e colaboradores, licenciado sob a GNU General
Public License v2.0 ou posterior (ver COPYING). É um programa separado,
executado pelo PT2VHF SDR Tool sem modificações; o SDR Tool entrega o IQ
por uma conexão local no protocolo rtl_tcp (127.0.0.1) e lê os eventos JSON
da saída padrão. Somente recepção: nenhuma saída de rede (MQTT, HTTP,
syslog) é ativada e arquivos rtl_433.conf do usuário são ignorados.

Versão: ver SOURCE_COMMIT.txt (tag e commit).
Fonte: https://github.com/merbanan/rtl_433
O código-fonte correspondente exato está em source/ (git archive do commit
fixado, conferido no build). No Windows é usado o executável oficial
"rtl_433_64bit_static.exe" (MinGW-w64, estático) da mesma release,
conferido por SHA-256 e renomeado para rtl_433.exe.

Fornecido SEM QUALQUER GARANTIA.
