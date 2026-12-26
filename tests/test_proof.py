import sys, unittest
sys.path.insert(0, "src")
from proof_of_useful_agent import UsefulAgentSubnet, Task, Receipt, Verdict, sha, demo

NOW = 1_800_000_000

def net_with(receipts):
    net = UsefulAgentSubnet()
    net.open_task(Task("t1", "consumer", "research", sha("p"), 100, NOW + 3600))
    sealed = [net.submit(r) for r in receipts]
    return net, sealed

class ProofTests(unittest.TestCase):
    def test_useful_work_scores_and_emits(self):
        net, (r,) = net_with([Receipt("t1", "mA", sha("out"), "ipfs://x", 1000, 5, NOW)])
        for v in ("v1", "v2"):
            net.judge(Verdict(v, r.receipt_hash, True, 1.0, 1.0, 10))
        scores = net.score_epoch()
        self.assertEqual(scores["mA"].receipts_accepted, 1)
        self.assertGreater(scores["mA"].utility, 50)
        self.assertEqual(net.emissions(1000)["mA"], 1000)

    def test_unreproduced_work_pays_nothing(self):
        net, (r,) = net_with([Receipt("t1", "mA", sha("out"), "ipfs://x", 1000, 5, NOW)])
        net.judge(Verdict("v1", r.receipt_hash, True, 1.0, 1.0, 10))
        self.assertEqual(net.score_epoch()["mA"].utility, 0)

    def test_duplicate_output_paid_once(self):
        net, (r1, r2) = net_with([
            Receipt("t1", "mA", sha("same"), "ipfs://x", 1000, 5, NOW),
            Receipt("t1", "mB", sha("same"), "ipfs://y", 100, 1, NOW + 5),
        ])
        for r in (r1, r2):
            for v in ("v1", "v2"):
                net.judge(Verdict(v, r.receipt_hash, True, 1.0, 1.0, 10))
        scores = net.score_epoch()
        self.assertGreater(scores["mA"].utility, 0)
        self.assertEqual(scores["mB"].utility, 0)

    def test_chain_tamper_detected(self):
        net, (r,) = net_with([Receipt("t1", "mA", sha("out"), "ipfs://x", 1000, 5, NOW)])
        self.assertTrue(net.verify_chain())
        r.output_hash = sha("forged")
        self.assertFalse(net.verify_chain())

    def test_late_and_unknown_rejected(self):
        net, _ = net_with([])
        with self.assertRaises(ValueError):
            net.submit(Receipt("nope", "mA", sha("o"), "u", 1, 1, NOW))
        with self.assertRaises(ValueError):
            net.submit(Receipt("t1", "mA", sha("o"), "u", 1, 1, NOW + 7200))

    def test_demo_runs(self):
        out = demo()
        self.assertTrue(out["chain_valid"])
        self.assertGreater(out["emissions_of_1000"]["minerA"], 0)

class EdgeCaseTests(unittest.TestCase):
    def _scored(self, latency=1000, cost=5, verdicts=(("v1", 1.0, 1.0, 10), ("v2", 1.0, 1.0, 10))):
        net, (r,) = net_with([Receipt("t1", "mA", sha("out"), "ipfs://x", latency, cost, NOW)])
        for v, use, nov, stake in verdicts:
            net.judge(Verdict(v, r.receipt_hash, True, use, nov, stake))
        return net

    def test_stake_weighting_pulls_score_toward_heavy_validator(self):
        heavy_low = self._scored(verdicts=(("v1", 0.0, 1.0, 90), ("v2", 1.0, 1.0, 10)))
        heavy_high = self._scored(verdicts=(("v1", 1.0, 1.0, 90), ("v2", 0.0, 1.0, 10)))
        self.assertLess(heavy_low.score_epoch()["mA"].utility,
                        heavy_high.score_epoch()["mA"].utility)

    def test_faster_and_cheaper_scores_more(self):
        self.assertGreater(self._scored(latency=100).score_epoch()["mA"].utility,
                           self._scored(latency=20000).score_epoch()["mA"].utility)
        self.assertGreater(self._scored(cost=0).score_epoch()["mA"].utility,
                           self._scored(cost=90).score_epoch()["mA"].utility)

    def test_emissions_sum_to_pool_and_zero_when_no_utility(self):
        out = demo()
        self.assertAlmostEqual(sum(out["emissions_of_1000"].values()), 1000, places=4)
        net, (r,) = net_with([Receipt("t1", "mA", sha("o"), "u", 1, 1, NOW)])
        self.assertEqual(net.emissions(500), {"mA": 0.0})

    def test_duplicate_after_window_is_paid_again(self):
        net = UsefulAgentSubnet(duplicate_window=60)
        net.open_task(Task("t1", "c", "research", sha("p"), 100, NOW + 100000))
        r1 = net.submit(Receipt("t1", "mA", sha("same"), "u", 100, 1, NOW))
        r2 = net.submit(Receipt("t1", "mB", sha("same"), "u", 100, 1, NOW + 3600))
        for r in (r1, r2):
            for v in ("v1", "v2"):
                net.judge(Verdict(v, r.receipt_hash, True, 1.0, 1.0, 10))
        scores = net.score_epoch()
        self.assertGreater(scores["mA"].utility, 0)
        self.assertGreater(scores["mB"].utility, 0)

    def test_invalid_inputs_rejected(self):
        net, (r,) = net_with([Receipt("t1", "mA", sha("o"), "u", 1, 1, NOW)])
        with self.assertRaises(ValueError):
            net.judge(Verdict("v1", r.receipt_hash, True, 1.5, 0.5, 10))
        with self.assertRaises(ValueError):
            net.open_task(Task("t2", "c", "k", sha("p"), 0, NOW + 10))

    def test_chain_links_prev_hashes(self):
        net, (r1, r2) = net_with([
            Receipt("t1", "mA", sha("a"), "u", 1, 1, NOW),
            Receipt("t1", "mB", sha("b"), "u", 1, 1, NOW + 1),
        ])
        self.assertEqual(r1.prev_hash, "GENESIS")
        self.assertEqual(r2.prev_hash, r1.receipt_hash)
        self.assertTrue(net.verify_chain())

    def test_score_epoch_is_idempotent(self):
        net = self._scored()
        first = net.score_epoch()["mA"].utility
        self.assertEqual(first, net.score_epoch()["mA"].utility)


class NearDuplicateTests(unittest.TestCase):
    TEXT = ("The subnet validator reproduced the research report and confirmed "
            "the summary matches the source documents for the docs team")

    def test_fingerprint_near_copy_is_close_and_unrelated_is_far(self):
        from proof_of_useful_agent import fingerprint_text, fingerprint_distance
        near = self.TEXT.replace("team", "group")
        far = "Cooking rice needs water heat patience and a tight lid at home"
        self.assertLessEqual(
            fingerprint_distance(fingerprint_text(self.TEXT), fingerprint_text(near)), 6)
        self.assertGreater(
            fingerprint_distance(fingerprint_text(self.TEXT), fingerprint_text(far)), 6)
        self.assertEqual(fingerprint_text("!!!"), "")

    def test_near_duplicate_fingerprint_paid_once(self):
        from proof_of_useful_agent import fingerprint_text
        net, (r1, r2, r3) = net_with([
            Receipt("t1", "mA", sha("original"), "u", 100, 1, NOW,
                    fingerprint=fingerprint_text(self.TEXT)),
            Receipt("t1", "mB", sha("paraphrase"), "u", 50, 1, NOW + 5,
                    fingerprint=fingerprint_text(self.TEXT.replace("team", "group"))),
            Receipt("t1", "mC", sha("other"), "u", 50, 1, NOW + 6,
                    fingerprint=fingerprint_text("Cooking rice needs water and patience")),
        ])
        for r in (r1, r2, r3):
            for v in ("v1", "v2"):
                net.judge(Verdict(v, r.receipt_hash, True, 1.0, 1.0, 10))
        scores = net.score_epoch()
        self.assertGreater(scores["mA"].utility, 0)
        self.assertEqual(scores["mB"].utility, 0)
        self.assertGreater(scores["mC"].utility, 0)
        self.assertTrue(any("near duplicate" in reason for reason in scores["mB"].reasons))

if __name__ == "__main__":
    unittest.main()
