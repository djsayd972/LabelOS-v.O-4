from database_indexes import ensure_database_indexes, INDEX_SPECS
import pytest

class Collection:
 def __init__(self): self.indexes=[]
 async def create_index(self, keys, **options): self.indexes.append((keys,options))
class DB:
 def __init__(self): self.collections={}
 def __getitem__(self,name): return self.collections.setdefault(name,Collection())

@pytest.mark.asyncio
async def test_critical_unique_indexes_are_created():
 db=DB(); await ensure_database_indexes(db)
 for collection in ('users','sessions','stripe_events','royalty_events','idempotency_keys','releases','tracks'):
  assert collection in db.collections
  assert any(options.get('unique') for _,options in db.collections[collection].indexes)
 assert INDEX_SPECS['stripe_events'][0][1]['name'] == 'uq_stripe_event_id'
