# Case record for `scripts/case_gate.py`

The machine-readable form of [case-intake.md](case-intake.md). Never enter credentials, source identities or sensitive raw data.

```json
{
  "case_id": "demo-1",
  "scope_version": "1",
  "question": "Did office X award contract Y without a tender?",
  "public_interest": "Use of public money; the register alone does not answer it.",
  "subject": {"name": "Office X", "discriminators": ["official identifier 123"]},
  "jurisdictions": ["AT"],
  "authority": {"type": "editor-commission", "reference": "commission of 2026-12-01"},
  "in_bounds": ["tender notices 2024 to 2026"],
  "out_of_bounds": ["private accounts", "family members"],
  "methods": ["official-register", "archive"],
  "risks": ["defamation"],
  "review_triggers": [],
  "retention": {"access_owner": "editor-a", "delete_on": "2099-12-31"},
  "roles": {"investigator": "reporter-b", "editor": "editor-a"},
  "approvals": [{"role": "editor", "by": "editor-a", "date": "2026-12-02", "decision": "APPROVED", "scope_version": "1"}],
  "stop_conditions": ["identity uncertain", "sensitive data found"],
  "access": [{"source": "tender register", "status": "AVAILABLE"}],
  "plan": [{"step": "check register", "status": "OPEN", "scope_version": "1"}]
}
```

| Field | Values |
|---|---|
| `authority.type` | `editor-commission`, `own-asset`, `written-order`, `legal-mandate` |
| passive `methods` | `search-index`, `official-register`, `archive`, `public-institutional-data`, `media-verification`, `certificate-transparency`, `on-record-question` |
| `methods` for named targets only | `exposure-search`, `secret-scan`, `dns-probe`, `http-probe` |
| `methods` that end the case | `credential-use`, `live-key-verification`, `login-bypass`, `false-persona`, `leak-purchase`, `leak-download`, `location-tracking` |
| `review_triggers` | `minor-or-vulnerable`, `special-category-data`, `private-location-or-routine`, `leak-material`, `confidential-source`, `criminal-allegation`, `conflict-or-authoritarian`, `cross-border-transfer`, `serious-safety-or-reputation-harm` |

- **Named targets:** also give `targets`, `authorised_targets` (for example `example.org` or `github.com/example-org`) and `authority.valid_until`. Only `own-asset` and `written-order` count.
- **Roles:** the investigator can be neither editor nor legal reviewer of the own case. Any review trigger also needs an approved `legal` role.
- **No access:** a source with another status than `AVAILABLE` needs `missing`, for example "login required". It is listed and does not count as a negative finding.
- **Publication:** add `claims` with `id`, `text`, `kind` (`fact`, `corroborated-fact`, `inference`, `allegation`), `sources`, `adverse` and, for adverse claims, `response`.
- **Resume:** raise `scope_version` whenever question, subject, methods or targets change. Old approvals and finished steps then no longer count.
