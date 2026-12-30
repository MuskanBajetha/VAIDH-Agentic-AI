import unittest
from vaidh.source_layout import literal_span,align_claims
class SourceLayoutTests(unittest.TestCase):
 def test_line_wrapping_is_returned_as_original_characters(self):
  text='Prefix. The source records a disputed payment\nunder the existing invoice.';q='The source records a disputed payment under the existing invoice.';r=literal_span(text,q);self.assertEqual(text[r['start']:r['end']],r['quote']);self.assertIn('\n',r['quote'])
 def test_ligature_and_nbsp_offsets(self):
  text='A certi\ufb01cate records the party\u00a0assertion and its qualifications.';q='A certificate records the party assertion and its qualifications.';r=literal_span(text,q);self.assertEqual(r['quote'],text);self.assertEqual(r['end'],len(text))
 def test_paraphrase_punctuation_case_and_ambiguous_matches_rejected(self):
  q='The source records a disputed payment under the existing invoice.'
  for text in (q+q,q.replace('disputed','confirmed'),q.upper(),q.replace('.','!')):self.assertIsNone(literal_span(text,q))
 def test_partial_ligature_boundary_rejected(self):
  prefix='The source records a long enough quoted prefix ';self.assertIsNone(literal_span(prefix+'\ufb01nal',prefix+'f'))
 def test_observed_only_and_support_unchanged(self):
  text='The source records a disputed payment\nunder the existing invoice.';c={'claim':'The source records a disputed payment.','quote':text.replace('\n',' '),'source_id':'note','source_version':'v1','start':900,'end':950,'support':'uncertain'};history=[{'action':{'tool':'read_document'},'result':{'document_id':'note','version':'v1','text':text}}];fixed,changed=align_claims([c],history,{});self.assertEqual(changed,[0]);self.assertEqual(fixed[0]['quote'],text);self.assertEqual(fixed[0]['support'],'uncertain');self.assertEqual(c['start'],900);self.assertEqual(align_claims([c],[],{})[1],[])
