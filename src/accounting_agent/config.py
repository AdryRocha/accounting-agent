"""Carregamento e validação das configurações do AccountingAgent."""

from dataclasses import dataclass, field
import math
import os
from pathlib import Path

from dotenv import load_dotenv


class ConfigurationError(ValueError):
    """Indica uma configuração ausente ou inválida."""

    def __init__(self, message: str, *, parameter: str | None = None) -> None:
        super().__init__(message)
        self.parameter = parameter


@dataclass(frozen=True)
class Settings:
    """Configurações necessárias para acessar o modelo de linguagem."""

    api_key: str = field(repr=False)
    model: str
    max_tokens: int
    timeout: float


def load_settings(*, read_dotenv: bool = True) -> Settings:
    """Valida o ambiente, com leitura opcional da configuração local."""
    if read_dotenv:
        load_dotenv(Path.cwd() / ".env", override=False)
    api_key = os.getenv("OPENAI_API_KEY", "").strip()
    model = os.getenv("OPENAI_MODEL", "gpt-6-luna").strip()
    if not api_key:
        raise ConfigurationError("A chave de API está ausente.", parameter="OPENAI_API_KEY")
    if not model:
        raise ConfigurationError("O modelo está ausente.", parameter="OPENAI_MODEL")
    try:
        max_tokens = int(os.getenv("OPENAI_MAX_TOKENS", "300"))
    except ValueError:
        raise ConfigurationError("Limite de saída inválido.", parameter="OPENAI_MAX_TOKENS") from None
    if max_tokens < 1:
        raise ConfigurationError("Limite de saída inválido.", parameter="OPENAI_MAX_TOKENS")
    try:
        timeout = float(os.getenv("OPENAI_TIMEOUT_SECONDS", "30"))
    except ValueError:
        raise ConfigurationError("Timeout inválido.", parameter="OPENAI_TIMEOUT_SECONDS") from None
    if not math.isfinite(timeout) or timeout <= 0:
        raise ConfigurationError("Timeout inválido.", parameter="OPENAI_TIMEOUT_SECONDS")
    return Settings(api_key, model, max_tokens, timeout)
