# UnifiedDesk

An independent portfolio-scale omnichannel customer-support platform. UnifiedDesk brings customer conversations into one agent workspace and demonstrates the backend and frontend workflows behind a modern support operation.

> Independent project. Not affiliated with or endorsed by any third-party company.

## Overview

UnifiedDesk combines a realtime support inbox with channel integrations, team routing, configurable automations, an AI-assisted agent workflow, and operational analytics.

## Implemented capabilities

- **Authentication and inbox:** JWT login, conversation search and filters, cursor-paginated message history, assignment, priority, tags, and status updates.
- **Realtime collaboration:** authenticated WebSocket connections, typed events, live inbox updates, and reconnect handling.
- **Channel integration:** Telegram Bot API support for inbound text messages and outbound agent replies, plus a development inbound-message simulator.
- **Team routing:** round-robin and least-loaded assignment strategies that account for agent availability.
- **Automation engine:** configurable rules, conditions, supported actions, dry-run evaluation, and execution logs.
- **AI copilot:** conversation summaries, intent classification, sentiment scoring, and suggested reply drafts. Agents review and send drafts manually.
- **Analytics:** conversation trends, channel distribution, response and resolution metrics, and agent workload.
- **Demo tooling:** synthetic analytics data generation for repeatable local demonstrations.

## Technology

| Area | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2 |
| Persistence | PostgreSQL, SQLAlchemy 2.0 async, Alembic |
| Realtime | Authenticated WebSockets, in-process event manager |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS |
| Frontend state | TanStack Query, Zustand |
| Testing | pytest, HTTPX, TypeScript production build |
| Infrastructure | Docker Compose, GitHub Actions |
| AI | Pluggable provider interface, mock provider by default |

## Architecture

```mermaid
flowchart LR
    A[Telegram / Dev Simulator] --> B[Channel Adapter]
    B --> C[Message Normalization]
    C --> D[(PostgreSQL)]
    D --> E[Automation Engine]
    E --> F[Team Routing]
    F --> G[Realtime Event Manager]
    G --> H[WebSocket Inbox]
    H --> I[Agent Reply]
    I --> J[Message API]
    J --> K[Channel Adapter]
    H --> L[AI Copilot]
    D --> M[Analytics API]
```

Inbound messages are normalized by a channel adapter, persisted, evaluated by the automation and routing services, and broadcast to connected clients. Agent replies are persisted through the API and sent through the relevant channel adapter.

The realtime event manager is intentionally in-process for the current single-instance demo. Its interface can be replaced by a distributed broker when multi-worker deployment is required.

The WebSocket endpoint is `/api/v1/ws`. Browser clients authenticate with a JWT during connection. Use HTTPS/WSS in deployed environments and avoid logging full WebSocket URLs.

## Run locally

### Prerequisites

- Python 3.12
- Node.js 22 or compatible LTS release
- Docker Desktop with Docker Compose

### 1. Configure environment variables

From the repository root:

```powershell
Copy-Item .env.example .env
```

The default AI provider is `mock`, so the demo works without an external AI key. Configure Telegram only if you want to test the real Telegram integration. Never commit `.env`, bot tokens, signing keys, or provider API keys.

### 2. Start PostgreSQL

```powershell
docker compose up -d db
```

### 3. Install dependencies and start the backend

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Set-Location backend
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload
```

API documentation: http://127.0.0.1:8000/docs

### 4. Start the frontend

Open a second terminal at the repository root:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173.

The seeded demo login is:

- Email: `admin@unifieddesk.demo`
- Password: `ChangeMe123!`

If you set a custom `UNIFIEDDESK_DEMO_PASSWORD` before seeding, use that value instead.

## Verify

Run backend tests:

```powershell
Set-Location backend
python -m pytest -q
```

Run the frontend type-check and production build:

```powershell
Set-Location frontend
npm ci
npm run build
```

GitHub Actions runs the backend test suite against PostgreSQL and builds the frontend on pushes and pull requests.

## Optional integrations

- [Telegram channel setup](docs/telegram.md)
- [AI copilot configuration and behavior](docs/ai-copilot.md)
- [Analytics API and demo-data generator](docs/analytics.md)

The mock AI provider is deterministic and intended for local demos and tests; it should not be described as a production LLM. To use the optional Anthropic provider, follow the AI copilot guide and review its data-handling implications before sending conversation content to an external provider.

## Current limitations

- The realtime event manager is in-process; multi-instance fan-out requires a shared broker.
- WhatsApp and Instagram are not connected to live provider APIs in this version.
- Telegram support currently focuses on text messages; media, edits, reactions, and delivery receipts are not implemented.
- AI analysis is synchronous, and the mock provider uses local heuristics rather than an LLM.
- AI-generated replies are drafts only; the system does not automatically send them.
- Demo-data generation is intended for local development and must remain disabled in production.

## Engineering decisions

- Keep routers thin and put business logic in services.
- Separate persistence models from API schemas.
- Validate data at system boundaries and use explicit types.
- Keep external integrations behind small interfaces.
- Make integrations optional for local development and tests.
- Test core behavior without relying on live third-party services.
- Prefer simple, explainable implementations over unnecessary abstractions.
