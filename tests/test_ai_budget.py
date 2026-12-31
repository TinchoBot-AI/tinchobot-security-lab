import importlib.util
from pathlib import Path
import tempfile
import unittest

spec=importlib.util.spec_from_file_location('budget_gateway',Path(__file__).resolve().parents[1]/'optional/artex/gateway.py')
gateway=importlib.util.module_from_spec(spec);spec.loader.exec_module(gateway)

class BudgetTests(unittest.TestCase):
 def setUp(self):self.tmp=tempfile.TemporaryDirectory();self.addCleanup(self.tmp.cleanup);self.path=Path(self.tmp.name)/'ledger.sqlite3'
 def test_disabled_without_budget(self):
  with self.assertRaises(gateway.Denied):gateway.Ledger(self.path,0,1,1).reserve(100,100)
 def test_cannot_bypass_total_after_reopen(self):
  ledger=gateway.Ledger(self.path,.01,1,1);rid=ledger.reserve(100,100);ledger.finish(rid,'completed')
  with self.assertRaises(gateway.Denied):gateway.Ledger(self.path,.01,1,1).reserve(10000,100)
 def test_uncertain_call_blocks_and_keeps_reservation(self):
  ledger=gateway.Ledger(self.path,1,1,1);rid=ledger.reserve(100,100);ledger.finish(rid,'uncertain')
  with self.assertRaises(gateway.Denied):gateway.Ledger(self.path,1,1,1).reserve(1,1)
 def test_parallel_call_blocked(self):
  ledger=gateway.Ledger(self.path,1,1,1);ledger.reserve(100,100)
  with self.assertRaises(gateway.Denied):ledger.reserve(1,1)
