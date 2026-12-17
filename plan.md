# Exposure Service Stage 1 - Plan

## Architecture Diagram

```arch
{
  "kind": "layered",
  "title": "Exposure Service Architecture - Stage 1",
  "layers": [
    {
      "id": "clients",
      "title": "Clients",
      "items": [
        { "id": "feed", "label": "Feed" },
        { "id": "scanner", "label": "Scanner" },
        { "id": "team", "label": "Team" },
        { "id": "ops", "label": "Ops" }
      ]
    },
    {
      "id": "service",
      "title": "Exposure Service",
      "items": [
        { "id": "api", "label": "HTTP API (stage-1/)" },
        { "id": "engine", "label": "Exposure & Plan Engine" }
      ]
    },
    {
      "id": "storage",
      "title": "Storage",
      "items": [
        { "id": "persistence", "label": "Durable State Store" }
      ]
    }
  ],
  "flows": [
    { "from": "clients", "to": "service", "label": "HTTPS / Bearer Token" },
    { "from": "service", "to": "storage", "label": "Filesystem State" }
  ]
}
```

## Work Items & Roadmap

1. **Stage 1 Implementation** (`@a7med851/implementer`)
   - **Scope:** Build the complete Exposure service in `stage-1/`: source code, `Dockerfile`, and `RUN.md` that builds and starts it with no manual steps. Implement all required endpoints (`/health`, `/_test/reset`, `POST /tokens`, `POST /releases`, `POST /advisories`, `POST /advisories/{id}/exploited`, `POST /deployments/{id}/scans`, `GET /deployments/{id}`, `POST /deployments/{id}/changes`, `GET /exposures`, `POST /plans`, `GET /summary`), validation, token roles, stale day checks (`409 stale_time`), exposure calculations, risk calculations, and plan slot selection.
   - **Acceptance Check:** Passes all functional requirements, builds via `Dockerfile`, starts via `RUN.md`, and survives container restart.
2. **Auditor Verification** (`@a7med851/auditor`)
   - **Scope:** Independently verify the Implementer's revision using `/tmp/gate.sh` and test suite.
   - **Acceptance Check:** `/tmp/gate.sh` passes successfully on the committed revision.
