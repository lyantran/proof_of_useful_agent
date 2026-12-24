import sys
import unittest

sys.path.insert(0, "src")
from bittensor_adapter import decode_neurons_lite, dry_run_weight_plan, ss58_encode


def compact(value):
    if value < 64:
        return bytes([value << 2])
    if value < 16384:
        return ((value << 2) | 1).to_bytes(2, "little")
    if value < 2**30:
        return ((value << 2) | 2).to_bytes(4, "little")
    raw = value.to_bytes((value.bit_length() + 7) // 8, "little")
    return bytes([((len(raw) - 4) << 2) | 3]) + raw


def neuron(uid, incentive_parts):
    hotkey = bytes([uid + 1]) * 32
    coldkey = bytes([uid + 11]) * 32
    axon = (123).to_bytes(8, "little") + (7).to_bytes(4, "little") + (0).to_bytes(16, "little")
    axon += (8091).to_bytes(2, "little") + bytes([4, 0, 0, 0])
    prometheus = bytes(31)
    stake = compact(1) + coldkey + compact(1_000_000_000)
    tail = b"".join([
        compact(0), compact(42), compact(incentive_parts), compact(1000),
        compact(0), compact(2000), compact(3000), compact(999),
        b"\x01", compact(65535),
    ])
    return b"".join([
        hotkey, coldkey, compact(uid), compact(1), b"\x01",
        axon, prometheus, stake, tail,
    ])


class AdapterTests(unittest.TestCase):
    def test_ss58_known_vector(self):
        # Alice public key with the generic Substrate prefix.
        key = bytes.fromhex("d43593c715fdd31c61141abd04a99fd6822c8558854ccde39a5684e7a56da27d")
        self.assertEqual(ss58_encode(key), "5GrwvaEF5zXb26Fz9rcQpDWS57CtERHpNehXCPcNoHGKutQY")

    def test_decode_neurons_lite(self):
        payload = compact(2) + neuron(0, 32768) + neuron(1, 16384)
        neurons = decode_neurons_lite(payload)
        self.assertEqual([n.uid for n in neurons], [0, 1])
        self.assertAlmostEqual(neurons[0].incentive, 0.5000076, places=6)
        self.assertEqual(neurons[0].axon_port, 8091)
        self.assertTrue(neurons[0].validator_permit)
        self.assertEqual(neurons[1].stake_alpha_raw, 1_000_000_000)

    def test_decode_rejects_trailing_bytes(self):
        with self.assertRaises(ValueError):
            decode_neurons_lite(compact(0) + b"x")

    def test_dry_run_weight_plan(self):
        plan = dry_run_weight_plan({2: 75, 5: 25, 7: 0}, 10)
        self.assertEqual(plan["mode"], "dry_run_no_signing")
        self.assertEqual(plan["uids"], [2, 5])
        self.assertEqual(plan["weights_u16"], [65535, 21845])
        self.assertAlmostEqual(sum(plan["shares"].values()), 1)

    def test_dry_run_rejects_bad_uid_and_negative(self):
        with self.assertRaises(ValueError):
            dry_run_weight_plan({10: 1}, 10)
        with self.assertRaises(ValueError):
            dry_run_weight_plan({1: -1}, 10)


if __name__ == "__main__":
    unittest.main()
