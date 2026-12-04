"""Testes isolados da API para configuração e cadeia do LLM."""

import pytest
from dataclasses import fields
from unittest.mock import Mock

from accounting_agent.config import ConfigurationError, Settings, load_settings
from accounting_agent.llm import client
from accounting_agent.llm import experiments


def test_load_settings_uses_environment_without_reading_dotenv(monkeypatch):
    monkeypatch.setattr("accounting_agent.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.setenv("OPENAI_API_KEY", "fake-test-key")
    monkeypatch.setenv("OPENAI_MODEL", "gpt-6-luna")
    monkeypatch.setenv("OPENAI_MAX_TOKENS", "300")
    settings = load_settings()
    assert (settings.model, settings.max_tokens) == ("gpt-6-luna", 300)


def test_load_settings_rejects_missing_key(monkeypatch):
    monkeypatch.setattr("accounting_agent.config.load_dotenv", lambda *args, **kwargs: None)
    monkeypatch.delenv("OPENAI_API_KEY", raising=False)
    with pytest.raises(ConfigurationError):
        load_settings()


def test_chain_uses_prompt_pipe_llm_and_invoke(monkeypatch):
    settings = Mock(api_key="fake", model="gpt-6-luna", max_tokens=300, timeout=30)
    chain = Mock()
    prompt = Mock()
    prompt.__or__ = Mock(return_value=chain)
    monkeypatch.setattr(client.ChatPromptTemplate, "from_messages", lambda messages: prompt)
    monkeypatch.setattr(client, "ChatOpenAI", lambda **kwargs: Mock())
    chain.invoke.return_value = "ok"
    assert client.invoke_chain("system", "human {x}", settings, x="value") == "ok"
    chain.invoke.assert_called_once_with({"x": "value"})


def test_api_error_is_wrapped(monkeypatch):
    settings = Mock(api_key="fake", model="gpt-6-luna", max_tokens=300, timeout=30)
    monkeypatch.setattr(client, "build_chain", lambda *args: Mock(invoke=Mock(side_effect=OSError("offline"))))
    with pytest.raises(RuntimeError, match="chamada ao modelo falhou"):
        client.invoke_chain("system", "human", settings)


def test_settings_repr_hides_api_key():
    settings = Settings("secret-test-key", "test-model", 300, 30)
    assert "secret-test-key" not in repr(settings)
    assert next(field for field in fields(Settings) if field.name == "api_key").repr is False


def test_experiments_make_five_calls_and_repeat_first_prompt(monkeypatch):
    monkeypatch.setattr(experiments, "load_settings", lambda: object())
    calls = []

    def fake_invoke(system, human, settings, **values):
        calls.append((system, human, values))
        return Mock(content=f"resposta-{len(calls)}", usage_metadata={"output_tokens": 3})

    monkeypatch.setattr(experiments, "invoke_chain", fake_invoke)
    experiments.run_experiments()
    assert len(calls) == 5
    assert calls[0] == calls[1]
    assert calls[0][1] == "Classifique: {descricao}"
    assert calls[0][2] == {"descricao": "papel e toner, R$ 480"}
    assert calls[3][1] == calls[4][1].split("\n", 1)[1]
    assert calls[3][2] == {"descricao": "Recebimento de R$ 1.200 por um serviço prestado."}
    assert calls[4][2]["descricao"] == calls[3][2]["descricao"]
    assert "plano" in calls[4][2]


def test_experiment_failure_stops_later_calls(monkeypatch):
    monkeypatch.setattr(experiments, "load_settings", lambda: object())
    calls = []

    def fail_first(*args, **kwargs):
        calls.append((args, kwargs))
        raise RuntimeError("falha simulada")

    monkeypatch.setattr(experiments, "invoke_chain", fail_first)
    with pytest.raises(RuntimeError, match="falha simulada"):
        experiments.run_experiments()
    assert len(calls) == 1
