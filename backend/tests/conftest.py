"""Keep remote/provider tests explicit rather than silently calling preview systems."""
import os, pytest

def pytest_collection_modifyitems(items):
 if os.getenv('RUN_EXTERNAL_API_TESTS')=='1': return
 marker=pytest.mark.skip(reason='external API test; set RUN_EXTERNAL_API_TESTS=1 with an isolated endpoint')
 for item in items:
  module=getattr(item,'module',None)
  if module is not None and hasattr(module,'BASE_URL'):
   item.add_marker(marker)
