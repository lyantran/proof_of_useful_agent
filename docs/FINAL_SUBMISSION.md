# Final submission draft

## Problem
Subnet scoring can reward busy looking volume. Yuma Consensus aggregates
validator opinions about miner value. It does not prove that a consumer
wanted the work, that another validator reproduced it, or that the same
output was not already paid for. Each subnet rebuilds that bookkeeping by
hand and the result is hard to audit later.

## Product
Proof of Useful Agent pays only for work that a named consumer requested,
validators reproduced, and nobody else already delivered. A consumer opens
a task with a staked utility budget. A miner submits a hash chained receipt
with evidence, latency and cost. Validators judge usefulness and novelty
with stake weight. Fewer than two reproduced verdicts pays nothing. Exact
copies and fingerprinted near copies earn nothing for duplicated work. The
epoch scorer returns utility with a readable reason for every receipt and
splits the emission pool in proportion to proven utility.

## Why now
Agent subnets need payment rules that survive cheap copied output. This
tool gives subnet owners an auditable utility layer beside Yuma Consensus
without changing the miner protocol. Validators feed verdicts in, read
utility and reasons out, and convert the split into a weight vector.

## What is real
The scoring engine, hash chained receipts, duplicate rejection, near
duplicate fingerprints, interactive demo and test suite are real. The live
adapter reads Bittensor testnet NeuronInfoLite data, decodes SCALE, compares
proposed utility shares with live incentive shares across one or several
subnets, and emits normalized dry run weights plus an unsigned set_weights
review payload. Nothing is signed and no wallet is loaded.

## Honest limits
There is no owned NetUID yet, no registered validator hotkey, no signed
set_weights call and no real TAO emission from this project. Verdict honesty
still relies on validator stake. Near duplicate detection needs miners to
attach output fingerprints. Evidence availability stays with the miner.

## Links
Demo: https://lyantran.github.io/proof_of_useful_agent/
Repository: https://github.com/lyantran/proof_of_useful_agent
Video: video/proof-of-useful-agent-demo.mp4 in the repository
