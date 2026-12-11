"""Estimativa preventiva e contabilização do consumo por execução."""

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Generic, TypeVar

Reply = TypeVar("Reply", covariant=True)
MILLION = Decimal("1000000")


@dataclass(frozen=True)
class BudgetPolicy:
    """Orçamento em USD e tarifas didáticas por milhão de tokens."""

    limit_usd: Decimal = Decimal("0.01")
    input_usd_per_million: Decimal = Decimal("0.10")
    output_usd_per_million: Decimal = Decimal("0.50")
    model: str = "gpt-6-luna"
    rate_reference: str = "Tarifas de referência fornecidas para a Aula 2"

    def __post_init__(self) -> None:
        for value in (self.limit_usd, self.input_usd_per_million, self.output_usd_per_million):
            if not isinstance(value, Decimal) or not value.is_finite() or value < 0:
                raise ValueError("Orçamento e tarifas devem ser Decimal finitos e não negativos.")
        if not self.model.strip() or not self.rate_reference.strip():
            raise ValueError("Informe o modelo e a referência das tarifas.")

    def estimate_cost(self, input_tokens: int, output_tokens: int) -> Decimal:
        """Aplica as tarifas de referência aos totais em cada direção."""
        return (
            input_tokens * self.input_usd_per_million
            + output_tokens * self.output_usd_per_million
        ) / MILLION


@dataclass(frozen=True)
class PreparedCall(Generic[Reply]):
    """Invocação diferida, com limites baseados nas mensagens já renderizadas."""

    model: str
    estimated_input_tokens: int
    max_output_tokens: int
    invoke: Callable[[], Reply]

    def __post_init__(self) -> None:
        if type(self.estimated_input_tokens) is not int or self.estimated_input_tokens < 1:
            raise ValueError("A estimativa de entrada deve ser um inteiro positivo.")
        if type(self.max_output_tokens) is not int or self.max_output_tokens < 1:
            raise ValueError("O limite de saída deve ser um inteiro positivo.")


@dataclass
class BudgetUsage:
    """Totais observados e última projeção de uma chamada, em memória."""

    policy: BudgetPolicy
    calls: int = field(default=0, init=False)
    input_tokens: int = field(default=0, init=False)
    output_tokens: int = field(default=0, init=False)
    unknown_calls: int = field(default=0, init=False)
    last_estimated_input_tokens: int | None = field(default=None, init=False)
    last_estimated_cost_usd: Decimal | None = field(default=None, init=False)

    @property
    def known_cost_usd(self) -> Decimal:
        """Estima o custo apenas dos tokens observados nas métricas válidas."""
        return self.policy.estimate_cost(self.input_tokens, self.output_tokens)

    @property
    def remaining_usd(self) -> Decimal | None:
        """Devolve o saldo estimado, ou None se parte do consumo for desconhecida."""
        if self.unknown_calls:
            return None
        return max(Decimal(0), self.policy.limit_usd - self.known_cost_usd)

    def permits(self, call: PreparedCall[object]) -> bool:
        """Projeta a chamada sem contabilizá-la como enviada."""
        if call.model != self.policy.model:
            raise ValueError("As tarifas configuradas não correspondem ao modelo da chamada.")
        self.last_estimated_input_tokens = call.estimated_input_tokens
        self.last_estimated_cost_usd = self.policy.estimate_cost(
            call.estimated_input_tokens, call.max_output_tokens,
        )
        remaining = self.remaining_usd
        return remaining is not None and 0 < remaining and self.last_estimated_cost_usd <= remaining

    def observe(self, metadata: Mapping[str, object] | None) -> None:
        """Contabiliza uma tentativa com uso observado ou potencialmente desconhecido."""
        self.calls += 1
        if not isinstance(metadata, Mapping):
            self.unknown_calls += 1
            return
        input_tokens = metadata.get("input_tokens")
        output_tokens = metadata.get("output_tokens")
        total_tokens = metadata.get("total_tokens")
        if (
            type(input_tokens) is not int or input_tokens < 0
            or type(output_tokens) is not int or output_tokens < 0
            or (
                "total_tokens" in metadata
                and (type(total_tokens) is not int or total_tokens != input_tokens + output_tokens)
            )
        ):
            self.unknown_calls += 1
            return
        self.input_tokens += input_tokens
        # O total de saída retornado já inclui o raciocínio quando informado como detalhe.
        self.output_tokens += output_tokens
