import importlib.util
from pathlib import Path
import tempfile
import json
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
 def test_input_cannot_reference_external_files_or_hosted_tools(self):
  for request in ({'input':[{'type':'input_file','file_id':'file-fictitious'}]}, {'input':'hi','tools':[{'type':'web_search'}]}):
   with self.assertRaises(gateway.Denied):gateway.prepare_request(request,'configured-model')
 def test_only_local_text_input_and_configured_model_are_forwarded(self):
  payload,output=gateway.prepare_request({'model':'other','input':'fictitious','prompt':{'id':'stored-prompt'},'conversation':'old','previous_response_id':'old','stream':True,'store':True,'max_output_tokens':99999},'configured-model')
  request=json.loads(payload)
  self.assertEqual(request['model'],'configured-model');self.assertEqual(output,1500)
  self.assertFalse(request['stream']);self.assertFalse(request['store'])
  for key in ('prompt','conversation','previous_response_id'):self.assertNotIn(key,request)
