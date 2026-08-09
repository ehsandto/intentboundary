# Security model

- Every outcome is canonical: validators exact-compare the complete normalized record before storage.
- Evidence URL order, HTTP statuses, content hashes, source count and evidence root are mutually bound and independently recomputed.
- Public HTTPS validation rejects obvious loopback and private IPv4 targets.
- Evidence is content-hash bound. Dynamic pages can reduce availability but cannot silently widen authority.
- Action JSON must contain the intended irreversible fields; changing any field changes `action_hash`.
- The bound executor or mandate creator may consume an authorization exactly once.
- Expiry, revocation, and mandate execution quotas are checked again at consumption time.

The contract adjudicates scope; it does not execute purchases, transfers, deployments, or upgrades itself. Consumers must call `is_authorized` and atomically coordinate consumption with their own execution workflow.

No free-form summary is stored or supplied as context to later evaluations. Each assessment depends only on the immutable mandate, exact candidate action and independently fetched evidence.
