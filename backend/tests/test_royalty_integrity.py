from royalties import royalty_event_document

def test_royalty_event_uses_minor_units_and_immutable_correction_link():
 original=royalty_event_document(tenant_id='a',source='manual',source_reference='import:1',rightsholder_id='artist',split_basis_points=5000,amount='0.30',currency='EUR',period_start='2026-01-01',period_end='2026-01-31')
 correction=royalty_event_document(tenant_id='a',source='manual',source_reference='import:1:correction:1',rightsholder_id='artist',split_basis_points=5000,amount='-0.10',currency='EUR',period_start='2026-01-01',period_end='2026-01-31',corrects_event_id=original['id'])
 assert original['amount_minor']==30 and correction['amount_minor']==-10
 assert correction['corrects_event_id']==original['id']
 assert original['immutable'] and correction['immutable']
 assert original['payload_hash'] != correction['payload_hash']
