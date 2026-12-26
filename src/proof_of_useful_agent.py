"""Proof of Useful Agent: verifiable utility scoring for Bittensor subnets.

Miners submit signed work receipts for real tasks. Validators score only
work that is reproducible, useful to a named consumer, and not duplicated.
Every receipt is hash chained so a subnet can audit why emissions moved.
Pure standard library, runs anywhere Python 3.10+ runs.
"""
from __future__ import annotations

import hashlib
import json
import re
import time
from dataclasses import dataclass, field, asdict


def canonical(obj) -> str:
    return json.dumps(obj, sort_keys=True, separators=(",", ":"), ensure_ascii=True)


def sha(text: str) -> str:
    return hashlib.sha256(text.encode()).hexdigest()


def fingerprint_text(text: str) -> str:
    """64 bit SimHash of normalized word shingles, as 16 hex chars.

    Paraphrases that keep most content words land within a few bits of the
    original, while unrelated work lands far away. Miners may attach this
    fingerprint to a receipt so near copies earn nothing even when the exact
    output hash differs. Empty text returns an empty fingerprint.
    """
    words = re.findall(r"[a-z0-9]+", text.lower())
    if not words:
        return ""
    shingles = [" ".join(words[i:i + 2]) for i in range(max(1, len(words) - 1))]
    votes = [0] * 64
    for shingle in shingles:
        digest = int(hashlib.sha256(shingle.encode()).hexdigest()[:16], 16)
        for bit in range(64):
            votes[bit] += 1 if (digest >> bit) & 1 else -1
    value = 0
    for bit, vote in enumerate(votes):
        if vote > 0:
            value |= 1 << bit
    return f"{value:016x}"


def fingerprint_distance(left: str, right: str) -> int:
    """Hamming distance between two fingerprints. Invalid input is far."""
    try:
        return bin(int(left, 16) ^ int(right, 16)).count("1")
    except (TypeError, ValueError):
        return 64


@dataclass
class Task:
    task_id: str
    consumer: str          # who actually needed the work
    kind: str              # inference, research, code, data, media
    prompt_hash: str
    reward_units: float    # utility budget the consumer stakes
    deadline: int


@dataclass
class Receipt:
    task_id: str
    miner: str
    output_hash: str
    evidence_uri: str
    latency_ms: int
    cost_units: float
    submitted_at: int
    fingerprint: str = ""
    prev_hash: str = ""
    receipt_hash: str = ""

    def seal(self, prev_hash: str) -> "Receipt":
        self.prev_hash = prev_hash
        body = {k: v for k, v in asdict(self).items() if k != "receipt_hash"}
        self.receipt_hash = sha(canonical(body))
        return self


@dataclass
class Verdict:
    validator: str
    receipt_hash: str
    reproduced: bool       # validator reran or spot checked the work
    usefulness: float      # 0..1 judged against the consumer need
    novelty: float         # 0..1, duplicates collapse toward 0
    stake: float           # validator stake weight


@dataclass
class Score:
    miner: str
    utility: float
    receipts_accepted: int
    receipts_rejected: int
    reasons: list = field(default_factory=list)


class UsefulAgentSubnet:
    """Scoring core a subnet validator can embed or run as a sidecar."""

    def __init__(self, min_reproductions: int = 2, duplicate_window: int = 86400,
                 near_duplicate_max_distance: int = 6):
        self.tasks: dict[str, Task] = {}
        self.receipts: list[Receipt] = []
        self.verdicts: dict[str, list[Verdict]] = {}
        self.min_reproductions = min_reproductions
        self.duplicate_window = duplicate_window
        self.near_duplicate_max_distance = near_duplicate_max_distance
        self._seen_outputs: dict[str, int] = {}
        self._seen_fingerprints: list[tuple[str, int]] = []

    def open_task(self, task: Task) -> Task:
        if task.reward_units <= 0:
            raise ValueError("reward_units must be positive")
        self.tasks[task.task_id] = task
        return task

    def submit(self, receipt: Receipt) -> Receipt:
        task = self.tasks.get(receipt.task_id)
        if task is None:
            raise ValueError("unknown task")
        if receipt.submitted_at > task.deadline:
            raise ValueError("task deadline passed")
        prev = self.receipts[-1].receipt_hash if self.receipts else "GENESIS"
        receipt.seal(prev)
        self.receipts.append(receipt)
        return receipt

    def judge(self, verdict: Verdict) -> None:
        if not (0 <= verdict.usefulness <= 1 and 0 <= verdict.novelty <= 1):
            raise ValueError("scores must be within 0..1")
        self.verdicts.setdefault(verdict.receipt_hash, []).append(verdict)

    def verify_chain(self) -> bool:
        prev = "GENESIS"
        for r in self.receipts:
            if r.prev_hash != prev:
                return False
            body = {k: v for k, v in asdict(r).items() if k != "receipt_hash"}
            if sha(canonical(body)) != r.receipt_hash:
                return False
            prev = r.receipt_hash
        return True

    def score_epoch(self) -> dict[str, Score]:
        self._seen_outputs = {}
        self._seen_fingerprints = []
        scores: dict[str, Score] = {}
        for r in self.receipts:
            s = scores.setdefault(r.miner, Score(r.miner, 0.0, 0, 0))
            task = self.tasks[r.task_id]
            verdicts = self.verdicts.get(r.receipt_hash, [])
            reproduced = [v for v in verdicts if v.reproduced]
            if len(reproduced) < self.min_reproductions:
                s.receipts_rejected += 1
                s.reasons.append(f"{r.task_id}: not reproduced by enough validators")
                continue
            first_seen = self._seen_outputs.get(r.output_hash)
            if first_seen is not None and r.submitted_at - first_seen <= self.duplicate_window:
                s.receipts_rejected += 1
                s.reasons.append(f"{r.task_id}: duplicate output, no utility paid twice")
                continue
            if r.fingerprint:
                near = any(
                    r.submitted_at - seen_at <= self.duplicate_window
                    and fingerprint_distance(r.fingerprint, seen_fp)
                    <= self.near_duplicate_max_distance
                    for seen_fp, seen_at in self._seen_fingerprints
                )
                if near:
                    s.receipts_rejected += 1
                    s.reasons.append(
                        f"{r.task_id}: near duplicate fingerprint, no utility paid twice"
                    )
                    continue
            self._seen_outputs[r.output_hash] = r.submitted_at
            if r.fingerprint:
                self._seen_fingerprints.append((r.fingerprint, r.submitted_at))
            total_stake = sum(v.stake for v in reproduced) or 1.0
            usefulness = sum(v.usefulness * v.stake for v in reproduced) / total_stake
            novelty = sum(v.novelty * v.stake for v in reproduced) / total_stake
            speed = 1.0 / (1.0 + r.latency_ms / 10000.0)
            efficiency = task.reward_units / (task.reward_units + max(r.cost_units, 0.0))
            utility = task.reward_units * usefulness * novelty * (0.7 + 0.3 * speed) * efficiency
            s.utility += round(utility, 6)
            s.receipts_accepted += 1
            s.reasons.append(
                f"{r.task_id}: usefulness {usefulness:.2f} novelty {novelty:.2f} "
                f"speed {speed:.2f} efficiency {efficiency:.2f} -> {utility:.4f}"
            )
        return scores

    def emissions(self, pool: float) -> dict[str, float]:
        scores = self.score_epoch()
        total = sum(s.utility for s in scores.values())
        if total <= 0:
            return {m: 0.0 for m in scores}
        return {m: round(pool * s.utility / total, 6) for m, s in scores.items()}


def demo() -> dict:
    now = int(time.time())
    net = UsefulAgentSubnet()
    net.open_task(Task("t1", "docs team", "research", sha("summarize subnet docs"), 100, now + 3600))
    net.open_task(Task("t2", "support bot", "inference", sha("answer ticket batch"), 60, now + 3600))
    r1 = net.submit(Receipt("t1", "minerA", sha("report v1"), "ipfs://report", 4200, 8, now))
    r2 = net.submit(Receipt("t1", "minerB", sha("report v1"), "ipfs://copy", 900, 1, now + 10))
    r3 = net.submit(Receipt("t2", "minerB", sha("answers"), "ipfs://answers", 1500, 3, now + 20))
    for v in ("val1", "val2"):
        net.judge(Verdict(v, r1.receipt_hash, True, 0.92, 0.95, 10))
        net.judge(Verdict(v, r2.receipt_hash, True, 0.9, 0.05, 10))
        net.judge(Verdict(v, r3.receipt_hash, True, 0.85, 0.8, 10))
    return {
        "chain_valid": net.verify_chain(),
        "scores": {m: asdict(s) for m, s in net.score_epoch().items()},
        "emissions_of_1000": net.emissions(1000),
    }


if __name__ == "__main__":
    print(json.dumps(demo(), indent=2))
