"""Behavioral checks used by the generated pre-commit rules. Run from the repository root."""
import re
import sqlite3
import sys
import tempfile
import unittest
from concurrent.futures import ThreadPoolExecutor
from datetime import date
from pathlib import Path
from threading import Barrier, BrokenBarrierError
from unittest.mock import patch

sys.path.insert(0, str(Path.cwd()))
from app.core.rules import r1_owner, r2_address, r3_senior, r6_broker, r8_guarantee
from app.core.rules.models import (Address, BrokerLookup, BrokerOnContract, BuildingLedger,
                                   CheckInput, Contract, Owner, Registry)
from app.core.rules.result import Status


def addresses(left, right):
    return r2_address.check(CheckInput(contract=Contract(address=left), registry=Registry(address=right),
                                       ledger=BuildingLedger(address=right)))


def broker(state, found_name="가상중개", contract_name="가상중개"):
    return r6_broker.check(CheckInput(contract=Contract(broker=BrokerOnContract("TEST", contract_name)),
                                      broker_lookup=BrokerLookup(True, found_name, status=state)))


class Lessons(unittest.TestCase):
    def test_01(self):
        self.assertEqual(addresses(Address(road="경기도 성남시 새빛로 12"), Address(road="성남시 새빛로 12")).status, Status.OK)
        self.assertEqual(addresses(Address(road="가상새빛로 12"), Address(road="새빛로 12")).status, Status.CHECK)

    def test_02(self):
        road = Address(road="새빛로 12", ho="101호")
        self.assertEqual(addresses(road, road).status, Status.OK)
        mixed = addresses(road, Address(lot="가상동 33", ho="101호"))
        self.assertNotEqual(mixed.status, Status.OK)
        self.assertNotIn("주소와 동·호수가 같습니다", mixed.summary)

    def test_03(self):
        self.assertEqual(broker("영업중").status, Status.OK)
        for state in ["영업정지", "미등록"]:
            with self.subTest(state=state):
                self.assertNotEqual(broker(state).status, Status.OK)

    def test_04(self):
        self.assertEqual(broker("정상").status, Status.OK)
        for left, right in [(None, "가상중개"), ("가상중개", None)]:
            with self.subTest(left=left):
                finding = broker("정상", left, right)
                self.assertNotIn("상호가 같습니다", finding.summary)
                self.assertTrue(finding.missing or finding.details)

    def test_05(self):
        start = date(2025, 12, 31)
        for end, status in [(date(2026, 12, 31), Status.NOTE), (date(2026, 12, 30), Status.CHECK),
                            (date(2026, 12, 1), Status.CHECK)]:
            with self.subTest(end=end):
                case = CheckInput(contract=Contract(deposit=100000, start_date=start, end_date=end),
                                  registry=Registry(), official_price=100000000)
                self.assertEqual(r8_guarantee.check(case).status, status)

    def test_06(self):
        for deposit, percent, status in [(80000000, 80, Status.CHECK), (79600000, 79.6, Status.NOTE)]:
            with self.subTest(deposit=deposit):
                finding = r3_senior.check(CheckInput(contract=Contract(deposit=deposit), registry=Registry(),
                                                     market_price=100000000))
                self.assertEqual(finding.status, status)
                shown = re.findall(r"(\d+(?:\.\d+)?)\s*%", finding.summary)
                self.assertTrue(shown)
                self.assertEqual(float(shown[0]), percent)

    def test_07(self):
        for left, right in [("홍 길동", "홍길동"), (" ", " "), (" ", "홍길동"), ("홍길동", " ")]:
            with self.subTest(left=left, right=right):
                result = r1_owner.check(CheckInput(contract=Contract(landlords=[left]), registry=Registry(owners=[Owner(right)])))
                if left.strip() and right.strip():
                    self.assertEqual(result.status, Status.OK)
                else:
                    self.assertEqual(result.status, Status.UNKNOWN)
                    self.assertTrue(result.missing)

    def test_08(self):
        good = CheckInput.from_dict({"contract": {"direct_deal": False}})
        self.assertIs(good.contract.direct_deal, False)
        self.assertEqual(r6_broker.check(good).status, Status.UNKNOWN)
        with self.assertRaises((TypeError, ValueError)):
            CheckInput.from_dict({"contract": {"direct_deal": "false"}})

    def test_09(self):
        import numpy as np
        from app.core.rag.index import EMBEDDING_DIM, KnowledgeBase
        from app.core.rag.schema import Chunk, write_jsonl

        with tempfile.TemporaryDirectory() as tmp, patch("app.core.rag.index.Tokenizer", return_value=str.split):
            kb = Path(tmp)
            (kb / "chunks").mkdir()
            write_jsonl(kb / "chunks" / "one.jsonl", [Chunk("a", "doc", "가이드", "예", "자료", "1", "제목", "검색")])
            (kb / "embedding_ids.json").write_text('["a"]', encoding="utf-8")
            (kb / "rule_links.yaml").write_text("{}", encoding="utf-8")
            for rows in (1, 2, 0):
                with self.subTest(rows=rows):
                    np.save(kb / "embeddings.npy", np.zeros((rows, EMBEDDING_DIM)))
                    index = KnowledgeBase(kb)
                    self.assertIsNotNone(index.bm25)
                    self.assertEqual(index.embeddings is not None, rows == 1)

    def test_10(self):
        from app.core.agent.models import Ticket
        from app.core.agent.store import Store

        with tempfile.TemporaryDirectory() as tmp:
            db = Path(tmp) / "tickets.sqlite"
            first, second = Store(db), Store(db)
            try:
                control = Ticket("정상 대조", draft="회신")
                first.save(control)
                first.act(control.id, "승인")
                first.act(control.id, "발송")
                self.assertEqual([s.action for s in first.get(control.id).steps], ["승인", "발송"])
                target = Ticket("동시 처리", draft="회신")
                first.save(target)
                barrier = Barrier(2)

                def transition(store, action):
                    get = store.get

                    def simultaneous_read(ticket_id):
                        ticket = get(ticket_id)
                        try:
                            barrier.wait(timeout=1)
                        except BrokenBarrierError:
                            pass  # A serialized implementation can hold its lock during the read.
                        return ticket

                    with patch.object(store, "get", simultaneous_read):
                        try:
                            store.act(target.id, action)
                        except ValueError:
                            return None
                        except sqlite3.OperationalError as exc:
                            if "locked" not in str(exc).lower():
                                raise
                            return None
                        return action

                with ThreadPoolExecutor(2) as pool:
                    jobs = [pool.submit(transition, store, action) for store, action in [(first, "승인"), (second, "이관")]]
                    successes = [action for job in jobs if (action := job.result()) is not None]
                self.assertEqual(len(successes), 1)
                self.assertEqual([s.action for s in first.get(target.id).steps], successes)
            finally:
                first.db.close()
                second.db.close()

    def test_11(self):
        from app.core.rules.models import Listing
        from app.core.rules.r9_listing import check

        for advertised, written in [(None, None), (None, 0), (0, None), (0, 0)]:
            with self.subTest(advertised=advertised, written=written):
                result = check(CheckInput(listing=Listing(deposit=1, monthly_rent=0, maintenance_fee=advertised),
                                          contract=Contract(deposit=1, monthly_rent=0, maintenance_fee=written)))
                details = " ".join(d for d in result.details if "관리비" in d)
                self.assertEqual("광고" in details, advertised is None)
                self.assertEqual("계약서" in details, written is None)
                self.assertEqual(result.status, Status.OK if advertised == written == 0 else Status.NOTE)

    def test_12(self):
        from app.core.rules.r5_residential import check

        for value in (None, "", "   ", "\t", " \t "):
            with self.subTest(main_use=value):
                finding = check(CheckInput(ledger=BuildingLedger(main_use=value)))
                self.assertEqual(finding.status, Status.UNKNOWN)
                self.assertIn("건축물대장 주용도", finding.missing)
        for value, expected in (("아파트", Status.OK), ("근린생활시설", Status.CHECK)):
            with self.subTest(main_use=value):
                finding = check(CheckInput(ledger=BuildingLedger(main_use=value)))
                self.assertEqual(finding.status, expected)
                self.assertNotIn("건축물대장 주용도", finding.missing)


if __name__ == "__main__":
    ids = sys.argv[1:]
    if not ids or any(not re.fullmatch(r"LC-\d{2}", key) for key in ids):
        sys.exit("사용법: python3 recurrence/probes.py LC-03 [LC-04 ...]")
    suite = unittest.TestSuite(Lessons("test_" + key[3:]) for key in ids)
    result = unittest.TextTestRunner(verbosity=2).run(suite)
    sys.exit(0 if result.wasSuccessful() else 1)
