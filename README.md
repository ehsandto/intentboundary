# IntentBoundary

StudioNet v2: [contract](https://explorer-studio.genlayer.com/address/0xEd1a16090F2607F9Ca22511EB6b4619DfF88B1EA) · [deployment transaction](https://explorer-studio.genlayer.com/tx/0x91096ef2ec50c1266d1ef68e8eb23cda32328e9b54bb8592df9c15785585a33e)

IntentBoundary is a standalone GenLayer semantic-authorization primitive for autonomous agents. It decides whether one exact proposed action remains inside an immutable human mandate, then exposes a replay-safe execution gate.

## Security invariant

**Ambiguity can never expand delegated authority.** Every stored outcome requires the leader and each agreeing validator to independently fetch identical evidence and reproduce the complete normalized record exactly. Any ambiguity, missing evidence, hard violation, or disagreement prevents a conflicting result from being stored.

## Hybrid clause engine

- Deterministic clauses evaluate canonical action fields in code with `EQ`, `NEQ`, `LTE`, `GTE`, `IN`, and `NOT_IN`.
- Semantic clauses use independently fetched public HTTPS evidence and a bounded four-value result.
- A mandatory built-in clause requires the evidence to substantiate every material action field, preventing a proposer from passing deterministic checks with fabricated inputs.
- The final decision is mechanically derived as `AUTHORIZED`, `BLOCKED`, `RECONSENT_REQUIRED`, or `UNRESOLVED`.
- A canonical evidence manifest stores every URL, HTTP status and normalized content hash. Its count and Merkle-style root are recomputed and exact-compared by validators.

## Exact-action authorization

Each authorization binds `mandate_hash`, canonical `action_hash`, evidence root, executor, expiry, and evaluation revision. A one-field change produces a new hash and requires reevaluation. `consume_authorization` is single-use and increments the mandate quota.

## Public API

- `create_mandate`
- `evaluate_action`
- `consume_authorization`
- `revoke_mandate`
- `get_mandate`, `get_evaluation`, `get_authorization`
- `is_authorized`
- `get_model_card`

## Validation

```powershell
genvm-lint check contracts/IntentBoundary.py --json
pytest -q
```

See [ARCHITECTURE.md](ARCHITECTURE.md), [SECURITY.md](SECURITY.md), and [examples](examples/) for reusable policies across commerce, travel, and developer automation.
