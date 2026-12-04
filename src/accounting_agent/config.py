"""Carregamento e validação das configurações do AccountingAgent."""

from dataclasses import dataclass, field
import math
import os
from pathlib import Path

from dotenv import load_dotenv


class ConfigurationError(ValueError):
    """Indica uma configuração ausente ou inválida."""


@dataclass(frozen=True)
class Settings:
    """Configurações necessárias para acessar o modelo de linguagem."""

    api_key: str = field(repr=False)
    model: str
    max_tokens: int
    timeout: float


def load_settings() -> Settings:
    """Carrega o arquivo .env sob demanda e valida os parâmetros do modelo."""
    load_dotenv(Path.cwd() / ".env", override=False)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "gpt-6-luna").strip()
    try:
        max_tokens = int(os.getenv("OPENAI_MAX_TOKENS", "300"))
        timeout = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "30"))
    except ValueError as error:
        raise ConfigurationError("Limite de tokens ou timeout inválido.") from error
    if not api_key or not model or max_tokens < 1 or not math.isfinite(timeout) or timeout <= 0:
        raise ConfigurationError("Configure a chave, o modelo, tokens e timeout válidos.")
    return Settings(api_key, model, max_tokens, timeout)
