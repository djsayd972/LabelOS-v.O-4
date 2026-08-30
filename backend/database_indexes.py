"""Idempotent database constraints required for production integrity."""
from pymongo import ASCENDING
from app_config import is_production_like

INDEX_SPECS = {
    "users": [([("email", ASCENDING)], {"unique": True, "name": "uq_users_email"})],
    "sessions": [([("session_id", ASCENDING)], {"unique": True, "name": "uq_sessions_id"})],
    "stripe_events": [([("stripe_event_id", ASCENDING)], {"unique": True, "name": "uq_stripe_event_id"})],
    "royalty_events": [([("tenant_id", ASCENDING), ("source", ASCENDING), ("source_reference", ASCENDING)], {"unique": True, "name": "uq_royalty_import"})],
    "royalty_statements": [([("tenant_id", ASCENDING), ("statement_id", ASCENDING)], {"unique": True, "name": "uq_royalty_statement"})],
    "idempotency_keys": [([("tenant_id", ASCENDING), ("key", ASCENDING), ("operation", ASCENDING)], {"unique": True, "name": "uq_idempotency_operation"})],
    "releases": [([("tenant_id", ASCENDING), ("upc", ASCENDING)], {"unique": True, "sparse": True, "name": "uq_release_upc"})],
    "tracks": [([("tenant_id", ASCENDING), ("isrc", ASCENDING)], {"unique": True, "sparse": True, "name": "uq_track_isrc"})],
}

async def ensure_database_indexes(db) -> None:
    if is_production_like():
        legacy_checks = {
            "finance_budgets": {"total_amount": {"$exists": True}, "total_amount_minor": {"$exists": False}},
            "finance_expenses": {"amount": {"$exists": True}, "amount_minor": {"$exists": False}},
            "finance_revenues": {"amount": {"$exists": True}, "amount_minor": {"$exists": False}},
        }
        for collection_name, query in legacy_checks.items():
            if await db[collection_name].count_documents(query, limit=1):
                raise RuntimeError(
                    f"legacy monetary records remain in {collection_name}; "
                    "run scripts/migrate_money_to_minor_units.py and reconcile before startup"
                )
    for collection_name, specs in INDEX_SPECS.items():
        collection = db[collection_name]
        for keys, options in specs:
            await collection.create_index(keys, **options)
