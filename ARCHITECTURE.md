# Architecture

```text
human -> immutable mandate + bounded clauses
agent -> canonical action + public evidence URLs
leader -> deterministic checks + evidence fetch + semantic matrix
validators -> independently refetch and recompute
equivalence -> exact convergence required for AUTHORIZED
state -> immutable evaluation + exact-action authorization
executor -> is_authorized -> consume once
```

The frontend or agent owns previews and transaction construction. External sources own raw evidence. IntentBoundary owns the consensus-critical scope decision, immutable proof, and consumption transition.

Mandates, evaluations, and authorizations are deliberately separate. Revoking a mandate closes every unconsumed authorization without rewriting historical evaluations.
