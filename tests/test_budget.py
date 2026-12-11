"""Contabilização e precedência do orçamento sobre ações do agente."""

from decimal import Decimal
import json

from langchain_core.messages import AIMessage
from pydantic import ValidationError
import pytest

from accounting_agent.agents.loop import AgentLoop, RecoverableDecisionError
from accounting_agent.agents.state import AgentState, ApprovalMode, LoopPolicy, StopReason
from accounting_agent.llm.budget import BudgetPolicy, BudgetUsage, PreparedCall
from accounting_agent.llm.structured import ModelReply, StructuredResult
from accounting_agent.schemas import AgentDecision
from accounting_agent.tools import accounting

DEBIT, CREDIT = "4.1.01", "1.1.02"
OBJECTIVE = "Compra fictícia de toner com pagamento em dinheiro."
USAGE = {"input_tokens": 100, "output_tokens": 10, "total_tokens": 110}
CALL_COST = Decimal("0.000015")


def action(name, **arguments):
    return {"decision": {"action": name, "arguments": arguments}}


LOOKUP_DEBIT = action("lookup_account", account_code=DEBIT)
LOOKUP_CREDIT = action("lookup_account", account_code=CREDIT)
PROPOSE = action(
    "propose_entry", debit_code=DEBIT, credit_code=CREDIT,
    amount="12.30", evidence="toner",
)
FINALIZE = action("finalize")


def new_state():
    return AgentState(OBJECTIVE, accounting.OperationFacts(DEBIT, CREDIT, Decimal("12.30")))


def metered(*replies, budget=Decimal("0.01"), policy=None, estimate=100):
    pending = iter(replies)
    invoked = []
    parsed = []

    def prepare(context):
        def invoke():
            invoked.append(context.iteration)
            reply = next(pending)
            if isinstance(reply, Exception):
                raise reply
            payload, usage = reply
            # Conserva a entrada inválida na fronteira testada, sem coerção da fixture.
            raw = AIMessage(content=json.dumps(payload)).model_copy(update={"usage_metadata": usage})

            def parse():
                parsed.append(context.iteration)
                try:
                    return StructuredResult(raw, AgentDecision.model_validate(payload))
                except ValidationError:
                    return StructuredResult(raw, None, "Resposta inválida.")

            return ModelReply(raw, parse)

        return PreparedCall("gpt-6-luna", estimate, 10, invoke)

    loop = AgentLoop(
        prepare_decision=prepare, budget=BudgetPolicy(limit_usd=budget), policy=policy,
    )
    return loop, invoked, parsed


def test_exact_decimal_cost_and_reference():
    policy = BudgetPolicy()
    assert policy.estimate_cost(234, 685) == Decimal("0.0003659")
    assert policy.estimate_cost(100, 10) == CALL_COST
    assert policy.rate_reference and policy.model == "gpt-6-luna"


@pytest.mark.parametrize("value", [0.01, Decimal("-0.1"), Decimal("NaN"), Decimal("Infinity")])
def test_rejects_invalid_financial_configuration(value):
    with pytest.raises(ValueError):
        BudgetPolicy(limit_usd=value)


def test_sufficient_budget_accumulates_observed_usage_in_multiple_iterations():
    replies = [(payload, USAGE) for payload in (LOOKUP_DEBIT, LOOKUP_CREDIT, PROPOSE, FINALIZE)]
    loop, invoked, parsed = metered(*replies)
    state = loop.run(new_state())
    usage = state.budget_usage

    assert state.stop_reason == StopReason.COMPLETED
    assert state.registered_entry is not None
    assert usage.calls == len(invoked) == len(parsed) == 4
    assert (usage.input_tokens, usage.output_tokens) == (400, 40)
    assert usage.known_cost_usd == Decimal("0.000060")
    assert usage.remaining_usd == Decimal("0.009940")


def test_exact_budget_stops_before_action_and_precedes_iteration_limit():
    loop, invoked, parsed = metered(
        (LOOKUP_DEBIT, USAGE), budget=CALL_COST, policy=LoopPolicy(max_iterations=1),
    )
    state = loop.run(new_state())

    assert state.stop_reason == StopReason.BUDGET_LIMIT
    assert state.budget_usage.remaining_usd == 0
    assert state.budget_usage.calls == len(invoked) == 1
    assert parsed == []
    assert not state.consulted_accounts


def test_preventive_block_does_not_invoke_or_count_an_iteration():
    loop, invoked, parsed = metered(budget=CALL_COST - Decimal("0.000001"))
    state = loop.run(new_state())

    assert state.stop_reason == StopReason.BUDGET_LIMIT
    assert state.budget_usage.calls == state.iterations == len(invoked) == len(parsed) == 0
    assert state.budget_usage.last_estimated_cost_usd == CALL_COST
    assert state.registered_entry is None


def test_actual_usage_above_estimate_stops_before_applying_action():
    high_usage = {"input_tokens": 1000, "output_tokens": 20, "total_tokens": 1020}
    loop, invoked, parsed = metered((LOOKUP_DEBIT, high_usage), budget=CALL_COST * 2)
    state = loop.run(new_state())

    assert state.stop_reason == StopReason.BUDGET_LIMIT
    assert state.budget_usage.known_cost_usd == Decimal("0.00011")
    assert state.budget_usage.calls == len(invoked) == 1
    assert parsed == []
    assert not state.consulted_accounts


def test_structurally_invalid_response_still_counts():
    loop, invoked, parsed = metered(
        (action("invalid"), USAGE), (LOOKUP_DEBIT, USAGE), policy=LoopPolicy(max_iterations=2),
    )
    state = loop.run(new_state())

    assert state.history[0].error
    assert state.budget_usage.calls == len(invoked) == len(parsed) == 2
    assert state.budget_usage.known_cost_usd == CALL_COST * 2
    assert state.stop_reason == StopReason.ITERATION_LIMIT


@pytest.mark.parametrize("metadata", [
    None,
    {"input_tokens": -1, "output_tokens": 5, "total_tokens": 4},
    {"input_tokens": True, "output_tokens": 5, "total_tokens": 6},
    {"input_tokens": 4, "output_tokens": 5, "total_tokens": 50},
])
def test_unknown_consumption_preserves_prior_observed_usage(metadata):
    loop, invoked, parsed = metered((LOOKUP_DEBIT, USAGE), (LOOKUP_CREDIT, metadata))
    state = loop.run(new_state())
    usage = state.budget_usage

    assert state.stop_reason == StopReason.UNKNOWN_USAGE
    assert usage.calls == len(invoked) == 2
    assert parsed == [1]
    assert usage.unknown_calls == 1
    assert usage.known_cost_usd == CALL_COST
    assert usage.remaining_usd is None
    assert set(state.consulted_accounts) == {DEBIT}


@pytest.mark.parametrize("metadata", [
    {},
    {"input_tokens": "100", "output_tokens": 10},
    {"input_tokens": 100, "output_tokens": -1},
])
def test_usage_rejects_invalid_counter_types_and_values(metadata):
    usage = BudgetUsage(BudgetPolicy())
    usage.observe(metadata)

    assert usage.unknown_calls == usage.calls == 1
    assert usage.remaining_usd is None


def test_reasoning_is_not_counted_twice():
    usage = BudgetUsage(BudgetPolicy())
    usage.observe({**USAGE, "output_token_details": {"reasoning": 8}})

    assert usage.output_tokens == 10
    assert usage.known_cost_usd == CALL_COST


def test_local_preparation_failure_does_not_count_an_unsent_call():
    attempts = []

    def prepare(context):
        attempts.append(context.iteration)
        raise RecoverableDecisionError("Falha local fictícia.")

    loop = AgentLoop(prepare_decision=prepare)
    state = loop.run(new_state())

    assert attempts == [1, 2]
    assert state.stop_reason == StopReason.REPEATED_ERRORS
    assert state.budget_usage.calls == state.budget_usage.unknown_calls == 0
    assert state.budget_usage.remaining_usd == Decimal("0.01")


def test_model_tariff_mismatch_stops_before_send():
    invoked = []

    def prepare(_):
        return PreparedCall("outro-modelo", 100, 10, lambda: invoked.append(True))

    state = AgentLoop(prepare_decision=prepare).run(new_state())

    assert state.stop_reason == StopReason.FATAL_ERROR
    assert "antes do envio" in state.history[0].observation
    assert state.budget_usage.calls == state.budget_usage.unknown_calls == 0
    assert invoked == []


def test_transport_failure_suspends_budget_without_automatic_retry():
    loop, invoked, parsed = metered(TimeoutError("timeout fictício"), (LOOKUP_DEBIT, USAGE))
    state = loop.run(new_state())

    assert state.stop_reason == StopReason.UNKNOWN_USAGE
    assert state.budget_usage.calls == state.budget_usage.unknown_calls == len(invoked) == 1
    assert parsed == []
    assert state.budget_usage.remaining_usd is None
    assert state.registered_entry is None


@pytest.mark.parametrize("supervised", [False, True])
def test_financial_stop_preserves_existing_registration_and_blocks_new_actions(monkeypatch, supervised):
    original = accounting.register_entry
    records = []

    def register(proposal, existing):
        records.append(proposal)
        return original(proposal, existing)

    monkeypatch.setattr(accounting, "register_entry", register)
    policy = LoopPolicy(approval_mode=ApprovalMode.SUPERVISED if supervised else ApprovalMode.DIDACTIC)
    # Três chamadas cabem. A pequena sobra não permite solicitar finalização.
    loop, invoked, parsed = metered(
        (LOOKUP_DEBIT, USAGE), (LOOKUP_CREDIT, USAGE), (PROPOSE, USAGE),
        policy=policy, budget=CALL_COST * 3 + Decimal("0.000001"),
    )
    state = loop.run(new_state())
    if supervised:
        assert state.stop_reason == StopReason.AWAITING_APPROVAL
        request_id = state.pending_approval.request_id
        assert records == []
        assert loop.resolve_approval(state, request_id, approved=True)
        loop.run(state)
        assert not loop.resolve_approval(state, request_id, approved=True)

    assert state.stop_reason == StopReason.BUDGET_LIMIT
    assert records == [state.registered_entry]
    assert state.budget_usage.calls == len(invoked) == len(parsed) == 3
    assert state.pending_approval is None


def test_post_call_budget_stop_does_not_make_proposal_approvable():
    loop, invoked, parsed = metered(
        (LOOKUP_DEBIT, USAGE), (LOOKUP_CREDIT, USAGE), (PROPOSE, USAGE),
        policy=LoopPolicy(approval_mode=ApprovalMode.SUPERVISED), budget=CALL_COST * 3,
    )
    state = loop.run(new_state())

    assert state.stop_reason == StopReason.BUDGET_LIMIT
    assert state.proposal is state.pending_approval is state.registered_entry is None
    assert not loop.resolve_approval(state, "solicitação-fictícia", approved=True)
    assert state.budget_usage.calls == len(invoked) == 3
    assert parsed == [1, 2]
