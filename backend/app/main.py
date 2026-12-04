from fastapi import FastAPI

from app.api.routes.ai import router as ai_router
from app.api.routes.analytics import router as analytics_router
from app.api.routes.auth import router as auth_router
from app.api.routes.automations import router as automations_router
from app.api.routes.conversations import router as conversations_router
from app.api.routes.dev import router as dev_router
from app.api.routes.health import router as health_router
from app.api.routes.messages import router as messages_router
from app.api.routes.realtime import router as realtime_router
from app.api.routes.routing import router as routing_router
from app.api.routes.webhooks import router as webhooks_router
from app.core.config import settings

app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)

app.include_router(
    auth_router,
    prefix=settings.API_PREFIX,
    tags=["Authentication"],
)

app.include_router(
    analytics_router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    ai_router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    automations_router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    conversations_router,
    prefix=settings.API_PREFIX,
    tags=["Conversations"],
)

app.include_router(
    messages_router,
    prefix=settings.API_PREFIX,
    tags=["Messages"],
)

app.include_router(
    dev_router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    realtime_router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    routing_router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    webhooks_router,
    prefix=settings.API_PREFIX,
)

app.include_router(
    health_router,
    prefix=settings.API_PREFIX,
    tags=["Health"],
)


@app.get("/", tags=["Root"])
async def root() -> dict[str, str]:
    return {
        "message": f"{settings.APP_NAME} API",
        "version": settings.APP_VERSION,
    }
