import dataclasses
import unittest
from handoff.cli import fixtures, load, comparison
from handoff.policy import Decision, resolve
from handoff.meko import decode_rows, MemoryError

class PolicyTests(unittest.TestCase):
    def setUp(self): self.records=fixtures('run-alpha')
    def test_fixtures(self):
        for issue,expected in load('expected.json').items():
            with self.subTest(issue=issue): self.assertEqual(resolve('run-alpha',issue,self.records).action,expected)
    def test_roundtrip(self):
        self.assertEqual(self.records[0],Decision.decode(self.records[0].encode()))
    def test_duplicate_exact_record_idempotent(self):
        out=resolve('run-alpha','demo/repo#101',self.records+[self.records[0]])
        self.assertEqual(out.action,'refer_existing');self.assertEqual(out.target,'demo/repo#98')
    def test_same_id_different_text(self):
        out=resolve('run-alpha','demo/repo#101',self.records+[dataclasses.replace(self.records[0],reason='tampered')])
        self.assertEqual(out.action,'ask_maintainer')
    def test_supersession(self):
        out=resolve('run-alpha','demo/repo#103',self.records)
        self.assertEqual(out.revision,2);self.assertEqual(out.decision_id,'changed-v2')
    def test_missing_predecessor(self):
        out=resolve('run-alpha','demo/repo#103',[self.records[3]])
        self.assertEqual(out.action,'ask_maintainer')
    def test_bad_predecessor(self):
        out=resolve('run-alpha','demo/repo#103',[self.records[2],dataclasses.replace(self.records[3],supersedes='wrong')])
        self.assertEqual(out.action,'ask_maintainer')
    def test_out_of_order_timestamp(self):
        out=resolve('run-alpha','demo/repo#103',[self.records[2],dataclasses.replace(self.records[3],approved_at='2026-12-26T10:00:00Z')])
        self.assertEqual(out.action,'ask_maintainer')
    def test_cross_run_isolation(self):
        self.assertEqual(resolve('run-other','demo/repo#102',self.records).action,'ask_maintainer')
    def test_incomplete_inventory(self):
        self.assertEqual(resolve('run-alpha','demo/repo#102',self.records,complete=False).action,'ask_maintainer')
    def test_unknown_action_rejected(self):
        with self.assertRaises(ValueError): dataclasses.replace(self.records[0],action='merge')
    def test_unknown_source_rejected(self):
        with self.assertRaises(ValueError): dataclasses.replace(self.records[0],source='https://github.com/real/secret')
    def test_required_target(self):
        with self.assertRaises(ValueError): dataclasses.replace(self.records[0],target=None)
    def test_parse_rows(self):
        self.assertEqual(decode_rows([{'text':self.records[0].encode()},{'content':'irrelevant'}]), [self.records[0]])
    def test_bad_record_fails_closed(self):
        with self.assertRaises(MemoryError): decode_rows([{'text':'MH1 bad JSON'}])
