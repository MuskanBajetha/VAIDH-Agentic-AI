"""Run existing transport/provider contracts against the staged integrated module."""
import importlib.util
from pathlib import Path
from unittest.mock import patch
import test_exclusive_transport as wire_contract
import test_openrouter_fallback as provider_contract
path=Path(__file__).resolve().parents[1]/'revisions/integrated-v7/llm.py'
spec=importlib.util.spec_from_file_location('vaidh.integrated_transport',path);integrated=importlib.util.module_from_spec(spec);spec.loader.exec_module(integrated)
class IntegratedWireTests(wire_contract.ExclusiveTransportTests):
    def setUp(self):self.binding=patch.object(wire_contract,'module',integrated);self.binding.start();self.addCleanup(self.binding.stop)
class IntegratedProviderTests(provider_contract.OpenRouterFallbackTests):
    def setUp(self):self.binding=patch.object(provider_contract,'adapter',integrated);self.binding.start();self.addCleanup(self.binding.stop)
