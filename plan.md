# Exposure Service Stage 1 Implementation Plan

## Objective
Implement Stage 1 of the Exposure service in `stage-1/`, adhering strictly to `/tmp/starfield/challenges/exposure/spec/stage-1.md`.

## Architecture

```arch
{
  "kind": "layered",
  "title": "Exposure Service Architecture",
  "layers": [
    {
      "id": "api",
      "title": "HTTP API Layer",
      "items": [
        { "id": "router", "label": "HTTP Router & Auth Middleware" },
        { "id": "idempotency", "label": "Idempotency & Stale Time Filter" }
      ]
    },
    {
      "id": "logic",
      "title": "Core Engine",
      "items": [
        { "id": "domain_rules", "label": "Releases, Advisories, Scans, Exposures, Plans & Risk Weight" }
      ]
    },
    {
      "id": "storage",
      "title": "Persistence",
      "items": [
        { "id": "sqlite_store", "label": "SQLite Database (Crash-safe)" }
      ]
    }
  ],
  "flows": [
    { "from": "api", "to": "logic", "label": "Validated Requests" },
    { "from": "logic", "to": "storage", "label": "Persistent State & Export/Import" }
  ]
}
```

## Work Items

1. **Core Domain & Storage (`stage-1/`)**: Implement versions, ranges, days, tokens, releases, advisories, deployments, scans, changes, exposures calculation, risk calculation, planning engine (rules 3 & 4), idempotency, stale time checks, and state export/import (`/_test/export`, `/_test/import`, `/_test/reset`).
2. **HTTP Server & Docker (`stage-1/`)**: Implement HTTP API endpoints as specified in spec, auth handling, error shapes (`401`, `403`, `404`, `409`, `422`), Dockerfile, and `RUN.md`.
3. **Independent Verification**: Auditor verifies behavior and test suite.

Components: router, idempotency, domain_rules, sqlite_store
