# EXPORT_CERTIFIED_SPEC.md — LCX (LabelOS Certified Export) Specification

## Overview

LCX (LabelOS Certified Export) produces integrity-sealed export bundles suitable for:
- **Lawyers** (contract verification)
- **Collecting Societies** (SACEM, SABAM, SCPP)
- **DSP Partners** (delivery verification)
- **Auditors** (compliance checks)

## Integrity Tiers

| Tier | Name | Verification | Use Case |
|------|------|--------------|----------|
| **A** | Hash-Sealed | SHA-256 + Merkle Tree | Standard exports |
| **B** | Signature-Sealed | Tier A + RSA/Ed25519 signature | Legal submissions |

## Bundle Structure

```
lcx_{export_id}.zip/
├── manifest.json           # Source of truth
├── index.html              # Offline verification tool
├── human/
│   └── summary.html        # Human-readable summary
├── machine/
│   ├── entities.jsonl      # All entities (JSONL format)
│   ├── events.jsonl        # Event/audit trail
│   └── mappings.json       # Field descriptions
├── proofs/
│   ├── digests.json        # SHA-256 per file
│   ├── merkle_root.txt     # Root hash
│   └── audit_chain.jsonl   # Immutable audit trail
└── attachments/            # (optional) Document files
```

## Manifest Schema

```json
{
  "export_id": "550e8400-e29b-41d4-a716-446655440000",
  "generated_at": "2026-02-12T17:00:00.000Z",
  "labelos_version": "3.0.0",
  "export_type": "contract_pack",
  "mode": "legal_partner",
  "tenant_id": "82768f08-a031-417e-9857-18481bd99e69",
  "tenant_name": "Label Example",
  "scope": {
    "date_from": "2025-01-01",
    "date_to": "2026-01-01",
    "entity_ids": null,
    "include_attachments": false,
    "include_audit_trail": true
  },
  "files": [
    {
      "path": "machine/entities.jsonl",
      "sha256": "a3b8f2...",
      "size_bytes": 15234,
      "content_type": "application/json"
    }
  ],
  "merkle_root": "f4c8e1a2b3d4...",
  "integrity_tier": "A",
  "signature": null
}
```

## Export Types

| Type | Content | Use Case |
|------|---------|----------|
| `contract_pack` | Contracts + parties | Legal verification |
| `work_registration` | Works + artists + rights holders | SACEM/SABAM registration |
| `finance_pack` | Budgets + expenses + revenues | Financial audit |
| `artist_portfolio` | Artist data + discography | Artist management |
| `project_dossier` | Project + tasks + documents | Project audit |
| `audit_trail` | Immutable audit logs | Compliance audit |
| `full_tenant` | Complete workspace export | Backup / Migration |

## Redaction Modes

| Mode | Redacted Fields | Use Case |
|------|-----------------|----------|
| `full_internal` | None | Internal backup |
| `legal_partner` | IBAN, bank details, SSN | Legal partners |
| `collecting_society` | Email, phone, address, financial | SACEM/SABAM |
| `dsp_partner` | All PII + contract values | DSP delivery |
| `public_audit` | Maximum redaction | Public disclosure |

### Redacted Fields by Mode

```
full_internal:        []
legal_partner:        [iban, bic, bank_account, ssn, tax_id]
collecting_society:   [email, phone, address, iban, bic, bank_account, ssn, tax_id, internal_notes]
dsp_partner:          [email, phone, address, iban, bic, bank_account, ssn, tax_id, internal_notes, contract_value, royalty_rate]
public_audit:         [email, phone, address, iban, bic, bank_account, ssn, tax_id, internal_notes, contract_value, royalty_rate, legal_name, birth_date, nationality]
```

## Merkle Tree Algorithm

```python
def compute_merkle_root(files: List[Tuple[path, hash]]) -> str:
    # 1. Sort files by path (determinism)
    sorted_files = sorted(files, key=lambda x: x[0])
    
    # 2. Extract hashes
    hashes = [h for _, h in sorted_files]
    
    # 3. Build tree bottom-up
    while len(hashes) > 1:
        next_level = []
        for i in range(0, len(hashes), 2):
            left = hashes[i]
            right = hashes[i+1] if i+1 < len(hashes) else left
            combined = sha256(left + right)
            next_level.append(combined)
        hashes = next_level
    
    return hashes[0]
```

## API Endpoints

### Create Export
```
POST /api/exports
Authorization: Bearer <token>
Content-Type: application/json

{
  "export_type": "contract_pack",
  "mode": "legal_partner",
  "date_from": "2025-01-01",
  "date_to": "2026-01-01",
  "include_attachments": false,
  "include_audit_trail": true
}
```

### Get Export Status
```
GET /api/exports/{export_id}
Authorization: Bearer <token>

Response:
{
  "export_id": "...",
  "status": "completed",
  "merkle_root": "...",
  "download_url": "/api/exports/.../download"
}
```

### Download Bundle
```
GET /api/exports/{export_id}/download
Authorization: Bearer <token>

Response: application/zip
```

### Verify Integrity
```
POST /api/exports/{export_id}/verify
Authorization: Bearer <token>

Response:
{
  "valid": true,
  "merkle_root_match": true,
  "files_verified": 5,
  "files_failed": []
}
```

## Verification Process

### Offline (index.html)

1. Open `index.html` in browser
2. Click "Verify Integrity"
3. JavaScript computes SHA-256 of each file
4. Rebuilds Merkle tree
5. Compares against manifest

### Server-side

1. Call `POST /api/exports/{id}/verify`
2. Server re-reads ZIP file
3. Verifies each file hash
4. Recomputes Merkle root
5. Returns verification result

## Security Invariants

1. **Tenant Isolation**: Exports only include data from the requesting tenant
2. **RBAC Enforcement**: Only LABEL_ADMIN+ can create exports
3. **Immutability**: Audit trail in bundle is append-only copy
4. **Determinism**: Same input data produces same Merkle root
5. **Tamper Detection**: Any modification invalidates verification

## Examples

### Creating a Contract Pack Export

```bash
curl -X POST https://labelos.io/api/exports \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "export_type": "contract_pack",
    "mode": "legal_partner",
    "include_audit_trail": true
  }'
```

### SACEM Work Registration

```bash
curl -X POST https://labelos.io/api/exports \
  -H "Authorization: Bearer $TOKEN" \
  -H "Content-Type: application/json" \
  -d '{
    "export_type": "work_registration",
    "mode": "collecting_society",
    "date_from": "2025-01-01"
  }'
```

## Error Handling

| Error | HTTP Code | Description |
|-------|-----------|-------------|
| `Export not found` | 404 | Invalid export_id or tenant mismatch |
| `Export not completed` | 400 | Job still processing or failed |
| `Admin required` | 403 | User lacks export permission |
| `Bundle file not found` | 404 | ZIP file expired or deleted |

## Retention Policy

- Export jobs retained: **30 days**
- Bundle files retained: **7 days**
- After expiration: Status changes to `expired`, file deleted

## Compliance Notes

- **GDPR**: PII redaction modes ensure compliance
- **SOX**: Immutable audit trail included
- **SACEM/SABAM**: Work registration format compatible
- **Legal**: Hash-sealed bundles admissible as evidence

---

*LCX Specification v1.0 — LabelOS Certified Export System*
