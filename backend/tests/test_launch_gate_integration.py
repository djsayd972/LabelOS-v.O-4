"""Real-service launch gates; executed by ops/launch-gate/run.sh only."""
import asyncio, os, subprocess, sys
from decimal import Decimal
import pytest
import pytest_asyncio

pytestmark=pytest.mark.skipif(os.getenv('RUN_LAUNCH_INTEGRATION')!='1', reason='launch services not requested')

from motor.motor_asyncio import AsyncIOMotorClient
from pymongo.errors import DuplicateKeyError
from database_indexes import ensure_database_indexes
from webhook_idempotency import WebhookClaimStore
from money import to_minor_units
from storage import S3PrivateStorage, ClamAVScanner, MalwareDetectedError, ScanUnavailableError, LocalPrivateStorage, StorageConfigurationError

@pytest_asyncio.fixture
async def db():
 client=AsyncIOMotorClient(os.environ['MONGO_URL']); database=client[os.environ['DB_NAME']]
 await client.drop_database(os.environ['DB_NAME']); await ensure_database_indexes(database)
 yield database
 await client.drop_database(os.environ['DB_NAME']); client.close()

@pytest.mark.asyncio
async def test_indexes_reject_all_critical_duplicates(db):
 cases={
  'users':({'email':'normalized@example.test'}, {'email':'normalized@example.test'}),
  'sessions':({'session_id':'s1'}, {'session_id':'s1'}),
  'stripe_events':({'stripe_event_id':'evt1'}, {'stripe_event_id':'evt1'}),
  'royalty_events':({'tenant_id':'a','source':'dsp','source_reference':'r1'}, {'tenant_id':'a','source':'dsp','source_reference':'r1'}),
  'royalty_statements':({'tenant_id':'a','statement_id':'st1'}, {'tenant_id':'a','statement_id':'st1'}),
  'idempotency_keys':({'tenant_id':'a','key':'k','operation':'pay'}, {'tenant_id':'a','key':'k','operation':'pay'}),
  'releases':({'tenant_id':'a','upc':'123'}, {'tenant_id':'a','upc':'123'}),
  'tracks':({'tenant_id':'a','isrc':'AA123'}, {'tenant_id':'a','isrc':'AA123'}),
 }
 for name,(first,duplicate) in cases.items():
  await db[name].insert_one(first)
  with pytest.raises(DuplicateKeyError): await db[name].insert_one(duplicate)
 await db.releases.insert_one({'tenant_id':'b','upc':'123'})
 await db.tracks.insert_one({'tenant_id':'b','isrc':'AA123'})

@pytest.mark.asyncio
async def test_dirty_preexisting_records_make_index_bootstrap_fail(db):
 await db.users.drop_indexes()
 await db.users.insert_many([{'email':'duplicate@example.test'},{'email':'duplicate@example.test'}])
 with pytest.raises(DuplicateKeyError):
  await ensure_database_indexes(db)

@pytest.mark.asyncio
async def test_webhook_claim_concurrency_and_retry_real_mongo(db):
 store=WebhookClaimStore(db.stripe_events)
 results=await asyncio.gather(*(store.claim('evt-concurrent','hash') for _ in range(25)))
 assert results.count('claimed')==1 and set(results)<={'claimed','in_progress'}
 await store.fail('evt-concurrent','synthetic_failure')
 assert await store.claim('evt-concurrent','hash')=='claimed'
 await store.complete('evt-concurrent',['financial_mutation:once'])
 assert await store.claim('evt-concurrent','hash')=='duplicate'
 with pytest.raises(ValueError): await store.claim('evt-concurrent','different-hash')
 assert await db.stripe_events.count_documents({'stripe_event_id':'evt-concurrent'})==1

@pytest.mark.asyncio
async def test_two_tenant_database_filters_cover_sensitive_domains(db):
 domains=('artists','projects','workspace_memberships','documents','files','subscriptions','stripe_events','finance_expenses','royalty_events','releases','tracks')
 for domain in domains:
  await db[domain].insert_many([{'id':f'{domain}-a','tenant_id':'tenant-a'},{'id':f'{domain}-b','tenant_id':'tenant-b'}])
  assert await db[domain].find_one({'id':f'{domain}-b','tenant_id':'tenant-a'}) is None
  assert await db[domain].count_documents({'tenant_id':'tenant-a'})==1
  assert (await db[domain].delete_one({'id':f'{domain}-b','tenant_id':'tenant-a'})).deleted_count==0

@pytest.mark.asyncio
async def test_money_migration_dry_apply_reconcile_and_idempotency(db):
 fixtures=[
  ('finance_expenses','amount','0.10','EUR'),('finance_expenses','amount','-0.01','EUR'),
  ('finance_revenues','amount','100.4','JPY'),('finance_revenues','amount','1.2345','KWD'),
  ('finance_budgets','total_amount','0.2','EUR')]
 expected={}
 for i,(collection,field,value,currency) in enumerate(fixtures):
  await db[collection].insert_one({'id':str(i),field:float(value),'currency':currency})
  expected[(collection,str(i))]=to_minor_units(value,currency)
 env={**os.environ,'PYTHONPATH':'backend'}
 dry=subprocess.run([sys.executable,'scripts/migrate_money_to_minor_units.py'],env=env,text=True,capture_output=True,check=True)
 assert "'mode': 'dry-run'" in dry.stdout
 subprocess.run([sys.executable,'scripts/migrate_money_to_minor_units.py','--apply'],env=env,check=True)
 subprocess.run([sys.executable,'scripts/migrate_money_to_minor_units.py','--apply'],env=env,check=True)
 for (collection,identifier),minor in expected.items():
  doc=await db[collection].find_one({'id':identifier}); field='total_amount_minor' if collection=='finance_budgets' else 'amount_minor'
  assert doc[field]==minor

@pytest.mark.asyncio
async def test_live_private_storage_and_clamav(monkeypatch):
 import boto3
 client=boto3.client('s3',endpoint_url=os.environ['AWS_ENDPOINT_URL_S3'],aws_access_key_id=os.environ['AWS_ACCESS_KEY_ID'],aws_secret_access_key=os.environ['AWS_SECRET_ACCESS_KEY'],region_name='us-east-1')
 storage=S3PrivateStorage(bucket=os.environ['STORAGE_BUCKET'],client=client,prefix='integration')
 key=await storage.put('tenant-a',b'private-test','.txt')
 assert await storage.get('tenant-a',key)==b'private-test'
 with pytest.raises(PermissionError): await storage.get('tenant-b',key)
 with pytest.raises(PermissionError): await storage.delete('tenant-b',key)
 head=client.head_object(Bucket=os.environ['STORAGE_BUCKET'],Key=f'integration/{key}')
 assert head['ServerSideEncryption']=='AES256'
 await storage.delete('tenant-a',key)
 scanner=ClamAVScanner(os.environ['CLAMAV_HOST'],int(os.environ['CLAMAV_PORT']),timeout=10)
 assert (await scanner.scan(b'clean launch gate')).clean
 eicar=b'X5O!P%@AP[4\\PZX54(P^)7CC)7}$EICAR-STANDARD-ANTIVIRUS-TEST-FILE!$H+H*'
 with pytest.raises(MalwareDetectedError): await scanner.scan(eicar)
 with pytest.raises(ScanUnavailableError): await ClamAVScanner('127.0.0.1',1,timeout=.1).scan(b'clean')
 monkeypatch.setenv('APP_ENV','production')
 with pytest.raises(StorageConfigurationError): LocalPrivateStorage('/tmp/forbidden')
