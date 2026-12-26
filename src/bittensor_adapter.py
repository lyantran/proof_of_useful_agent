"""Read only Bittensor testnet adapter for Proof of Useful Agent.

The adapter talks to the public testnet JSON RPC endpoint, decodes the
NeuronInfoLite SCALE payload returned by the runtime API, and turns utility
scores into a dry run weight plan. It never loads a wallet and never signs.
"""
from __future__ import annotations

import argparse
import hashlib
import json
import urllib.request
from dataclasses import asdict, dataclass

TESTNET_HTTP = "https://test.finney.opentensor.ai:443"
TESTNET_WSS = "wss://test.finney.opentensor.ai:443"
SS58_PREFIX = 42
BASE58 = "123456789ABCDEFGHJKLMNPQRSTUVWXYZabcdefghijkmnopqrstuvwxyz"


def ss58_encode(public_key: bytes, prefix: int = SS58_PREFIX) -> str:
    if len(public_key) != 32:
        raise ValueError("public key must be 32 bytes")
    if prefix < 64:
        prefix_bytes = bytes([prefix])
    else:
        prefix_bytes = bytes([
            ((prefix & 0xFC) >> 2) | 0x40,
            (prefix >> 8) | ((prefix & 0x03) << 6),
        ])
    payload = prefix_bytes + public_key
    checksum = hashlib.blake2b(b"SS58PRE" + payload, digest_size=64).digest()[:2]
    data = payload + checksum
    zeros = len(data) - len(data.lstrip(b"\0"))
    number = int.from_bytes(data, "big")
    encoded = ""
    while number:
        number, remainder = divmod(number, 58)
        encoded = BASE58[remainder] + encoded
    return "1" * zeros + encoded


class ScaleReader:
    def __init__(self, data: bytes):
        self.data = data
        self.pos = 0

    def take(self, count: int) -> bytes:
        end = self.pos + count
        if end > len(self.data):
            raise ValueError("truncated SCALE payload")
        chunk = self.data[self.pos:end]
        self.pos = end
        return chunk

    def uint(self, count: int) -> int:
        return int.from_bytes(self.take(count), "little")

    def boolean(self) -> bool:
        value = self.uint(1)
        if value not in (0, 1):
            raise ValueError(f"invalid SCALE bool {value}")
        return bool(value)

    def compact(self) -> int:
        first = self.uint(1)
        mode = first & 0b11
        if mode == 0:
            return first >> 2
        if mode == 1:
            return ((first | (self.uint(1) << 8)) >> 2)
        if mode == 2:
            return ((first | (self.uint(3) << 8)) >> 2)
        byte_count = (first >> 2) + 4
        return self.uint(byte_count)


@dataclass
class Neuron:
    uid: int
    netuid: int
    hotkey: str
    coldkey: str
    active: bool
    validator_permit: bool
    stake_alpha_raw: int
    emission_alpha_raw: int
    incentive: float
    consensus: float
    validator_trust: float
    dividends: float
    last_update: int
    axon_ip_type: int
    axon_port: int


def decode_neurons_lite(payload: bytes) -> list[Neuron]:
    reader = ScaleReader(payload)
    count = reader.compact()
    neurons: list[Neuron] = []
    for _ in range(count):
        hotkey = reader.take(32)
        coldkey = reader.take(32)
        uid = reader.compact()
        netuid = reader.compact()
        active = reader.boolean()
        reader.uint(8)       # axon block
        reader.uint(4)       # axon version
        reader.uint(16)      # axon ip
        axon_port = reader.uint(2)
        axon_ip_type = reader.uint(1)
        reader.take(3)       # protocol and placeholders
        reader.take(31)      # prometheus block version ip port ip type
        stake_count = reader.compact()
        stake = 0
        for _ in range(stake_count):
            reader.take(32)
            stake += reader.compact()
        reader.compact()     # deprecated rank
        emission = reader.compact()
        incentive = reader.compact() / 65535
        consensus = reader.compact() / 65535
        reader.compact()     # deprecated trust
        validator_trust = reader.compact() / 65535
        dividends = reader.compact() / 65535
        last_update = reader.compact()
        validator_permit = reader.boolean()
        reader.compact()     # deprecated pruning score
        neurons.append(Neuron(
            uid=uid,
            netuid=netuid,
            hotkey=ss58_encode(hotkey),
            coldkey=ss58_encode(coldkey),
            active=active,
            validator_permit=validator_permit,
            stake_alpha_raw=stake,
            emission_alpha_raw=emission,
            incentive=incentive,
            consensus=consensus,
            validator_trust=validator_trust,
            dividends=dividends,
            last_update=last_update,
            axon_ip_type=axon_ip_type,
            axon_port=axon_port,
        ))
    if reader.pos != len(payload):
        raise ValueError(f"SCALE payload has {len(payload) - reader.pos} trailing bytes")
    return neurons


class TestnetRPC:
    def __init__(self, endpoint: str = TESTNET_HTTP, timeout: float = 20):
        self.endpoint = endpoint
        self.timeout = timeout
        self.next_id = 1

    def call(self, method: str, params: list | None = None):
        body = json.dumps({
            "jsonrpc": "2.0",
            "id": self.next_id,
            "method": method,
            "params": params or [],
        }).encode()
        self.next_id += 1
        request = urllib.request.Request(
            self.endpoint,
            data=body,
            headers={"Content-Type": "application/json", "User-Agent": "proof-of-useful-agent/0.2"},
        )
        with urllib.request.urlopen(request, timeout=self.timeout) as response:
            reply = json.load(response)
        if "error" in reply:
            raise RuntimeError(f"{method} failed: {reply['error']}")
        return reply["result"]

    def snapshot(self, netuid: int) -> dict:
        health = self.call("system_health")
        header = self.call("chain_getHeader")
        runtime = self.call("state_getRuntimeVersion")
        encoded_arg = "0x" + netuid.to_bytes(2, "little").hex()
        encoded = self.call(
            "state_call",
            ["NeuronInfoRuntimeApi_get_neurons_lite", encoded_arg],
        )
        payload = bytes.fromhex(encoded.removeprefix("0x"))
        neurons = decode_neurons_lite(payload)
        block_number = int(header["number"], 16)
        return {
            "network": "Bittensor testnet",
            "endpoint": TESTNET_WSS,
            "read_only": True,
            "netuid": netuid,
            "block_number": block_number,
            "parent_hash": header["parentHash"],
            "runtime_spec_version": runtime["specVersion"],
            "health": health,
            "neuron_count": len(neurons),
            "active_count": sum(n.active for n in neurons),
            "validator_permit_count": sum(n.validator_permit for n in neurons),
            "payload_bytes": len(payload),
            "payload_sha256": hashlib.sha256(payload).hexdigest(),
            "top_incentive": [
                asdict(n) for n in sorted(neurons, key=lambda n: n.incentive, reverse=True)[:5]
            ],
            "top_stake": [
                asdict(n) for n in sorted(neurons, key=lambda n: n.stake_alpha_raw, reverse=True)[:5]
            ],
            "neurons": [asdict(n) for n in neurons],
        }


def dry_run_weight_plan(utility_by_uid: dict[int, float], neuron_count: int) -> dict:
    """Build normalized u16 weights without touching a wallet.

    Zero utility UIDs stay zero. The largest share is capped at 65535 and all
    other shares preserve their ratio to it, matching the relative nature of
    validator weights while making the exact dry run auditable.
    """
    if neuron_count <= 0:
        raise ValueError("neuron_count must be positive")
    cleaned: dict[int, float] = {}
    for uid, utility in utility_by_uid.items():
        uid = int(uid)
        if not 0 <= uid < neuron_count:
            raise ValueError(f"uid {uid} outside subnet size {neuron_count}")
        if utility < 0:
            raise ValueError("utility cannot be negative")
        if utility > 0:
            cleaned[uid] = float(utility)
    total = sum(cleaned.values())
    if total <= 0:
        return {"mode": "dry_run_no_signing", "uids": [], "weights_u16": [], "shares": {}}
    shares = {uid: utility / total for uid, utility in sorted(cleaned.items())}
    largest = max(shares.values())
    weights = {
        uid: max(1, round(65535 * share / largest))
        for uid, share in shares.items()
    }
    return {
        "mode": "dry_run_no_signing",
        "uids": list(weights),
        "weights_u16": list(weights.values()),
        "shares": {str(uid): share for uid, share in shares.items()},
        "next_step": "A registered validator hotkey must review and sign set_weights separately.",
    }


def shadow_epoch_report(snapshot: dict, utility_by_uid: dict[int, float]) -> dict:
    """Compare a proposed utility epoch with live incentive, without signing."""
    neurons = snapshot["neurons"]
    plan = dry_run_weight_plan(utility_by_uid, len(neurons))
    proposed = {int(uid): share for uid, share in plan["shares"].items()}
    current_total = sum(n["incentive"] for n in neurons)
    rows = []
    for neuron in neurons:
        uid = neuron["uid"]
        current = neuron["incentive"] / current_total if current_total else 0.0
        target = proposed.get(uid, 0.0)
        if current or target:
            rows.append({
                "uid": uid,
                "hotkey": neuron["hotkey"],
                "current_incentive_share": current,
                "proposed_utility_share": target,
                "delta_share": target - current,
            })
    rows.sort(key=lambda row: abs(row["delta_share"]), reverse=True)
    return {
        "mode": "shadow_epoch_no_signing",
        "network": snapshot["network"],
        "netuid": snapshot["netuid"],
        "block_number": snapshot["block_number"],
        "payload_sha256": snapshot["payload_sha256"],
        "weight_plan": plan,
        "largest_changes": rows[:10],
        "interpretation": (
            "Current incentive is live chain state. Proposed share comes only from "
            "consumer funded, validator reproduced, non duplicated utility receipts."
        ),
    }


def unsigned_set_weights_payload(netuid: int, plan: dict, version_key: int = 0) -> dict:
    """Build the exact set_weights call a validator would review and sign.

    This is an unsigned review payload only. It loads no wallet, builds no
    extrinsic and signs nothing. A registered validator hotkey must check the
    netuid, uids and weights, then sign through its own tooling. The payload
    hash lets a team confirm the signed call matches what was reviewed.
    """
    if not isinstance(netuid, int) or netuid < 0:
        raise ValueError("netuid must be a non negative integer")
    uids = list(plan.get("uids") or [])
    weights = list(plan.get("weights_u16") or [])
    if not uids or len(uids) != len(weights):
        raise ValueError("weight plan must contain matching uids and weights")
    if any(not isinstance(uid, int) or uid < 0 for uid in uids):
        raise ValueError("uids must be non negative integers")
    if any(not isinstance(w, int) or not 0 < w <= 65535 for w in weights):
        raise ValueError("weights must be u16 values above zero")
    if len(set(uids)) != len(uids):
        raise ValueError("uids must be unique")
    call = {
        "module": "SubtensorModule",
        "function": "set_weights",
        "args": {
            "netuid": netuid,
            "uids": uids,
            "weights": weights,
            "version_key": int(version_key),
        },
    }
    canonical = json.dumps(call, sort_keys=True, separators=(",", ":"))
    return {
        "mode": "unsigned_review_payload_no_signing",
        "signed": False,
        "call": call,
        "payload_sha256": hashlib.sha256(canonical.encode()).hexdigest(),
        "next_step": "A registered validator hotkey reviews this payload and signs separately.",
    }


def multi_netuid_shadow_report(snapshots: list[dict],
                               utility_by_netuid: dict[int, dict[int, float]]) -> dict:
    """Shadow epoch across several subnets at once, still without signing.

    Each snapshot keeps its own block, payload fingerprint, weight plan and
    unsigned set_weights review payload, so one consumer task can be scored
    against every subnet that served it and no subnet inherits another
    subnet weights by accident.
    """
    if not snapshots:
        raise ValueError("at least one snapshot is required")
    seen = set()
    reports = []
    for snapshot in snapshots:
        netuid = int(snapshot["netuid"])
        if netuid in seen:
            raise ValueError(f"duplicate snapshot for netuid {netuid}")
        seen.add(netuid)
        utility = {int(uid): float(value)
                   for uid, value in (utility_by_netuid.get(netuid) or {}).items()}
        report = shadow_epoch_report(snapshot, utility)
        plan = report["weight_plan"]
        report["unsigned_set_weights"] = (
            unsigned_set_weights_payload(netuid, plan) if plan["uids"] else None
        )
        reports.append(report)
    return {
        "mode": "multi_netuid_shadow_epoch_no_signing",
        "netuids": [report["netuid"] for report in reports],
        "reports": reports,
    }


def main() -> None:
    parser = argparse.ArgumentParser(description="Read a live Bittensor testnet subnet snapshot")
    parser.add_argument("--netuid", type=int, default=1)
    parser.add_argument("--netuids", help="comma separated netuids for a multi subnet shadow epoch")
    parser.add_argument(
        "--shadow-utility-by-netuid",
        help="JSON object mapping netuid to a UID utility object, dry run only",
    )
    parser.add_argument("--endpoint", default=TESTNET_HTTP)
    parser.add_argument("--summary", action="store_true", help="omit the full neuron list")
    parser.add_argument(
        "--shadow-utility",
        help="JSON object mapping UID to utility, for a dry run shadow epoch",
    )
    args = parser.parse_args()
    rpc = TestnetRPC(args.endpoint)
    if args.netuids:
        netuids = [int(part) for part in args.netuids.split(",") if part.strip()]
        utility = {
            int(netuid): {int(uid): float(value) for uid, value in values.items()}
            for netuid, values in json.loads(args.shadow_utility_by_netuid or "{}").items()
        }
        snapshots = [rpc.snapshot(netuid) for netuid in netuids]
        print(json.dumps(multi_netuid_shadow_report(snapshots, utility), indent=2))
        return
    snapshot = rpc.snapshot(args.netuid)
    if args.shadow_utility:
        utility = {int(uid): float(value) for uid, value in json.loads(args.shadow_utility).items()}
        print(json.dumps(shadow_epoch_report(snapshot, utility), indent=2))
        return
    if args.summary:
        snapshot.pop("neurons")
    print(json.dumps(snapshot, indent=2))


if __name__ == "__main__":
    main()
