# Intelligent Contract submission

**Title:** IntentBoundary — Fail-Closed Semantic Authorization for Agents

**Description:**

IntentBoundary is a reusable GenLayer authorization primitive that determines whether one exact autonomous-agent action remains inside an immutable human mandate. Creators commit natural-language intent plus bounded deterministic and semantic clauses, expiry and execution limits. For each candidate, validators independently fetch every public evidence source, hash-bind its content, evaluate deterministic fields in code, and produce a constrained clause matrix for semantic terms. `AUTHORIZED` requires exact convergence; ambiguity can only produce `RECONSENT_REQUIRED` or `UNRESOLVED`, never expanded permission. Hard violations produce `BLOCKED`. Authorizations bind the mandate hash, canonical action hash, evidence root, executor and expiry, then can be consumed once with replay protection and mandate quotas. Commerce, travel and developer policies demonstrate reuse beyond one domain.
