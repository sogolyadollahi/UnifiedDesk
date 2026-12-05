# UnifiedDesk

An independent portfolio-scale omnichannel customer-support platform. UnifiedDesk brings customer conversations into one agent workspace and demonstrates the backend and frontend workflows behind a modern support operation.

> Independent project. Not affiliated with or endorsed by any third-party company.

## Implemented in this branch

- JWT authentication with seeded demo users.
- Conversation list with status, channel, and search filters.
- Conversation details and cursor-paginated message history.
- Agent replies persisted through the API.
- Conversation assignment, status, priority, and tag updates.
- Authenticated WebSocket endpoint with typed realtime events.
- In-process event fan-out for message and conversation changes.
- Simulated inbound customer messages for end-to-end inbox demonstrations.
- React three-pane inbox with live updates, reconnection, typing events, and responsive layout.
- Telegram Bot API integration for inbound text messages and outbound agent replies.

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

Inbound channel messages are normalized into the internal message model, persisted, and broadcast to connected inbox clients over WebSockets. Agent replies are persisted through the message API and delivered to connected clients. The event manager is intentionally in-process for the current single-instance demo; its interface can be replaced by a distributed broker when multi-worker deployment is required.

The WebSocket endpoint is `/api/v1/ws`. Browser clients authenticate using the existing JWT during connection. Use HTTPS/WSS in deployed environments and avoid logging full WebSocket URLs.

The development-only inbound simulator is `POST /api/v1/dev/simulate-inbound`. It requires an authenticated user and accepts a conversation ID plus message content.

## Run locally

### Prerequisites

- Python 3.12
- Node.js (LTS)
- Docker Desktop with Docker Compose

### 1. Configure the environment

From the repository root:

```powershell
Copy-Item .env.example .env
```

Review the local values before starting the services. The sample signing key and database password are for local development only.

### 2. Start PostgreSQL

```powershell
docker compose up -d db
```

### 3. Start the backend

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

The login screen is prefilled with `admin@unifieddesk.demo` and `ChangeMe123!`. If you seeded with a custom `UNIFIEDDESK_DEMO_PASSWORD`, use that password instead.

## Verify

Backend tests:

```powershell
Set-Location backend
python -m pytest
```

Frontend type-check and production build:

```powershell
Set-Location frontend
npm run build
```

## Telegram integration

The Telegram adapter supports inbound customer text messages, outbound agent replies, local long polling, and secret-validated webhooks. See [Telegram setup](docs/telegram.md) for configuration and run instructions.

## Current limitations

- The realtime event manager is in-process and intended for a single API instance.
- The development simulator is not a production channel integration.
- Telegram media, edits, reactions, and delivery receipts are not implemented.
- This branch does not yet include the routing/automation, AI copilot, or analytics work developed in the next feature branch.

## Engineering principles

- Keep routers thin and business logic in services.
- Separate persistence models from API schemas.
- Use explicit types and validation at system boundaries.
- Keep channel-specific behavior behind adapter interfaces.
- Keep external integrations optional in tests and local development.
- Test core behavior independently of network services.
