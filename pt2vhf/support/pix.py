"""Dados do Pix que vêm da configuração assinada: chave, beneficiário e valores sugeridos.

Desde o PT2VHF Mesh Analyzer v0.7.1 a tela mostra só a chave Pix (com "Copiar chave Pix") e o
beneficiário esperado. O gerador de BR Code e de QR Code da v0.7.0 foi retirado da tela por decisão
do mantenedor e não foi portado. Aqui ficam só as conferências do esquema fechado: tipo da chave
(com dígitos verificadores de CPF e CNPJ), nome do beneficiário até 25 e cidade até 15 caracteres
em ASCII simples e valores sugeridos (``suggested_amounts`` continua no arquivo e continua sendo
validado, embora a tela não o use). Valores usam ``Decimal``; não há ponto flutuante. Este módulo
não fala com a rede nem registra nada em log.

Quem confere o beneficiário e confirma o pagamento é o usuário, no aplicativo do banco. Não há como
o app saber se um Pix foi feito.
"""
from __future__ import annotations

import re
from decimal import Decimal

CENT = Decimal("0.01")
MAX_PRESETS = 8
CURRENCY = "BRL"
# Faixa aceita para os valores sugeridos pela configuração.
CUSTOM_MIN = Decimal("1.00")
CUSTOM_MAX = Decimal("10000.00")

_EVP = re.compile(r"[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}")
_PHONE = re.compile(r"\+[1-9][0-9]{9,13}")
_EMAIL = re.compile(r"[a-z0-9._+-]{1,64}@[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?"
                    r"(?:\.[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?)+")
_TEXT = re.compile(r"[A-Za-z0-9](?:[A-Za-z0-9.-]| (?! ))*")


def _cpf(digits: str) -> bool:
    if len(set(digits)) == 1:
        return False
    for size in (9, 10):
        check = sum(int(d) * (size + 1 - i) for i, d in enumerate(digits[:size])) * 10 % 11 % 10
        if check != int(digits[size]):
            return False
    return True


def _cnpj(digits: str) -> bool:
    if len(set(digits)) == 1:
        return False
    for size in (12, 13):
        weights = [(size - 7 - i) if i < size - 8 else (size + 1 - i) for i in range(size)]
        rest = sum(int(d) * w for d, w in zip(digits, weights)) % 11
        if (0 if rest < 2 else 11 - rest) != int(digits[size]):
            return False
    return True


def key_type(key) -> str:
    """Tipo da chave Pix: cpf, cnpj, phone, email ou evp. ValueError se não for uma chave válida."""
    if not isinstance(key, str) or not 1 <= len(key) <= 77:
        raise ValueError("Chave Pix inválida")
    if _EVP.fullmatch(key):
        return "evp"
    if _PHONE.fullmatch(key):
        return "phone"
    if key.isascii() and key.isdigit():
        if len(key) == 11 and _cpf(key):
            return "cpf"
        if len(key) == 14 and _cnpj(key):
            return "cnpj"
        raise ValueError("Chave Pix inválida")
    if _EMAIL.fullmatch(key):
        return "email"
    raise ValueError("Chave Pix inválida")


def merchant_text(value, limit: int) -> str:
    """Nome ou cidade do beneficiário: ASCII simples, sem acentos, até ``limit`` caracteres."""
    if not isinstance(value, str) or not 1 <= len(value) <= limit or not _TEXT.fullmatch(value) or value.endswith(" "):
        raise ValueError("Texto do beneficiário inválido")
    return value


def suggested_amount(value) -> Decimal:
    """Valor sugerido da configuração assinada: reais inteiros (10, 25, 50...), sem ponto flutuante."""
    if type(value) is not int or not CUSTOM_MIN <= value <= CUSTOM_MAX:
        raise ValueError("Valor sugerido inválido")
    return Decimal(value).quantize(CENT)


def format_amount(value: Decimal) -> str:
    return str(value.quantize(CENT))
