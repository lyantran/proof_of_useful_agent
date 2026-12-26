# Security

## Scope and current state
Proof of Useful Agent is a local scoring core plus a static browser simulator.
It holds no keys, signs nothing, moves no funds, and makes no network calls.
The Python module uses only the standard library; the frontend is one static
HTML file with no external requests. Treat any future live subnet integration
(set_weights, wallet, chain RPC) as new attack surface that needs its own
review before use with real stake.

## Threat model
| Threat | Mitigation in this code | Residual risk |
|---|---|---|
| Copycat miner resubmits another miner's output | Duplicate output hash inside `duplicate_window` is rejected; paid once | Copies that attach a fingerprint are caught by SimHash distance; copies that hide the fingerprint still need novelty verdicts |
| Miner claims work nobody wanted | Tasks carry a named consumer and a staked utility budget; no task, no score | A consumer colluding with a miner can invent demand; budget staking only helps if the stake is real and slashable, which is not wired up yet |
| Validator rubber-stamps without checking | Minimum reproduced verdicts (`min_reproductions`, default 2); stake-weighted usefulness/novelty | Colluding validators above the threshold can still inflate scores; this relies on the standard Bittensor stake assumption and Yuma-style consensus downstream |
| Receipt history rewritten after the fact | Every receipt hash-chains `prev_hash`; `verify_chain()` detects tampering | The chain proves internal consistency, not anchoring; publish the head hash on-chain or to a public log to prevent a full rewrite |
| Evidence disappears (URI rot) | Receipt stores output hash + evidence URI, so substitution is detectable | Availability is the miner's job; pinning/replication is not implemented |
| Sybil miners splitting one identity | Duplicate detection is output-based, not identity-based, so splitting does not multiply pay for the same work | Distinct low-effort outputs from many identities still need validator judgement |
| Score gaming via speed/cost lies | Latency and cost only modulate utility (bounded factors), usefulness and novelty dominate | Self-reported latency/cost are not independently measured yet |

## Input handling
- Usefulness and novelty outside 0..1 are rejected.
- Unknown tasks, past-deadline receipts, and non-positive budgets are rejected.
- No `eval`, no shell, no deserialization of untrusted objects, no secrets in code.

## Reporting
Open a private security advisory or issue on the project repository with a
minimal reproduction. Please do not test against any live subnet or other
people's stake; reproduce locally with the test suite.
