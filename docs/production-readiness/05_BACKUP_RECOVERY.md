# Backup, Recovery, and Restore Drill — Final Execution Gate

The guarded `scripts/backup_restore_drill.py` refuses non-`*_restore_drill` databases, creates synthetic Tenant A/Tenant B records and a compound unique index, runs `mongodump`, drops the collection, runs `mongorestore --drop`, verifies exact records, verifies tenant-filtered readability, verifies the unique index, prints evidence, and cleans up.

The isolated backend gate image installs `mongodump` and `mongorestore`; `ops/launch-gate/run.sh` invokes the drill against MongoDB 7 after tests.

Executed host command:

```bash
python scripts/backup_restore_drill.py --uri mongodb://localhost:27017 --database labelos_restore_drill
```

Result: **BLOCKED / NOT PROVEN** — host PyMongo, MongoDB, and database tools are unavailable. The composed equivalent was attempted but Docker is not installed. No recovery pass is claimed.
