#!/usr/bin/env python3
"""Destructive synthetic-only Mongo backup/restore drill.

Refuses any database name that does not end in `_restore_drill`.
"""
import argparse, os, shutil, subprocess, tempfile
from pymongo import MongoClient, ASCENDING


def command(*args): subprocess.run(args, check=True)
def main():
 p=argparse.ArgumentParser(); p.add_argument('--uri', required=True); p.add_argument('--database', default='labelos_restore_drill'); args=p.parse_args()
 if not args.database.endswith('_restore_drill'): raise SystemExit('refusing non-drill database')
 for binary in ('mongodump','mongorestore'):
  if not shutil.which(binary): raise SystemExit(f'{binary} is required')
 client=MongoClient(args.uri); db=client[args.database]; db.drop_collection('restore_probe')
 db.restore_probe.create_index([('tenant_id',ASCENDING),('external_id',ASCENDING)], unique=True, name='uq_restore_probe')
 expected=[{'tenant_id':'tenant-a','external_id':'one','value':1},{'tenant_id':'tenant-b','external_id':'two','value':2}]
 db.restore_probe.insert_many(expected)
 with tempfile.TemporaryDirectory() as root:
  command('mongodump','--uri',args.uri,'--db',args.database,'--out',root)
  db.restore_probe.drop()
  assert db.restore_probe.count_documents({}) == 0
  command('mongorestore','--uri',args.uri,'--db',args.database,'--drop',os.path.join(root,args.database))
 restored=list(db.restore_probe.find({}, {'_id':0}).sort('external_id'))
 assert restored == sorted(expected,key=lambda x:x['external_id'])
 assert list(db.restore_probe.find({'tenant_id':'tenant-a'},{'_id':0})) == [expected[0]]
 assert list(db.restore_probe.find({'tenant_id':'tenant-b'},{'_id':0})) == [expected[1]]
 assert any(index.get('unique') and index['name']=='uq_restore_probe' for index in db.restore_probe.list_indexes())
 print({'status':'passed','records':len(restored),'index':'uq_restore_probe'})
 db.restore_probe.drop(); client.close()
if __name__=='__main__': main()
