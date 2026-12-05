# UnifiedDesk

An independent portfolio project exploring the foundations of an omnichannel customer-support platform.

> This repository is a work in progress. The default branch currently contains the initial FastAPI scaffold; the broader inbox implementation is being developed in the feature branches.

## Current status

The `main` branch currently includes:

- A FastAPI application entry point.
- Environment-based application settings.
- A health-check endpoint.
- A basic pytest test for the health endpoint.

The database-backed inbox, realtime workflow, channel integrations, and frontend are not part of this branch snapshot yet.

## Technology

- Python 3.12
- FastAPI
- Pydantic Settings
- pytest and HTTPX

## Run locally

From the repository root:

```powershell
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Set-Location backend
uvicorn app.main:app --reload
```

Open the API documentation at http://127.0.0.1:8000/docs.

## Run tests

From the repository root:

```powershell
Set-Location backend
python -m pytest
```

## Configuration and security

Application settings are loaded from environment variables. Use a local `.env` file for development-specific values and never commit credentials, API tokens, or production secrets.

The default signing key is intended for local development only. Replace it with a strong secret before deploying the application.

## Engineering direction

The project is being developed around a few consistent principles:

- Keep API route handlers thin and place business logic in services.
- Separate persistence models from request and response schemas.
- Validate data at system boundaries and use explicit types.
- Keep external integrations behind small interfaces.
- Test core behavior without depending on live third-party services.
- Prefer readable, maintainable implementations over unnecessary abstractions.
