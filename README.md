# IntentBoundary

StudioNet: [contract](https://explorer-studio.genlayer.com/address/0xf938782B39da40BC851de6CDCFd7c40244C755aa) · [deployment transaction](https://explorer-studio.genlayer.com/tx/0xdcbf878c5d170696e0df1fa8dc6e239ae118b4e9bae44dc9a4d836b104d3f82f)

IntentBoundary is a standalone GenLayer semantic-authorization primitive for autonomous agents. It decides whether one exact proposed action remains inside an immutable human mandate, then exposes a replay-safe execution gate.

## Security invariant

**Ambiguity can never expand delegated authority.** `AUTHORIZED` requires the leader and each agreeing validator to independently fetch identical evidence, reproduce the complete normalized clause matrix, and agree exactly. Any ambiguity, missing evidence, hard violation, or authorization-boundary disagreement keeps `is_authorized` closed.

## Hybrid clause engine

- Deterministic clauses evaluate canonical action fields in code with `EQ`, `NEQ`, `LTE`, `GTE`, `IN`, and `NOT_IN`.
- Semantic clauses use independently fetched public HTTPS evidence and a bounded four-value result.
- A mandatory built-in clause requires the evidence to substantiate every material action field, preventing a proposer from passing deterministic checks with fabricated inputs.
- The final decision is mechanically derived as `AUTHORIZED`, `BLOCKED`, `RECONSENT_REQUIRED`, or `UNRESOLVED`.
- The evidence root commits to every URL, HTTP status, and normalized content hash.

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
