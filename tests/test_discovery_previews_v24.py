import importlib.util,tempfile,unittest,sys
from unittest.mock import patch
from pathlib import Path
from vaidh.store import Store
ROOT=Path(__file__).resolve().parents[1]
contract_spec=importlib.util.spec_from_file_location('preview_contract_v24',ROOT/'revisions/discovery-previews-v24/action_contracts.py');contract=importlib.util.module_from_spec(contract_spec);contract_spec.loader.exec_module(contract)
spec=importlib.util.spec_from_file_location('vaidh.discovery_tools_v24',ROOT/'revisions/discovery-previews-v24/tools.py');module=importlib.util.module_from_spec(spec)
with patch.dict(sys.modules,{'vaidh.action_contracts':contract}):spec.loader.exec_module(module)
class DiscoveryPreviewTests(unittest.TestCase):
 def fixture(self,tmp):
  actor={'org':'FreshOrg','matter':'A','allowed_matters':['A'],'allowed_visibility':['matter_shared']}
  docs=[{'id':'novel-note','version':'v1','org':'FreshOrg','matter':'A','visibility':'matter_shared','text':'Earlier assertion.'},{'id':'novel-note','version':'v2','org':'FreshOrg','matter':'A','visibility':'matter_shared','text':'Current source. '+('long text '*60),'path':'private-local-path','file_sha256':'not-needed'},{'id':'restricted-note','version':'v1','org':'FreshOrg','matter':'B','visibility':'matter_shared','text':'RESTRICTED CONTENT'}]
  store=Store(Path(tmp)/'state.sqlite3',{'actor':actor,'documents':docs});return store,module.Toolset(store,actor,available=['list_documents','read_document']),docs
 def test_preview_is_permission_filtered_bounded_and_path_free(self):
  with tempfile.TemporaryDirectory() as tmp:
   s,t,docs=self.fixture(tmp)
   try:
    result=t.call('list_documents',{});self.assertEqual(len(result['documents']),1);d=result['documents'][0];self.assertEqual(d['preview']['text'],docs[1]['text'][:320]);self.assertEqual(d['preview']['end'],320);self.assertNotIn('path',d);self.assertNotIn('file_sha256',d);self.assertNotIn('RESTRICTED CONTENT',str(result))
   finally:s.close()
 def test_history_previews_have_exact_versions_and_source_offsets(self):
  with tempfile.TemporaryDirectory() as tmp:
   s,t,docs=self.fixture(tmp)
   try:
    result=t.call('list_documents',{'include_history':True});self.assertEqual(len(result['documents']),2)
    for d in result['documents']:
     original=next(x for x in docs if x['id']=='novel-note' and x['version']==d['version']);p=d['preview'];self.assertEqual(p['text'],original['text'][p['start']:p['end']]);self.assertEqual(p['source_version'],d['version']);self.assertEqual(d['source_key'],'novel-note:'+d['version'])
   finally:s.close()
 def test_full_source_read_still_available_after_preview(self):
  with tempfile.TemporaryDirectory() as tmp:
   s,t,docs=self.fixture(tmp)
   try:
    listed=t.call('list_documents',{})['documents'][0];full=t.call('read_document',{'document_id':'novel-note','version':'v2'})['document']['text'];self.assertGreater(len(full),len(listed['preview']['text']));self.assertEqual(full,docs[1]['text'])
   finally:s.close()
if __name__=='__main__':unittest.main()
