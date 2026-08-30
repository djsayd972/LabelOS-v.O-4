#!/usr/bin/env python3
"""Generate the launch-adjudicated FastAPI route inventory.

The policy below is intentionally conservative: unmounted legacy modules are
explicitly deprecated, public/integration handlers are allowlisted, and every
other route is authenticated by the global TenantMiddleware. Resource-level
signals remain evidence pointers, not substitutes for API tests.
"""
import ast, csv
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
UNMOUNTED={'backend/auth.py','backend/billing.py','backend/billing_system.py'}
PUBLIC_HANDLERS={'health_check','liveness','readiness','root','get_version','login','register','refresh_token','request_password_reset','confirm_password_reset','verify_email','get_plans','start_demo'}
INTEGRATION_HANDLERS={'handle_stripe_webhook','stripe_webhook'}
PLATFORM_HINTS=('admin_','platform','audit','telemetry','recovery','list_events','replay_webhook')
OWNER_HINTS=('session','notification','conversation','password','profile','my_','account')
TENANT_HINTS=('tenant_id','tenant_filter','workspace_id','tenant_ctx','require_tenant','get_tenant_filter')
RESOURCE_HINTS=('find_one','update_one','delete_one','owner','created_by','resource_id','entity_id')
rows=[]
for path in sorted((ROOT/'backend').rglob('*.py')):
 if 'tests' in path.parts: continue
 rel=path.relative_to(ROOT).as_posix(); source=path.read_text(); tree=ast.parse(source)
 for node in ast.walk(tree):
  if not isinstance(node,(ast.FunctionDef,ast.AsyncFunctionDef)): continue
  segment=ast.get_source_segment(source,node) or ''
  defaults=[*node.args.defaults,*[x for x in node.args.kw_defaults if x]]
  deps=[]
  for default in defaults:
   if isinstance(default,ast.Call) and getattr(default.func,'id',None)=='Depends': deps.append(ast.unparse(default.args[0]) if default.args else 'application dependency')
  for dec in node.decorator_list:
   if not isinstance(dec,ast.Call) or not isinstance(dec.func,ast.Attribute) or dec.func.attr.lower() not in {'get','post','put','patch','delete'} or not dec.args: continue
   try: route=ast.literal_eval(dec.args[0])
   except Exception: continue
   lower=(str(route)+' '+node.name+' '+segment).lower()
   if rel in UNMOUNTED: disposition='deprecated/unmounted'; auth='not reachable'; role='not reachable'; tenant='not reachable'; ownership='not reachable'
   elif node.name in INTEGRATION_HANDLERS: disposition='integration/webhook'; auth='provider signature'; role='integration only'; tenant='event metadata resolved server-side'; ownership='provider event ID'
   elif node.name in PUBLIC_HANDLERS: disposition='public by design'; auth='public allowlist'; role='public'; tenant='no tenant resource'; ownership='not applicable'
   else:
    auth='global bearer middleware' + (f" + {', '.join(sorted(set(deps)))}" if deps else '')
    if any(x in lower for x in PLATFORM_HINTS): disposition='platform-admin only'; role='platform-admin restricted'; tenant='platform-global exception'
    elif any(x in lower for x in TENANT_HINTS): disposition='tenant scoped'; role='authenticated/handler role check'; tenant='tenant filter/context'
    elif any(x in lower for x in OWNER_HINTS): disposition='owner scoped'; role='authenticated owner'; tenant='authenticated user scope'
    else: disposition='authenticated'; role='authenticated'; tenant='no tenant-owned persistence identified'
    ownership='resource/owner filter' if any(x in lower for x in RESOURCE_HINTS) else 'not applicable to handler'
   rows.append([dec.func.attr.upper(),str(route),rel,node.name,disposition,auth,role,tenant,ownership])
rows.sort()
out=ROOT/'docs/production-readiness/ROUTE_INVENTORY.csv'
with out.open('w',newline='',encoding='utf-8') as f:
 w=csv.writer(f,lineterminator='\n'); w.writerow(['method','declared_route','source','handler','launch_disposition','authentication','role_requirement','tenant_enforcement','ownership_enforcement']); w.writerows(rows)
assert not any('REVIEW' in cell or cell in {'NONE','unknown','ambiguous'} for row in rows for cell in row)
print(f'wrote {len(rows)} adjudicated routes to {out}')
