#!/usr/bin/env python3
"""Idempotently backfill canonical *_minor fields without deleting legacy values."""
import argparse, asyncio, os
from motor.motor_asyncio import AsyncIOMotorClient
from money import to_minor_units

FIELDS={'finance_budgets':['total_amount'],'finance_expenses':['amount'],'finance_revenues':['amount'],'invoices':['amount_due','amount_paid','subtotal','tax','total']}
async def run(apply=False):
 client=AsyncIOMotorClient(os.environ['MONGO_URL']); db=client[os.environ['DB_NAME']]; changed=0
 try:
  for collection_name, fields in FIELDS.items():
   collection=db[collection_name]
   async for doc in collection.find({}, {'currency':1, **{f:1 for f in fields}, **{f'{f}_minor':1 for f in fields}}):
    updates={}
    for field in fields:
     if field in doc and f'{field}_minor' not in doc: updates[f'{field}_minor']=to_minor_units(doc[field],doc.get('currency','EUR'))
    if updates:
     changed += 1
     if apply: await collection.update_one({'_id':doc['_id'], **{f'{f}_minor':{'$exists':False} for f in fields if f in doc}}, {'$set':updates})
  print({'mode':'apply' if apply else 'dry-run','documents':changed})
 finally: client.close()
if __name__=='__main__':
 parser=argparse.ArgumentParser(); parser.add_argument('--apply',action='store_true'); args=parser.parse_args(); asyncio.run(run(args.apply))
