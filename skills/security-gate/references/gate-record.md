# Gate record

Input for `scripts/gate_decision.py`. All data is entered by the reviewer; the script checks completeness and separation of roles, not whether a statement is true.

```json
{
  "artifact_sha256": "<64 hex characters of the reviewed diff or package>",
  "author": "dev-a",
  "reviewer": "sec-b",
  "classes": ["application", "auth"],
  "checks": [
    {"id": "input-validation", "status": "DONE", "evidence": "tests/test_input.py, 12 passed", "artifact_sha256": "<same hash>"},
    {"id": "failure-tests", "status": "DONE", "evidence": "tests/test_denied.py", "artifact_sha256": "<same hash>"},
    {"id": "secrets", "status": "DONE", "evidence": "scanner log 2026-12-22", "artifact_sha256": "<same hash>"},
    {"id": "authorization", "status": "DONE", "evidence": "review note 4", "artifact_sha256": "<same hash>"},
    {"id": "least-privilege", "status": "DONE", "evidence": "review note 5", "artifact_sha256": "<same hash>"}
  ],
  "findings": [
    {"id": "F1", "severity": "LOW", "status": "OPEN", "owner": "dev-a", "due": "2027-01-15"}
  ],
  "specialist_scan": {"requested": false}
}
```

## Required checks per class

| Class | Checks |
|---|---|
| every change | `secrets`, `failure-tests` |
| `application` | `input-validation` |
| `auth` | `authorization`, `least-privilege` |
| `agent` | `input-validation`, `tool-scope`, `authorization`, `egress` |
| `secrets` | `least-privilege` |
| `dependency` | `dependency-review` |
| `deployment` | `exposure`, `rollback`, `least-privilege` |
| `data` | `egress`, `authorization` |

`status` is `DONE`, `NOT_APPLICABLE` (needs a reason in `evidence`), `NOT_RUN` or `NO_ACCESS`.

## Result

| Situation | Result |
|---|---|
| malformed record, missing or unproven check, stale hash, author reviews own change | `BLOCK` |
| open `CRITICAL`, `HIGH` or `MEDIUM` finding, or a risk accepted by the author or without reason | `BLOCK` |
| specialist scan requested but not run on this artifact | `NOT SCANNED` |
| only `LOW` findings with owner and due date, or a validly accepted risk | `PASS WITH FOLLOW-UP` |
| nothing left | `PASS` |

`CRITICAL` and `HIGH` findings cannot be accepted here; fix them or change the scope.

## Resume

Keep the record next to the review. Every check carries the hash it was done for. After an edit only the checks with the old hash return as open, so an interrupted review continues where it stopped and never inherits proof for changed code.
