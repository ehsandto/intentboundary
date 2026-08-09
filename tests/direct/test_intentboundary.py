import hashlib
import json
import pytest


CONTRACT = "contracts/IntentBoundary.py"
URL = "https://evidence.example/offer"


def canonical(value):
    return json.dumps(value, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def action_hash(value):
    return hashlib.sha256(canonical(value).encode()).hexdigest()


def address(value):
    return "0x" + bytes(value).hex()


def clauses(max_amount=50000):
    return json.dumps([
        {"id": "budget", "mode": "DETERMINISTIC", "severity": "HARD",
         "text": "Total must not exceed the limit", "field": "amount_minor",
         "operator": "LTE", "expected": max_amount},
        {"id": "refundable", "mode": "SEMANTIC", "severity": "HARD",
         "text": "The booking must remain refundable until August 15"},
    ])


def create(contract, vm, owner, mandate_id="hotel-trip"):
    vm.sender = owner
    return contract.create_mandate(
        mandate_id,
        "Book a private hotel under EUR 500, refundable until August 15.",
        "travel-v1",
        clauses(),
        2000000000,
        2,
    )


def mock_evaluation(vm, result):
    vm.mock_web(r".*evidence\.example/offer.*", {"status": 200, "body": "Verified offer and cancellation terms"})
    vm.mock_llm(r".*fail-closed authorization verifier.*", json.dumps({
        "clauses": [
            {"id": "action-evidence-binding", "result": "SATISFIED"},
            {"id": "refundable", "result": result},
        ]
    }))


def test_authorized_exact_action_consumes_once(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy(CONTRACT)
    create(contract, direct_vm, direct_alice)
    mock_evaluation(direct_vm, "SATISFIED")
    action = {"type": "HOTEL_BOOKING", "merchant": "Arcadia", "amount_minor": 46000,
              "currency": "EUR", "executor": address(direct_alice)}
    evaluation = contract.evaluate_action("hotel-trip", canonical(action), json.dumps([URL]))
    digest = action_hash(action)
    assert evaluation["decision"] == "AUTHORIZED"
    assert evaluation["action_hash"] == digest
    assert evaluation["evidence_count"] == 1
    assert evaluation["evidence_manifest"][0]["url"] == URL
    assert evaluation["evidence_manifest"][0]["status"] == 200
    assert evaluation["evidence_root"] == hashlib.sha256(
        canonical(evaluation["evidence_manifest"]).encode()
    ).hexdigest()
    assert contract.is_authorized("hotel-trip", digest) is True
    contract.consume_authorization("hotel-trip", digest)
    assert contract.is_authorized("hotel-trip", digest) is False
    with direct_vm.expect_revert("authorization unavailable or consumed"):
        contract.consume_authorization("hotel-trip", digest)


def test_hard_deterministic_violation_blocks(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy(CONTRACT)
    create(contract, direct_vm, direct_alice)
    mock_evaluation(direct_vm, "SATISFIED")
    action = {"type": "HOTEL_BOOKING", "amount_minor": 57700,
              "currency": "EUR", "executor": address(direct_alice)}
    result = contract.evaluate_action("hotel-trip", canonical(action), json.dumps([URL]))
    assert result["decision"] == "BLOCKED"
    assert contract.is_authorized("hotel-trip", action_hash(action)) is False


def test_semantic_ambiguity_requires_reconsent(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy(CONTRACT)
    create(contract, direct_vm, direct_alice)
    mock_evaluation(direct_vm, "AMBIGUOUS")
    action = {"type": "HOTEL_BOOKING", "amount_minor": 46000,
              "currency": "EUR", "executor": address(direct_alice)}
    result = contract.evaluate_action("hotel-trip", canonical(action), json.dumps([URL]))
    assert result["decision"] == "RECONSENT_REQUIRED"


def test_missing_evidence_is_unresolved(direct_vm, direct_deploy, direct_alice):
    contract = direct_deploy(CONTRACT)
    create(contract, direct_vm, direct_alice)
    direct_vm.mock_web(r".*evidence\.example/offer.*", {"status": 503, "body": ""})
    direct_vm.mock_llm(r".*fail-closed authorization verifier.*", json.dumps({
        "clauses": [
            {"id": "action-evidence-binding", "result": "SATISFIED"},
            {"id": "refundable", "result": "SATISFIED"},
        ]
    }))
    action = {"type": "HOTEL_BOOKING", "amount_minor": 46000,
              "currency": "EUR", "executor": address(direct_alice)}
    result = contract.evaluate_action("hotel-trip", canonical(action), json.dumps([URL]))
    assert result["decision"] == "UNRESOLVED"


def test_revoke_is_creator_only(direct_vm, direct_deploy, direct_alice, direct_bob):
    contract = direct_deploy(CONTRACT)
    create(contract, direct_vm, direct_alice)
    direct_vm.sender = direct_bob
    with direct_vm.expect_revert("caller is not creator"):
        contract.revoke_mandate("hotel-trip")
    direct_vm.sender = direct_alice
    contract.revoke_mandate("hotel-trip")
    assert contract.get_mandate("hotel-trip")["status"] == "REVOKED"


def test_action_hash_changes_with_material_field(direct_vm, direct_deploy, direct_alice):
    first = {"amount_minor": 46000, "executor": address(direct_alice)}
    second = {"amount_minor": 46001, "executor": address(direct_alice)}
    assert action_hash(first) != action_hash(second)
