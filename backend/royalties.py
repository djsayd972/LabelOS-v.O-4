"""Immutable royalty accounting primitives; no DSP integration is implied."""
import hashlib
import json
import uuid
from datetime import datetime, timezone
from money import to_minor_units
from pymongo.errors import DuplicateKeyError


def royalty_event_document(*, tenant_id, source, source_reference, rightsholder_id, split_basis_points, amount, currency, period_start, period_end, corrects_event_id=None):
    if not 0 <= split_basis_points <= 10_000:
        raise ValueError("split_basis_points must be between 0 and 10000")
    amount_minor = to_minor_units(amount, currency)
    payload = {"tenant_id": tenant_id, "source": source, "source_reference": source_reference, "rightsholder_id": rightsholder_id, "split_basis_points": split_basis_points, "amount_minor": amount_minor, "currency": currency.upper(), "period_start": period_start, "period_end": period_end, "corrects_event_id": corrects_event_id}
    return {"id": str(uuid.uuid4()), **payload, "payload_hash": hashlib.sha256(json.dumps(payload, sort_keys=True).encode()).hexdigest(), "created_at": datetime.now(timezone.utc).isoformat(), "immutable": True, "capability_status": "ingestion_only_no_statements_or_payouts"}


class RoyaltyLedger:
    def __init__(self, db): self.db = db

    async def ingest(self, document):
        try:
            await self.db.royalty_events.insert_one(document.copy())
            return {"status": "created", "event_id": document["id"]}
        except DuplicateKeyError:
            existing = await self.db.royalty_events.find_one({"tenant_id": document["tenant_id"], "source": document["source"], "source_reference": document["source_reference"]}, {"_id": 0})
            if not existing or existing.get("payload_hash") != document["payload_hash"]:
                raise ValueError("royalty source reference conflicts with different immutable data")
            return {"status": "duplicate", "event_id": existing["id"]}

    async def correct(self, original, *, source_reference, amount):
        correction = royalty_event_document(tenant_id=original["tenant_id"], source=original["source"], source_reference=source_reference, rightsholder_id=original["rightsholder_id"], split_basis_points=original["split_basis_points"], amount=amount, currency=original["currency"], period_start=original["period_start"], period_end=original["period_end"], corrects_event_id=original["id"])
        return await self.ingest(correction)
