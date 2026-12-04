# UnifiedDesk

UnifiedDesk is an independent portfolio-scale omnichannel customer-communication platform. It brings customer conversations from multiple channels into one agent workspace and demonstrates the backend and frontend workflows behind a modern support operation.

> Independent portfolio project. It is not affiliated with or branded by Connexease.

## Current working features

- JWT login with seeded demo users.
- Conversation list with status, channel, and search filters.
- Conversation detail and cursor-paginated message history.
- Agent replies persisted through the API.
- Conversation assignment, status, priority, and tag updates.
- Authenticated WebSocket endpoint with typed realtime events.
- In-process event fan-out for message and conversation changes.
- Simulated inbound customer messages for end-to-end inbox demonstrations.
- React three-pane inbox with live refresh, reconnection, typing events, and responsive layout.
- Telegram Bot API integration for inbound messages and outbound agent replies.
- Team-based automatic routing with round-robin and least-loaded strategies.
- Configurable automation rules, supported actions, dry-run evaluation, and execution logs.
- AI copilot with summaries, intent classification, sentiment scoring, and human-reviewed reply drafts.
- Operations analytics dashboard with conversation trends, response/resolution times, channel mix, and agent workload.

## Technology

| Area | Technology |
|---|---|
| Backend | Python 3.12, FastAPI, Pydantic v2 |
| Persistence | PostgreSQL, SQLAlchemy 2.0 async, Alembic |
| Realtime | Authenticated WebSockets, in-process pub/sub |
| Frontend | React 18, TypeScript, Vite, Tailwind CSS |
| Frontend state | TanStack Query, Zustand |
| Testing | pytest, HTTPX, TypeScript production build |
| Local infrastructure | Docker Compose |

## Architecture

Inbound channel messages are normalized into the internal message model, persisted, and published to connected inbox clients over WebSockets. Agent replies are persisted through the message API and broadcast to connected clients. The initial event manager is deliberately in-process; its small interface can later be replaced with Redis when running multiple API workers.

The WebSocket endpoint is `/api/v1/ws`. The browser authenticates with the existing JWT as a connection query parameter because the browser WebSocket API does not expose a standard way to set arbitrary authorization headers. Use HTTPS/WSS in deployed environments and avoid logging full WebSocket URLs.

The development-only inbound simulator is `POST /api/v1/dev/simulate-inbound`. It requires an authenticated user and accepts a conversation ID plus message content.

## Run locally

### 1. Start PostgreSQL

From the repository root:

```powershell
docker compose up -d db
```

### 2. Start the backend

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Set-Location backend
alembic upgrade head
python -m app.db.seed
uvicorn app.main:app --reload
```

API docs: http://127.0.0.1:8000/docs

### 3. Start the frontend

Open a second PowerShell terminal from the repository root:

```powershell
Set-Location frontend
npm install
npm run dev
```

Open http://127.0.0.1:5173. Vite proxies REST and WebSocket requests to the local API at http://127.0.0.1:8000.

The login screen is prefilled with `admin@unifieddesk.demo` and `ChangeMe123!`. If you seeded with a custom `UNIFIEDDESK_DEMO_PASSWORD`, use that password instead.

## Verify

Backend:

```powershell
Set-Location backend
python -m pytest
```

Frontend:

```powershell
Set-Location frontend
npm run build
```

## Delivery milestones

1. **Foundation:** repository structure, PostgreSQL, SQLAlchemy models, migrations, seeded demo data, JWT authentication, REST endpoints, and tests.
2. **Realtime inbox:** React three-pane inbox, WebSocket events, and simulated inbound/outbound messages.
3. **Telegram:** real inbound messages and agent replies delivered through the Telegram Bot API.
4. **Routing and automation:** agent assignment strategies, rule evaluation, actions, and execution logs.
5. **AI copilot:** reply suggestions, intent, sentiment, summaries, and human handoff. See [AI copilot setup](docs/ai-copilot.md).
6. **Analytics and demo tooling:** operational dashboard and traffic simulator.
7. **Polish:** CI, architecture diagram, screenshots, setup guide, core test coverage, and a concise demo script.

## Interview preparation

See the [technical demo and interview guide](docs/interview-guide.md) for the architecture overview, 5–7 minute demo sequence, implementation trade-offs, limitations, and likely technical questions.

## Engineering principles

- Keep routers thin; put business rules in services.
- Separate persistence concerns from API schemas.
- Use explicit types and validation at system boundaries.
- Keep channel-specific behavior behind adapter interfaces.
- Keep external integrations optional for local development and tests.
- Test core behavior independently of network services.
- Prefer readable, explainable implementations over unnecessary abstractions.


## Telegram channel integration

The Telegram Bot API adapter supports inbound customer text messages, outbound agent replies, local long polling, and secret-validated webhooks. See [Telegram integration setup](docs/telegram.md) for configuration and run instructions.


## Analytics dashboard

The authenticated dashboard is available from the workspace sidebar and at `GET /api/v1/analytics/overview?days=30`. Supported reporting windows are 7, 30, and 90 days. Metrics are calculated from stored conversations and messages; averages exclude conversations without the timestamps required for each metric.

## Local analytics demo data

The demo-data generator creates tagged customers, conversations, and messages for the dashboard. It does not call external channel APIs.

1. Copy `.env.example` to the repository-root `.env` if you have not already done so.
2. Keep `ENABLE_DEMO_TOOLS=true` only in your local development environment.
3. Start PostgreSQL and run the normal database seed command so online demo agents exist.
4. From the backend directory, run:

```powershell
python -m scripts.generate_demo_analytics --count 60
```

To replace the previously generated analytics dataset:

```powershell
python -m scripts.generate_demo_analytics --count 60 --reset
```

The script refuses to run unless `ENABLE_DEMO_TOOLS=true`. Generated customers and conversations are tagged `analytics-demo`; do not enable demo tooling in a production deployment.
