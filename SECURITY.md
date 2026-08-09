# Security model

- Authorization is fail-closed. Only exact validator convergence may store `AUTHORIZED`.
- Conservative non-authorizing outputs may agree asymmetrically, but can never open the gate.
- Public HTTPS validation rejects obvious loopback and private IPv4 targets.
- Evidence is content-hash bound. Dynamic pages can reduce availability but cannot silently widen authority.
- Action JSON must contain the intended irreversible fields; changing any field changes `action_hash`.
- The bound executor or mandate creator may consume an authorization exactly once.
- Expiry, revocation, and mandate execution quotas are checked again at consumption time.

The contract adjudicates scope; it does not execute purchases, transfers, deployments, or upgrades itself. Consumers must call `is_authorized` and atomically coordinate consumption with their own execution workflow.
