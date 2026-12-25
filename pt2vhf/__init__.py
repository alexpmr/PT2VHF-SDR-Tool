"""PT2VHF SDR Tool - receptor SDR com interface estilo radioamador."""

__version__ = "1.0.20"
__date__ = "2026-12-25"  # dia em que a versão foi gerada; igual ao do CHANGELOG
APP_NAME = "PT2VHF SDR Tool"


def version_date() -> str:
    """Data da versão como aparece na interface: dd/mm/aaaa."""
    return "/".join(reversed(__date__.split("-")))
