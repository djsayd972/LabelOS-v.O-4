import asyncio
import pytest
from pymongo.errors import DuplicateKeyError
from webhook_idempotency import WebhookClaimStore

class Result:
 def __init__(self, modified_count=0): self.modified_count=modified_count
class AtomicCollection:
 def __init__(self): self.doc=None; self.lock=asyncio.Lock()
 async def insert_one(self, doc):
  async with self.lock:
   if self.doc is not None: raise DuplicateKeyError('uq_stripe_event_id')
   self.doc=dict(doc)
 async def find_one(self, query): return dict(self.doc) if self.doc else None
 async def find_one_and_update(self, query, update, **kwargs):
  async with self.lock:
   if self.doc and self.doc['stripe_event_id']==query['stripe_event_id'] and self.doc['status']==query['status']:
    self.doc.update(update['$set']); self.doc['attempts'] += update['$inc']['attempts']; return dict(self.doc)
   return None
 async def update_one(self, query, update):
  async with self.lock:
   if self.doc and all(self.doc.get(k)==v for k,v in query.items()): self.doc.update(update['$set']); return Result(1)
   return Result(0)

@pytest.mark.asyncio
async def test_concurrent_duplicate_has_single_claim():
 collection=AtomicCollection(); store=WebhookClaimStore(collection)
 results=await asyncio.gather(*(store.claim('evt_1','hash') for _ in range(20)))
 assert results.count('claimed') == 1
 assert all(result in {'claimed','in_progress'} for result in results)
 await store.complete('evt_1',['mutation:once'])
 assert await store.claim('evt_1','hash') == 'duplicate'

@pytest.mark.asyncio
async def test_failed_claim_is_retryable_but_payload_conflict_is_rejected():
 collection=AtomicCollection(); store=WebhookClaimStore(collection)
 assert await store.claim('evt_2','hash') == 'claimed'
 await store.fail('evt_2','transient')
 assert await store.claim('evt_2','hash') == 'claimed'
 await store.fail('evt_2','transient')
 with pytest.raises(ValueError): await store.claim('evt_2','different')
