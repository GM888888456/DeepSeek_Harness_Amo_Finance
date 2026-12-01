# -*- coding: utf-8 -*-
"""交易幂等层（F005）。纯逻辑，宿主机可跑。"""
from __future__ import annotations
import importlib.util, os, sys, tempfile, unittest

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.dirname(HERE)
if ROOT not in sys.path:
    sys.path.insert(0, ROOT)

spec = importlib.util.spec_from_file_location("amo_fin_idem", os.path.join(ROOT, "idempotency.py"))
idem = importlib.util.module_from_spec(spec)
sys.modules[spec.name] = idem
spec.loader.exec_module(idem)


class ClaimTest(unittest.TestCase):
    def test_first_claim_passes_second_returns_old(self):
        store = {}
        fresh, old = idem.claim(store, "tx-1")
        self.assertTrue(fresh)
        self.assertIsNone(old)
        idem.commit(store, "tx-1", {"ok": True, "balance": 900.0}, now=1000)
        fresh2, old2 = idem.claim(store, "tx-1")
        self.assertFalse(fresh2)
        self.assertEqual(old2, {"ok": True, "balance": 900.0})

    def test_release_allows_retry(self):
        # claim 只读、不写占位；只有 commit 过的才需要 release 撤回（后续步骤失败时）
        store = {}
        idem.commit(store, "tx-2", {"ok": True}, now=1000)
        self.assertFalse(idem.claim(store, "tx-2")[0])
        self.assertTrue(idem.release(store, "tx-2"))
        self.assertTrue(idem.claim(store, "tx-2")[0])
        self.assertFalse(idem.release(store, "never-seen"))

    def test_missing_txn_id_is_not_deduplicated(self):
        store = {}
        self.assertEqual(idem.claim(store, "")[0], True)
        self.assertEqual(idem.claim(store, "   ")[0], True)

    def test_prune_drops_expired_and_caps_size(self):
        store = {"old": {"at": 0, "result": {}}, "new": {"at": 10 ** 9, "result": {}}}
        kept = idem.prune(store, now=10 ** 9 + 100)
        self.assertNotIn("old", kept)
        self.assertIn("new", kept)
        many = {"t%d" % i: {"at": i, "result": {}} for i in range(10)}
        self.assertEqual(len(idem.prune(many, now=100, ttl_days=10000, max_items=3)), 3)

    def test_roundtrip_on_disk(self):
        with tempfile.TemporaryDirectory() as tmp:
            book = os.path.join(tmp, "book.json")
            store = idem.load_for(book)
            idem.commit(store, "tx-3", {"ok": True}, now=1000)
            self.assertTrue(idem.save_for(book, store))
            again = idem.load_for(book)
            self.assertFalse(idem.claim(again, "tx-3")[0])


if __name__ == "__main__":
    unittest.main(verbosity=2)
