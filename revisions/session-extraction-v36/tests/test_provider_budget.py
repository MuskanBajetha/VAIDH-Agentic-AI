import tempfile,unittest
from pathlib import Path
from unittest.mock import patch
from vaidh.agent import Agent
from vaidh.store import Store
class ProviderBudgetTests(unittest.TestCase):
 def profile(self,provider,context=12000,output=4096):
  with tempfile.TemporaryDirectory() as d:
   store=Store(Path(d)/'state.sqlite3',{'actor':{'id':'user'}})
   with patch('vaidh.llm.settings',return_value={'provider':provider,'model':'openai/gpt-oss-120b'}):a=Agent(store,context_chars=context,max_output=output)
   result=(a.context_chars,a.llm.max_output);store.close();return result
 def test_groq_cap_preserves_smaller_explicit_budgets(self):
  self.assertEqual(self.profile('groq'),(4000,2048));self.assertEqual(self.profile('groq',2000,1000),(2000,1000))
 def test_other_provider_budgets_are_unchanged(self):self.assertEqual(self.profile('google'),(12000,4096))
