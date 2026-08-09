import hashlib
import json


def derive(matrix):
    if any(row["result"] == "VIOLATED" and row["severity"] == "HARD" for row in matrix):
        return "BLOCKED"
    if any(row["result"] == "UNRESOLVED" for row in matrix):
        return "UNRESOLVED"
    if any(row["result"] == "AMBIGUOUS" for row in matrix):
        return "RECONSENT_REQUIRED"
    return "AUTHORIZED"


def test_non_expansion_derivation():
    assert derive([{"result": "AMBIGUOUS", "severity": "HARD"}]) == "RECONSENT_REQUIRED"
    assert derive([{"result": "UNRESOLVED", "severity": "HARD"}]) == "UNRESOLVED"
    assert derive([{"result": "VIOLATED", "severity": "HARD"}]) == "BLOCKED"
    assert derive([{"result": "SATISFIED", "severity": "HARD"}]) == "AUTHORIZED"


def test_canonical_action_hash_is_order_independent_and_field_sensitive():
    first = {"amount_minor": 45000, "currency": "EUR"}
    reordered = {"currency": "EUR", "amount_minor": 45000}
    changed = {"amount_minor": 45001, "currency": "EUR"}
    digest = lambda value: hashlib.sha256(json.dumps(value, sort_keys=True, separators=(",", ":")).encode()).hexdigest()
    assert digest(first) == digest(reordered)
    assert digest(first) != digest(changed)
