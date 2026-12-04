"""Criação e execução de cadeias simples com modelos de linguagem."""

from langchain_core.prompts import ChatPromptTemplate
from langchain_openai import ChatOpenAI

from accounting_agent.config import Settings


def build_chain(system_prompt: str, human_prompt: str, settings: Settings):
    """Monta a cadeia didática de prompt e modelo."""
    prompt = ChatPromptTemplate.from_messages([
        ("system", system_prompt),
        ("human", human_prompt),
    ])
    llm = ChatOpenAI(
        model=settings.model,
        api_key=settings.api_key,
        max_tokens=settings.max_tokens,
        timeout=settings.timeout,
        max_retries=0,
    )
    return prompt | llm


def invoke_chain(system_prompt: str, human_prompt: str, settings: Settings, **values):
    """Invoca a cadeia e propaga falhas para interrupção explícita."""
    try:
        return build_chain(system_prompt, human_prompt, settings).invoke(values)
    except Exception:
        raise RuntimeError("A chamada ao modelo falhou e os experimentos foram interrompidos.") from None
