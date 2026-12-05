# PT2VHF Support no SDR Tool (tela "Apoie o projeto")

Contribuição voluntária por Pix, Buy Me a Coffee e GitHub Sponsors. O SDR Tool continua 100%
gratuito, sem publicidade, sem assinatura obrigatória e sem nenhuma diferença de funções entre
quem contribui e quem não contribui. Nenhuma função do programa consulta este módulo.

## Referência

O módulo é um **porte** do publicado no PT2VHF Mesh Analyzer **v0.7.5** (repositório
`alexpmr/PT2VHF-Mesh-Analyzer`, tag `v0.7.5`), com o desenho de tela que o Mesh adotou na v0.7.3
(#254): cartão do Pix com a marca, o **QR Code de valor livre** e a chave embaixo; sem campo de
valor, sem formulário e sem botão de copiar. O contrato, a configuração, a chave e os endereços
são os mesmos. A documentação completa fica lá, em `docs/support/`:

- `ARCHITECTURE.md`: componentes e fluxo de validação;
- `SECURITY.md` e `THREAT_MODEL.md`: controles e ameaças;
- `KEY_MANAGEMENT.md`, `DEPLOYMENT.md`, `INCIDENT_RESPONSE.md`: chave, publicação e incidentes
  (só o mantenedor);
- `TEST_PLAN.md`: plano de testes.

Esta pasta guarda apenas `support.schema.json` e `support.example.json` (cópias idênticas às da
referência; um teste confere que o esquema descrito bate com o código) e este arquivo, que
descreve o que é diferente aqui.

| Item | Valor (igual em todos os programas PT2VHF) |
|---|---|
| Configuração | `https://www.pt2vhf.com/api/support.json` (até 16 KiB) |
| Assinatura | `https://www.pt2vhf.com/api/support.json.sig` (até 1 KiB) |
| Algoritmo | Ed25519, fixo no código |
| Chave confiável | `key_id` `c166fd0e203c8a4c`, pública `wq5Jb4iLSJ4G1O1eb8aH+rUFa2HTVQFMLYbb8PUE9GQ=` |
| Chaves revogadas | nenhuma |
| Destinos | `https://github.com/sponsors/alexpmr`, `https://buymeacoffee.com/pt2vhf`, `https://www.pt2vhf.com` |

O `key_id` foi recalculado (16 primeiros dígitos hex do SHA-256 da chave pública) e é conferido
por `tests/test_support_ui.py`, que também exige que a lista de confiáveis seja exatamente essa
chave e que a de revogadas esteja vazia. A chave privada não existe neste repositório, no CI nem
no programa, e este projeto não tem cópia da ferramenta de assinatura.

## O que é diferente no SDR Tool

| Ponto | Mesh Analyzer v0.7.5 | SDR Tool |
|---|---|---|
| Código | `mesh_analyzer/support/` | `pt2vhf/support/` |
| TLS | `mesh_analyzer.net.ssl_context()` | `ssl.create_default_context()` (certificados do sistema), com a mesma checagem de TLS 1.2+, cadeia e nome |
| User-Agent | `PT2VHF-Mesh-Analyzer/<versão>` | `PT2VHF-SDR-Tool/<versão>` (o mesmo prefixo do OTA, `updater.USER_AGENT`) |
| QR Code | `pix.qr_rows` com `reportlab.graphics.barcode.qrencoder` (correção M) | `pix.qr_rows` com `segno` (correção M, sem *boost*); o BR Code é o mesmo, byte a byte (`build_payload` idêntico) |
| Pix com valor | `service.pix()` e rota `/api/support/pix`, sem uso na tela | não portados: a tela só recebe o QR de valor livre de `status()` |
| Log | `pt2vhf.mesh` | `pt2vhf.support` (só códigos de motivo) |
| Interface | página web (`ui.html`) + API local `/api/support/*` | diálogo Qt `pt2vhf/ui/support_dialog.py`, sem rota HTTP |
| Acesso pela rede | rotas protegidas | o painel web (`webserver.py`) **não** tem tela nem rota de apoio: `/api/support/*` responde 404 |
| Idiomas | pt, en, es | os 7 do programa (pt, en, es, fr, de, it, zh); en/es iguais aos da referência |
| Marca Pix | `supportPixMark` embutida no `ui.html` | o mesmo PNG (360 × 160, SHA-256 `6caf53ff…`), em `pt2vhf/assets/support/pix-mark.png`, exibido com 180 × 80 px sobre fundo branco |
| Tela estreita | CSS `flex-wrap` / `grid auto-fit` | abaixo de 520 px os blocos de link descem; o QR encolhe (até 160 px) e a chave quebra em qualquer caractere; sem rolagem horizontal |
| Cache | `support/` no perfil do app | `%APPDATA%\PT2VHF-SDR-Tool\support\` ou `~/.config/PT2VHF-SDR-Tool/support/` |

`schema.py`, `crypto.py`, `urls.py`, `store.py`, `trust.py`, `errors.py` e `client.py` são cópias da
referência com só as mudanças acima.

## Desenho da tela (Mesh v0.7.5)

1. Introdução: a primeira frase em destaque, a segunda mais discreta.
2. Bloco do Pix com faixa lateral Verde Pix (`#77B6A8`): cartão branco centralizado (até 300 px)
   com a marca Pix, o QR Code de valor livre (até 240 px, margem de 4 módulos) e a chave embaixo
   (negrito, 17 px, selecionável); depois "Beneficiário esperado: NOME — CIDADE" e o aviso do
   beneficiário. Nenhum botão no bloco.
3. "Outras formas de contribuir": Buy Me a Coffee e GitHub Sponsors lado a lado, cada um com ícone,
   nome, descrição e servidor de destino.
4. "Obrigado pelo apoio! 73 de PT2VHF" e o link do site.

O QR Code é gerado pelo serviço a partir da chave e do beneficiário já validados, sem valor (o banco
pergunta o valor). A tela só o desenha se a matriz for quadrada, de 21 a 177 módulos e só de "0" e
"1"; caso contrário mostra a marca e a chave. A chave vem só da configuração assinada; não há chave
no código e ela não vai para o log.

**Pendências da marca Pix:** a imagem é a fornecida pelo mantenedor no Mesh Analyzer (igual da v0.7.1 à v0.7.5); não foi
conferida contra o arquivo original do Banco Central (issue 249 do Mesh Analyzer), e não ficou
confirmado em fonte oficial se quem só recebe doações precisa de licença para usar a marca.

## Onde aparece

- Botão **♥ Apoie o projeto** no cabeçalho, ao lado de "Verificar atualizações".
- Menu **Ajuda → ♥ Apoie o projeto…**.
- Botão **♥ Apoie o projeto** na janela **Ajuda → Sobre**.

A tela não abre sozinha. A primeira consulta ao site acontece quando ela é aberta, em segundo
plano (thread do serviço); a interface só acompanha o resultado com um `QTimer`. Qualquer falha
mostra "Contribuições temporariamente indisponíveis" e o restante do programa segue normal.

## Dependências novas

- **cryptography** (PyCA, Apache-2.0/BSD): verificação Ed25519 (`Ed25519PublicKey`), suportada
  desde a 2.6; exigimos `>=42`, com rodas para Python 3.10+ em Windows, Linux e macOS.
- **segno** (BSD-3, Python puro, `>=1.6`): matriz do QR Code. O Mesh usa o `qrencoder` do ReportLab,
  que aqui seria uma dependência grande só para isso.

## Testes

- `tests/test_support_core.py` e `tests/test_support_pix.py`: portados da referência (assinatura
  ausente, trocada, de outra chave, revogada, byte alterado; algoritmo; JSON estrito; esquema;
  validade; rollback e replay; cache; redirecionamento; URLs; chave Pix e beneficiário; logs; BR Code
  com o exemplo do Banco Central, CRC16 e QR Code; QR de valor livre no `status()` e falha do QR sem
  derrubar a chave) e a garantia de que a tela não tem formulário de valor.
- `tests/test_support_ui.py`: tela Qt com configuração assinada por chave descartável (ordem do
  bloco Pix, cartão branco com marca/QR/chave, QR = matriz do serviço, matriz inválida mostra só
  marca e chave, sem botão nem campo, tela estreita, texto puro), botões, traduções,
  painel web sem rotas, chave de produção exata, dependências e ausência de chave privada.
- `--selftest`: confere Ed25519, a chave embutida, a marca Pix, o BR Code do exemplo do Banco Central
  e o QR local no executável, sem rede.
- Conferido à mão: o QR desenhado pela tela (640 e 340 px de largura) foi lido pelo leitor do OpenCV e
  devolveu o BR Code esperado; com a configuração publicada, o BR Code é idêntico ao do Mesh v0.7.5.
