# accounting-agent
AccountingAgent (MeuAssistenteContábil) — Projeto integrador do curso Engenharia de Agentes em Produção do I2A2 Brasil. Sistema agêntico desenvolvido em Python e LangChain.

O projeto é educacional e experimental. Na Aula 1, a integração em Python e LangChain usa operações fictícias para observar a variabilidade das respostas, a reação à falta de dados e o efeito do plano de contas no contexto enviado ao modelo.

## Instalação

No terminal do Dev Container, na raiz do repositório, use o UV para preparar o ambiente virtual do projeto com as versões do arquivo de lock:

```bash
uv sync --locked
```

## Configuração

Crie o arquivo local `.env` a partir de [`.env.example`](.env.example) caso ainda precise configurar o ambiente. Preencha `OPENAI_API_KEY` localmente para a execução manual. Mantenha a credencial fora do versionamento.

O exemplo define `OPENAI_MODEL=gpt-6-luna`, `OPENAI_MAX_TOKENS=300` e `OPENAI_TIMEOUT_SECONDS=30`.

## Testes unitários

```bash
.venv/bin/python -I -B -m pytest
```

Os testes usam simulações para as interações com o modelo e dispensam chamadas à API.

## Experimentos da Aula 1

Com a configuração local preenchida, execute manualmente:

```bash
.venv/bin/python -I -B -m accounting_agent.llm.experiments
```

Uma execução completa faz cinco chamadas reais à API, sem retentativas automáticas. Os resultados registrados e o estado do Gate estão disponíveis em [Experimentos da Aula 1](docs/experimentos.md) e [Gate G01](docs/gates/G01.md).

## Sandbox do Codex

No Dev Container, o Bubblewrap pode falhar ao criar namespaces. Quando essa limitação impedir um comando, a execução fora do sandbox requer aprovação manual pontual. [Diagnóstico do G00.3](docs/gates/G00.3.md)
