import importlib.util,unittest
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
spec=importlib.util.spec_from_file_location('continuous_quote_test',ROOT/'revisions/continuous-quotes-v21/research_synthesis.py');helper=importlib.util.module_from_spec(spec);spec.loader.exec_module(helper)
class ContinuousQuoteTests(unittest.TestCase):
 def anchors(self,text,start=0):return helper.quote_anchors([{'document_id':'novel-source','source_version':'clean_v1','start':start,'text':text}])
 def test_soft_wrapped_assertion_is_one_continuous_quote(self):
  text='The fictional respondent denies that the certificate was demanded under\npressure.';anchors=self.anchors(text,31);self.assertTrue(any(a['quote']==text and a['start']==31 and a['end']==31+len(text) for a in anchors))
 def test_quote_never_replaces_original_whitespace(self):
  text='  A payment assertion\n  remains unverified.  ';anchors=self.anchors(text,19)
  for a in anchors:self.assertEqual(text[a['start']-19:a['end']-19],a['quote'])
  self.assertTrue(any('\n  ' in a['quote'] for a in anchors))
 def test_paragraph_option_preserves_clause_across_abbreviations(self):
  text='The fictional Example Co. Ltd. asserts payment was received\nbut supplies no bank confirmation.';self.assertTrue(any(a['quote']==text for a in self.anchors(text)))
 def test_blank_paragraphs_do_not_join_unrelated_passages(self):
  text='A first observation has a stated qualification.\n\nA separate observation concerns another issue.';anchors=self.anchors(text);self.assertTrue(anchors);self.assertTrue(all('\n\n' not in a['quote'] for a in anchors));self.assertEqual(len({a['quote_anchor'] for a in anchors}),len(anchors))
if __name__=='__main__':unittest.main()
