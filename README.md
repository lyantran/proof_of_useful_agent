# Proof of Useful Agent

**Useful work, proven once, paid once.**

**Live demo:** https://lyantran.github.io/proof_of_useful_agent/

**Repository:** https://github.com/lyantran/proof_of_useful_agent

**Demo video:** [video/proof-of-useful-agent-demo.mp4](video/proof-of-useful-agent-demo.mp4)

**Selected track:** Track 2, Tools and Infrastructure, at the 2026
Bittensor Global Hackathon. The official HackQuest page lists the final
submission deadline as 19 January 2027 at 11:59 PM UTC+8:
https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon

Verifiable utility scoring for Bittensor subnets. Miners earn emissions only
for work a named consumer needed, validators reproduced, and nobody else
already delivered. Copies earn nothing, even when they are faster and cheaper.

![Demo epoch: original miner earns 663.88 of 1000, copy earns 0 for the duplicated task](docs/demo.svg)

## The problem
Subnet scoring often rewards volume that looks busy. Yuma Consensus
aggregates validator opinions about miner value, but it does not itself check
that a consumer wanted the work, that anyone reproduced it, or that the same
output was not already paid for. That bookkeeping is left to each subnet,
hand-rolled, and rarely auditable after the fact.

## What this does
1. A **consumer** opens a task with a staked utility budget and a deadline.
2. A **miner** submits a receipt: output hash, evidence URI, latency, cost.
   Receipts are hash-chained (`prev_hash` sealed into each receipt hash).
3. **Validators** reproduce the work and judge usefulness and novelty (0..1),
   weighted by stake. Fewer than 2 reproduced verdicts pays nothing.
4. **Duplicate output** inside the duplicate window is rejected, so the same
   work is never paid twice. A receipt may also carry a SimHash fingerprint
   of its output text, so a near copy with a different exact hash is rejected
   too when its fingerprint lands within the configured distance.
5. `score_epoch()` returns utility with a human-readable reason per receipt;
   `emissions(pool)` splits the epoch pool proportionally, ready to convert
   into subnet weights. `verify_chain()` lets anyone audit history offline.

Utility formula:

```
utility = budget x usefulness x novelty x (0.7 + 0.3 x speed) x efficiency
speed      = 1 / (1 + latency_ms / 10000)
efficiency = budget / (budget + cost)
```

## Quick start
No dependencies. Python 3.10 or newer.

```bash
python3 src/proof_of_useful_agent.py          # demo epoch as JSON
python3 -m unittest discover -s tests -v      # test suite
python3 src/bittensor_adapter.py --netuid 1 --summary
python3 src/bittensor_adapter.py --netuid 1 --shadow-utility '{"0":73.745175,"1":37.336646}'
python3 src/bittensor_adapter.py --netuids 1,9 --shadow-utility-by-netuid '{"1":{"0":73.7},"9":{"1":12.5}}'
open frontend/index.html                       # simulator plus live testnet panel
```

Demo result (real output): Miner A (original research) utility 73.75,
Miner B copy rejected as duplicate, Miner B original second task utility
37.34, emissions of 1000 split **663.88 / 336.12**, `chain_valid: true`.

The frontend mirrors the Python formula in the browser: drag usefulness,
novelty, latency, cost, budget and pool; switch Miner B between copy /
original / copy+original / unreproduced; tamper with a receipt and watch
SHA-256 chain verification fail. Its live panel reads Bittensor testnet
NeuronInfoLite data directly, decodes SCALE in the browser, and fingerprints
the exact payload. No wallet is loaded and nothing is signed.

## Live testnet shadow epoch
`src/bittensor_adapter.py` connects read only to the public Bittensor testnet
endpoint, decodes the live NeuronInfoLite metagraph payload, reports block,
runtime, neuron and validator permit counts, and fingerprints the payload.
It then compares proposed utility shares with live incentive shares and emits
normalized u16 weights in dry run mode, across one subnet or several
subnets at once. Each plan also produces an unsigned `set_weights` review
payload with a SHA-256 payload hash, so a validator can confirm the exact
call before signing it through its own tooling. Nothing here loads a wallet
or signs. Evidence from the current build is in
[docs/live-testnet-snapshot.json](docs/live-testnet-snapshot.json) and
[docs/shadow-epoch-example.json](docs/shadow-epoch-example.json). Full method
and safety boundary: [docs/LIVE_TESTNET.md](docs/LIVE_TESTNET.md).

## How it plugs into a subnet
A scoring sidecar any subnet can adopt without changing its miner protocol:
validators feed verdicts in, read utility + reasons out, and convert the
emissions split into their weight vector. It complements Yuma Consensus
rather than replacing it. See [docs/COMPETITORS.md](docs/COMPETITORS.md) for
an honest comparison with current subnet scoring and Bittensor's Proof of
Useful Work framing, and [SECURITY.md](SECURITY.md) for the threat model.

## Track fit
2026 Bittensor Global Hackathon, **Track 2: Tools and Infrastructure**: a
testing and scoring tool for subnet validators. Checkpoint 2 was submitted
on 24 December 2026. The final submission is due 19 January 2027 at
11:59 PM UTC+8 on the official HackQuest page. Remaining steps:
[docs/SUBMISSION_CHECKLIST.md](docs/SUBMISSION_CHECKLIST.md).
Pitch: [docs/PITCH.md](docs/PITCH.md) · 90-second demo: [docs/DEMO_SCRIPT.md](docs/DEMO_SCRIPT.md)

## Honest limits
Live testnet reading and shadow weights are real. There is not yet an owned
NetUID, registered validator hotkey, signed `set_weights`, or real TAO
emissions from this project. The unsigned payload is a review artifact, not
a signed extrinsic. Verdict honesty still relies on validator stake, which is
the standard Bittensor assumption. Near duplicate detection needs miners to
attach output fingerprints; a copy that hides its fingerprint still needs
novelty verdicts to catch it. Evidence availability is by URI;
pinning is the miner's job. No users or adoption are claimed.

## License
MIT, see [LICENSE](LICENSE).
