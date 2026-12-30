import importlib.util,tempfile,unittest
from pathlib import Path
from unittest.mock import patch
ROOT=Path(__file__).resolve().parents[1]
def load(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/read-only-research-v11'/file);m=importlib.util.module_from_spec(spec);spec.loader.exec_module(m);return m
wire=load('read_only_wire_test','native_schema.py');runner=load('vaidh.read_only_runner_test','runner.py')
def final(outcome):return {'plan':[],'decision':'synthetic test','step':{'final':{'outcome':outcome,'answer':'Synthetic fixture.','facts_entries':[],'evidence_ids':[],'rejected_evidence_ids':[],'claims':[],'clarification_questions':[],'next_steps':[]}}}
class ReadOnlyResearchTests(unittest.TestCase):
    def test_read_only_status_cannot_request_external_approval(self):
        with self.assertRaises(wire.NativeWireError):wire.decode(final('needs_approval'),{},True)
        self.assertEqual(wire.decode(final('abstained'),{},True)['final']['outcome'],'abstained')
        self.assertEqual(wire.decode(final('needs_approval'),{},False)['final']['outcome'],'needs_approval')
    def test_research_caller_restricts_even_explicit_write_capability(self):
        actor={'org':'O1','matter':'A','allowed_matters':['A']};initial={'actor':actor,'documents':[]};q={'question_id':'synthetic-question','actor_id':'reader','context_versions':[],'question':'Inspect the permitted synthetic sources.'};captured={}
        def child(store,folder,goal,config,meta,*args,**kwargs):
            captured.update(config=config,meta=meta);store.mutate(lambda s:s.update(result={'outcome':'abstained','answer':'Synthetic fixture only.','facts':{},'claims':[],'evidence_ids':[]}));return 0
        with tempfile.TemporaryDirectory() as temp,patch.object(runner,'load_story',return_value=(initial,{'reader':actor},{},{},[])),patch.object(runner,'child',side_effect=child):runner.research(q,Path(temp),{'available':['read_court','apply_action']})
        self.assertEqual(captured['config']['available'],['read_court']);self.assertTrue(captured['meta']['read_only_request']);self.assertEqual(captured['meta']['source_domain'],'court_research')
