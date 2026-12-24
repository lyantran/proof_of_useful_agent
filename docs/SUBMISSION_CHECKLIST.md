# Submission checklist — 2026 Bittensor Global Hackathon

Tracks targeted: **Tools and Infrastructure** (primary) and
**Build with Subnets** (secondary framing). Verify every date and requirement
on the official page before submitting; public listings disagreed on whether
the final deadline is 12 Jan or 19 Jan 2027 (UTC+8), with rewards announced
around 19 Jan 2027. Plan to submit by the earlier date.
Official page: https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon

## Done in this repo
- [x] Working prototype: `src/proof_of_useful_agent.py` (stdlib only, Python 3.10+)
- [x] Interactive demo UI: `frontend/index.html` with live testnet read only panel
- [x] Live testnet adapter: `src/bittensor_adapter.py`, snapshot and shadow epoch evidence in `docs/`
- [x] Screenshot/diagram: `docs/demo.svg`
- [x] Tests: `python3 -m unittest discover -s tests -v`
- [x] CI: `.github/workflows/ci.yml` (tests + demo assertions + frontend check)
- [x] README with pitch, quick start, formula, honest limits
- [x] `docs/PITCH.md`, `docs/DEMO_SCRIPT.md` (90-second walkthrough)
- [x] `docs/COMPETITORS.md` (sourced, no invented numbers)
- [x] `SECURITY.md` threat model
- [x] MIT `LICENSE`

## Still needs the team (not done by this repo alone)
- [ ] Register the team/project on HackQuest and pick ONE primary track
- [ ] Push to a public GitHub repo; confirm CI is green on GitHub, add repo link here
- [x] Record demo video: `video/proof-of-useful-agent-demo.mp4`, static frames with gentle fades
- [ ] Host with GitHub Pages after public push and put the live demo link in the submission form
- [ ] Write the submission description: problem, why now, how it plugs into a
      subnet validator (weights), what is real vs simulated
- [ ] State honest limits in the submission (live testnet shadow read, no owned NetUID or signed set_weights yet)
- [ ] Checkpoint submissions if still open (proposal / working prototype)
- [ ] Final submission before the earlier of the listed deadlines; screenshot confirmation
- [ ] KYC / payout details only if the team wins and organizers request them

## Judging alignment (Tools track, per public listing)
Problem relevance, practical utility, technical execution, originality,
developer experience, interoperability. Our answers: scoring waste is a real
subnet pain; utility is demonstrable in 90 seconds; execution is tested +
CI; originality is consumer-staked receipts + duplicate-paid-once; DX is
zero-dependency + one-file demo; interoperability is a sidecar that outputs
weights-ready scores without changing the miner protocol.
