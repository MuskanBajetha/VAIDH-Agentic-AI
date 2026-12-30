import importlib.util
import json
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT=Path(__file__).resolve().parents[1]

def load(name,file):
    spec=importlib.util.spec_from_file_location(name,ROOT/'revisions/extractive-citations-v14'/file)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module);return module

helper=load('extractive_helper_test','research_synthesis.py')
wire=load('extractive_wire_test','native_schema.py')
llm=load('vaidh.extractive_llm_test','llm.py')

class ExtractiveCitationTests(unittest.TestCase):
    def test_unicode_offsets_overlap_and_original_text_remain_exact(self):
        text='  An asserted ﬁnal payment is disputed.\nA voluntary settlement may bind.  '
        sources=[{'document_id':'novel-court','source_version':'rag_plain','start':47,'text':text}]
        anchors=helper.quote_anchors(sources+sources)
        self.assertEqual(len(anchors),2)
        for anchor in anchors:
            self.assertEqual(text[anchor['start']-47:anchor['end']-47],anchor['quote'])
            self.assertNotIn('final',anchor['quote'])
        self.assertEqual(anchors,helper.quote_anchors(sources))

    def test_long_passages_split_without_creating_new_text(self):
        text='An observed statement '*100
        source={'document_id':'new-source','source_version':'clean_v1','start':0,'text':text}
        anchors=helper.quote_anchors([source])
        self.assertGreater(len(anchors),1)
        self.assertTrue(all(len(a['quote'])<=640 and text[a['start']:a['end']]==a['quote'] for a in anchors))

    def test_decoder_uses_trusted_quote_and_rejects_invented_anchor(self):
        anchor=helper.quote_anchors([{'document_id':'not-a-reference','source_version':'v7','start':5,'text':'A fictional party asserts payment without bank proof.'}])[0]
        value={'outcome':'abstained','answer':'Payment remains disputed.','facts_entries':[],
               'evidence_ids':['not-a-reference'],'rejected_evidence_ids':[],
               'claims':[{'claim':'The party asserts payment.','quote_anchor':anchor['quote_anchor'],'support':'supported'}],
               'clarification_questions':[],'next_steps':[]}
        decoded=wire.decode_anchored_final(value,[anchor])
        self.assertEqual(decoded['claims'][0]['quote'],anchor['quote'])
        self.assertEqual(decoded['claims'][0]['start'],anchor['start'])
        for mutation in ({'quote_anchor':'invented'},{'quote':'Model invented quotation'}):
            bad={**value,'claims':[{**value['claims'][0],**mutation}]}
            with self.assertRaises(wire.NativeWireError):wire.decode_anchored_final(bad,[anchor])

    def test_no_evidence_cannot_generate_claim_and_duplicate_ids_are_rejected(self):
        value={'outcome':'abstained','answer':'No evidence.','facts_entries':[],
               'evidence_ids':[],'rejected_evidence_ids':[], 'claims':[],
               'clarification_questions':[],'next_steps':[]}
        self.assertEqual(wire.decode_anchored_final(value,[])['claims'],[])
        value['claims']=[{'claim':'Invented.','quote_anchor':'no_evidence','support':'supported'}]
        with self.assertRaises(wire.NativeWireError):wire.decode_anchored_final(value,[])
        a={'quote_anchor':'q-x','source_id':'x','source_version':'v1','start':0,'end':4,'quote':'text'}
        with self.assertRaises(wire.NativeWireError):wire.decode_anchored_final({**value,'claims':[]},[a,a])

    def test_llm_schema_uses_only_observed_anchor_choices(self):
        anchor={'quote_anchor':'q-novel','source_id':'new','source_version':'v2','start':0,'end':4,'quote':'text'}
        with patch.dict('sys.modules',{'vaidh.native_schema':wire}):
            schema=llm.strict_purpose_schema('research_synthesis',read_only=True,payload={'observed_evidence':{'quote_anchors':[anchor]}})
        claim=schema['properties']['claims']['items']['properties']
        self.assertEqual(claim['quote_anchor']['enum'],['q-novel'])
        self.assertNotIn('quote',claim)
        self.assertNotIn('start',claim)
        self.assertNotIn('needs_approval',schema['properties']['outcome']['enum'])

    def test_evidence_selection_excludes_annotations_and_reports_catalog_cost(self):
        source={'document_id':'fresh','source_version':'clean_v1','start':9,'text':'Only original observed passages are allowed as quotations.'}
        result=helper.evidence_for_writer([{'action':{'tool':'get_unit'},'result':source},
                                          {'action':{'tool':'read_court'},'result':source}])
        self.assertEqual(len(result['quote_anchors']),1)
        self.assertEqual(result['selection']['anchor_catalog_chars'],len(json.dumps(result['quote_anchors'],ensure_ascii=False)))

if __name__=='__main__':unittest.main()
