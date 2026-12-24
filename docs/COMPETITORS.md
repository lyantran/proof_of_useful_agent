# Competitors and prior art (honest comparison)

Checked 2026-12-22 against public sources. No invented numbers: where a
figure is not sourced below, we do not claim it.

## 1. How Bittensor subnets score miners today
Each subnet defines its own miner task and its validators score miners by
setting a weight vector. Yuma Consensus then turns the stake-weighted
validator weight matrix into miner incentive and validator dividends, clipping
weights above the level supported by a kappa majority of stake (kappa is
typically 0.5), so a minority cabal cannot inflate a miner on its own
([Bittensor docs: Yuma Consensus](https://www.bittensor.com/docs/internals/consensus),
[Validating](https://www.bittensor.com/docs/guides/validating)).

Strength: battle-tested, stake-secured, subnet-specific.
Gap this project targets: Yuma aggregates *opinions about* miner value; it
does not itself check that a named consumer wanted the work, that the work
was reproduced, or that the same output was not already paid for. Those
checks are left to each subnet's validator code, so quality varies by subnet
and there is no shared, auditable receipt format explaining why emissions
moved.

## 2. "Proof of Useful Work" in Bittensor
"Proof of Useful Work" is Bittensor's general framing: unlike Bitcoin-style
hash guessing, subnet mining contests are meant to produce useful AI outputs.
It is a design philosophy, not a single shipped protocol module a subnet can
import, and it is **not** "subnet 20". As of this check, SN20 is Witness, a
video-understanding subnet where miners submit model weights and validators
run them on private clips; SN20 previously hosted a different project
(GroundLayer), so older SN20 material describes something else
([TaoScale: Witness SN20](https://taoscale.com/blog/subnets/witness-sn20)).
We therefore do not claim to compete with or replace SN20; the comparison is
with the philosophy: PoUW says the work should be useful, this project adds
the missing bookkeeping — consumer-staked tasks, reproduction verdicts,
duplicate detection, and a hash-chained audit trail per epoch.

## 3. Per-subnet bespoke scoring (the real incumbent)
Most subnets hand-roll scoring inside their validator (benchmarks, spot
checks, LLM judges, latency probes). That is flexible and often excellent for
one task type, but it is not portable, not comparable across subnets, and the
reasoning behind a weight update is rarely published in a verifiable form.
Proof of Useful Agent is a sidecar: it does not replace a subnet's task or
its Yuma weights, it produces an auditable utility score a validator can
convert into weights, with reasons attached to every point.

## 4. What we are not
- Not a live subnet, not registered, no NetUID, no TAO emissions.
- Not a replacement for Yuma Consensus or validator stake.
- Not proof against paraphrased copies or colluding validators above the
  reproduction threshold (see SECURITY.md).
- No user, revenue, or adoption numbers are claimed, because there are none yet.

## Positioning in one line
Yuma decides how much consensus a score has; Proof of Useful Agent makes
sure the score was for work somebody needed, somebody reproduced, and nobody
was already paid for — with receipts anyone can audit.
