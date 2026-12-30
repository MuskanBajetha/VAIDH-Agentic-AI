import copy,json,unittest
from tools.review_workbench import escaped_json,score_review

class ReviewWorkbenchTests(unittest.TestCase):
    def setUp(self):
        self.payload={'fingerprint':'code-id','snapshot_id':'evidence-id','items':[{'unit':'run-a','claims':[{'index':0,'claim':{'support':'supported'}},{'index':1,'claim':{'support':'uncertain'}},{'index':2,'claim':{'support':'supported'}}]}]}
        self.review={'kind':'manual_semantic_review','fingerprint':'code-id','snapshot_id':'evidence-id','reviewer':'Test reviewer','units':{'run-a':{'claims':{'0':{'decision':'unsupported','reason':'Source omits a material qualification'},'1':{'decision':'supported','reason':'Exact context supports the proposition'}}}}}
    def test_review_scores_include_denominators_and_unreviewed(self):
        metrics=score_review(self.payload,self.review)['metrics']
        self.assertEqual(metrics['false_acceptance_count'],1);self.assertEqual(metrics['reviewed_unsupported'],1)
        self.assertEqual(metrics['false_rejection_count'],1);self.assertEqual(metrics['reviewed_supported'],1)
        self.assertEqual(metrics['unreviewed'],1)
    def test_no_reviews_means_unknown_rates(self):
        self.review['units']={};metrics=score_review(self.payload,self.review)['metrics']
        self.assertIsNone(metrics['false_acceptance_rate']);self.assertIsNone(metrics['false_rejection_rate']);self.assertEqual(metrics['unreviewed'],3)
    def test_wrong_snapshot_or_missing_reason_fails_closed(self):
        wrong=copy.deepcopy(self.review);wrong['snapshot_id']='different'
        with self.assertRaises(ValueError):score_review(self.payload,wrong)
        self.review['units']['run-a']['claims']['0']['reason']=''
        with self.assertRaises(ValueError):score_review(self.payload,self.review)
    def test_script_data_cannot_close_script_tag(self):
        value={'answer':'</script><script>alert(1)</script> & \u2028'};encoded=escaped_json(value)
        self.assertNotIn('</script>',encoded);self.assertEqual(json.loads(encoded),value)
    def test_unknown_claim_cannot_inflate_denominator(self):
        self.review['units']['run-a']['claims']['88']={'decision':'supported','reason':'not a real claim'}
        with self.assertRaises(ValueError):score_review(self.payload,self.review)

class ReviewSourceMatchTests(unittest.TestCase):
    def test_empty_quote_is_not_a_verified_source_match(self):
        import tempfile
        from pathlib import Path
        from tools.review_workbench import collect
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);batch=root/'results/batches/final-evaluation-v1';batch.mkdir(parents=True)
            result={'run_path':str(root/'results/example/trial'),'claims':[{'source_id':'doc','source_version':'v1','start':0,'end':0,'quote':''},{'source_id':'doc','source_version':'v1','start':0,'end':4,'quote':'text'}],'state':{'documents':[{'id':'doc','text':'text'}]}}
            Path(result['run_path']).mkdir(parents=True)
            (batch/'unit.json').write_text(json.dumps([result,{'passed':False}]))
            (batch/'manifest.json').write_text(json.dumps({'identity':{'fingerprint':'test-only'},'status':'paused','units':{'trial':{'status':'complete','cache':'unit.json'}}}))
            claims=collect(root)['items'][0]['claims']
            self.assertIs(claims[0]['independent_text_match'],False)
            self.assertIs(claims[1]['independent_text_match'],True)


class PublicReviewEditionTests(unittest.TestCase):
    def test_exact_public_edition_and_hash_are_required(self):
        import hashlib,tempfile
        from pathlib import Path
        from tools.review_workbench import public_source_index,PUBLIC_EDITIONS
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp)
            for version,relative in PUBLIC_EDITIONS.items():
                text='Synthetic '+version+' passage.'
                row={'document_id':'source-new','source_version':version,'text':text,'text_sha256':hashlib.sha256(text.encode()).hexdigest()}
                path=root/'VAIDH_Agentic_AI_Data_230'/relative;path.parent.mkdir(parents=True,exist_ok=True);path.write_text(json.dumps(row)+'\n',encoding='utf-8')
                self.assertEqual(public_source_index(root,version)['source-new']['text'],text)
            with self.assertRaises(ValueError):public_source_index(root,'unknown')
            path.write_text(json.dumps({**row,'text':'changed without new hash'})+'\n',encoding='utf-8')
            with self.assertRaises(ValueError):public_source_index(root,version)
    def test_mismatched_metadata_is_not_a_valid_edition(self):
        import tempfile
        from pathlib import Path
        from tools.review_workbench import public_source_index
        with tempfile.TemporaryDirectory() as temp:
            root=Path(temp);path=root/'VAIDH_Agentic_AI_Data_230/rag/plain/documents.jsonl';path.parent.mkdir(parents=True)
            path.write_text(json.dumps({'document_id':'source-new','source_version':'rag_metadata','text':'x'})+'\n',encoding='utf-8')
            with self.assertRaises(ValueError):public_source_index(root,'rag_plain')
