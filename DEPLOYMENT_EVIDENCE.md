# StudioNet deployment and proof evidence

GenLayer currently documents Bradbury as its production-like public testnet and does not list an Intelligent Contract mainnet. This deployment is therefore identified accurately as **StudioNet**, not mainnet.

## Corrected v2 deployment

- Contract: [`0xEd1a16090F2607F9Ca22511EB6b4619DfF88B1EA`](https://explorer-studio.genlayer.com/address/0xEd1a16090F2607F9Ca22511EB6b4619DfF88B1EA)
- [Finalized v2 deployment transaction](https://explorer-studio.genlayer.com/tx/0x91096ef2ec50c1266d1ef68e8eb23cda32328e9b54bb8592df9c15785585a33e)
- Consensus: `MAJORITY_AGREE`
- Verified v2 source SHA-256: `5b0bc938e6c0e0c436501e54d2a84b30574129d5cfba987cc5e6e4a585cda68d`
- Consensus version: `intentboundary-canonical-evidence-v2`
- Verified ABI: 9 public methods

V2 exact-compares the complete stored evaluation for every outcome. Its canonical evidence manifest stores each URL, HTTP status and content hash; validators independently verify manifest order, source count and the recomputed evidence root. No summary is stored or used by later assessments.

### V2 canonical-evidence proof

- [Create corrected v2 mandate](https://explorer-studio.genlayer.com/tx/0xca837621f1fbc658ff36ebfcea0732a95872da62f065052af01e0696146a3308)
- [Evaluate exact major-upgrade action](https://explorer-studio.genlayer.com/tx/0x72aaff4996e9f6b6a9b62be205750ec88bf97bc17f88b3a4e98367a6407ecdf2)

Both finalized with `MAJORITY_AGREE` and two successful validator executions. The stored v2 evaluation contains one canonical source with status `200`, its content hash, `evidence_count: 1`, recomputed evidence root, exact deterministic clause hashes and the consensus version `intentboundary-canonical-evidence-v2`. The stored decision is `BLOCKED` because the proposed major version violates the immutable mandate.

## Superseded v1 deployment

- Contract: [`0xf938782B39da40BC851de6CDCFd7c40244C755aa`](https://explorer-studio.genlayer.com/address/0xf938782B39da40BC851de6CDCFd7c40244C755aa) — do not use for resubmission
- [Finalized deployment transaction](https://explorer-studio.genlayer.com/tx/0xdcbf878c5d170696e0df1fa8dc6e239ae118b4e9bae44dc9a4d836b104d3f82f)
- Consensus: `MAJORITY_AGREE`
- Verified source SHA-256: `5d21e6494ed1e695d9ff7742f7bcfd0ff2202cf85383aa935f57607125d11f15`
- Verified ABI: 9 public methods

## Finalized state and consensus proofs

- [Create minor-upgrade mandate](https://explorer-studio.genlayer.com/tx/0x5fe385350a3b0c1335952d259923a91871a95ad498ce33ef27c128e3af8447e3)
- [Evaluate minor-upgrade candidate](https://explorer-studio.genlayer.com/tx/0x476a66459cd25d8ff2e4d50f2c40645eacc81cbe4c3b12a562a2308043124113)
- [Create no-major-upgrade mandate](https://explorer-studio.genlayer.com/tx/0x330ffe2bc7be024ecbb996798db739da287350be93dfc70b13ae2fe47295e509)
- [Evaluate prohibited major upgrade](https://explorer-studio.genlayer.com/tx/0x384518d2f4e4c3fa572cdf762ac8d313f73b657ab65f7078ed25dcdd4025d13a)
- [Create business-scope mandate](https://explorer-studio.genlayer.com/tx/0x48329db25258ae627024bbf233a9231b46574cdb93afcc258c0508d1fd894710)
- [Evaluate unsupported business-scope claim](https://explorer-studio.genlayer.com/tx/0x5dd2dd5ecfece20352d13838998670a54efb957453a8d61e4007fb6c1cedcb50)

All six transactions finalized with `MAJORITY_AGREE`. The evaluations stored `BLOCKED`, including the nominal minor-upgrade case, because the fetched evidence did not substantiate every material action field. This is valid evidence of deterministic clause enforcement, evidence binding, independent validator execution, immutable storage, and fail-closed non-expansion. It is **not** represented as an `AUTHORIZED` proof.

An authorization/consumption proof should be added only after validators authorize a candidate from a small canonical public evidence document and `consume_authorization` finalizes successfully.
