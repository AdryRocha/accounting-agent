"""Verifica contratos locais e o subconjunto de schema das ferramentas."""

from decimal import Decimal

from pydantic import ValidationError
import pytest

from accounting_agent.tools.contracts import (
    AskClarificationArguments,
    ConsultBalanceArguments,
    ConsultChartArguments,
    FinishArguments,
    RegisterEntryArguments,
    ReverseEntryArguments,
)

CONTRACTS = (
    AskClarificationArguments, ConsultBalanceArguments, ConsultChartArguments,
    FinishArguments, RegisterEntryArguments, ReverseEntryArguments,
)
ENTRY = {
    "debit_code": "4.1.05",
    "credit_code": "1.1.01",
    "amount": "12.30",
    "evidence": "Despesa fictícia",
}


@pytest.mark.parametrize("contract", CONTRACTS)
def test_tool_contract_has_required_documented_fields_and_no_extras(contract):
    schema = contract.model_json_schema(mode="validation")
    assert schema["type"] == "object"
    assert schema["additionalProperties"] is False
    assert set(schema.get("required", [])) == set(schema["properties"])
    assert all(field.get("description") for field in schema["properties"].values())
    with pytest.raises(ValidationError, match="extra_forbidden"):
        contract.model_validate({"approval": True})


def test_registration_keeps_money_as_decimal_and_describes_text_on_the_wire():
    contract = RegisterEntryArguments.model_validate(ENTRY)
    assert isinstance(contract.amount, Decimal)
    assert contract.amount == Decimal("12.30")
    assert RegisterEntryArguments.model_json_schema()["properties"]["amount"]["type"] == "string"


@pytest.mark.parametrize("amount", [12.30, 12, True, "0", "-1", "1.001", "NaN", "Infinity"])
def test_invalid_money_is_rejected(amount):
    with pytest.raises(ValidationError):
        RegisterEntryArguments.model_validate(ENTRY | {"amount": amount})


@pytest.mark.parametrize("contract", [ConsultBalanceArguments, ConsultChartArguments])
def test_read_contract_requires_a_known_account(contract):
    assert contract.model_validate({"account_code": "1.1.01"}).account_code == "1.1.01"
    with pytest.raises(ValidationError):
        contract.model_validate({"account_code": "desconhecida"})


def test_write_contracts_reject_missing_and_model_supplied_authorization():
    with pytest.raises(ValidationError):
        RegisterEntryArguments.model_validate({key: value for key, value in ENTRY.items() if key != "evidence"})
    with pytest.raises(ValidationError):
        RegisterEntryArguments.model_validate(ENTRY | {"credit_code": ENTRY["debit_code"]})
    with pytest.raises(ValidationError):
        ReverseEntryArguments.model_validate({"entry_id": "origem"})
    with pytest.raises(ValidationError):
        ReverseEntryArguments.model_validate({"entry_id": "origem", "reason": "erro fictício", "approved": True})
    with pytest.raises(ValidationError):
        ReverseEntryArguments.model_validate({"entry_id": " ", "reason": "erro fictício"})
    assert ReverseEntryArguments.model_validate({"entry_id": "origem", "reason": "erro fictício"}).entry_id == "origem"
