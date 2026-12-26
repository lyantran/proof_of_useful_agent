# Submission checklist: 2026 Bittensor Global Hackathon

Selected track: **Track 2, Tools and Infrastructure**. The deadline was
verified on the official HackQuest page on 25 December 2026: final
submission and roster lock on 19 January 2027 at 11:59 PM UTC+8. Older
listings showing 12 January 2027 predate the extension. Submit early anyway
so a platform problem cannot cost the entry.
Official page: https://www.hackquest.io/hackathons/2026-Bittensor-Global-Hackathon
Repository: https://github.com/lyantran/proof_of_useful_agent
Live demo: https://lyantran.github.io/proof_of_useful_agent/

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
- [x] Register the team/project on HackQuest, Track 2 selected, Checkpoint 2 submitted 24 December 2026
- [ ] Push the latest upgrade to the public GitHub repo and confirm CI is green on GitHub
- [x] Record demo video: `video/proof-of-useful-agent-demo.mp4`, static frames with gentle fades
- [x] Host with GitHub Pages; live demo link above, keep it in the final form
- [x] Submission description drafted in `docs/FINAL_SUBMISSION.md`
- [x] Honest limits stated in `docs/FINAL_SUBMISSION.md`
- [x] Checkpoint 2 submitted 24 December 2026
- [ ] Final submission before 19 January 2027 11:59 PM UTC+8; screenshot confirmation
- [ ] KYC / payout details only if the team wins and organizers request them

## Judging alignment (Tools track, per public listing)
Problem relevance, practical utility, technical execution, originality,
developer experience, interoperability. Our answers: scoring waste is a real
subnet pain; utility is demonstrable in 90 seconds; execution is tested +
CI; originality is consumer staked receipts, exact and near duplicate
paid once, multi subnet shadow epochs and an unsigned set_weights review
payload; DX is
zero-dependency + one-file demo; interoperability is a sidecar that outputs
weights-ready scores without changing the miner protocol.
