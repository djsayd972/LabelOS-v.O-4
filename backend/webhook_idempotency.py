"""Atomic, retryable webhook event claims."""
from datetime import datetime, timezone
from pymongo import ReturnDocument
from pymongo.errors import DuplicateKeyError


def now(): return datetime.now(timezone.utc).isoformat()


class WebhookClaimStore:
    def __init__(self, collection): self.collection = collection

    async def claim(self, event_id: str, payload_hash: str) -> str:
        document = {"stripe_event_id": event_id, "payload_hash": payload_hash, "status": "processing", "attempts": 1, "claimed_at": now(), "created_at": now()}
        try:
            await self.collection.insert_one(document)
            return "claimed"
        except DuplicateKeyError:
            existing = await self.collection.find_one({"stripe_event_id": event_id})
            if existing.get("payload_hash") != payload_hash:
                raise ValueError("provider event ID reused with different payload")
            if existing.get("status") == "processed": return "duplicate"
            reclaimed = await self.collection.find_one_and_update(
                {"stripe_event_id": event_id, "status": "failed"},
                {"$set": {"status": "processing", "claimed_at": now()}, "$inc": {"attempts": 1}},
                return_document=ReturnDocument.AFTER,
            )
            return "claimed" if reclaimed else "in_progress"

    async def complete(self, event_id: str, actions: list[str]) -> None:
        result = await self.collection.update_one({"stripe_event_id": event_id, "status": "processing"}, {"$set": {"status": "processed", "processed": True, "processed_at": now(), "actions_taken": actions}})
        if result.modified_count != 1: raise RuntimeError("webhook claim was lost")

    async def fail(self, event_id: str, error_code: str) -> None:
        await self.collection.update_one({"stripe_event_id": event_id, "status": "processing"}, {"$set": {"status": "failed", "processed": False, "failed_at": now(), "error_code": error_code}})
