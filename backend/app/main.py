from fastapi import FastAPI

from app.core.config import settings
from app.api.routes.health import router as health_router


app = FastAPI(
    title=settings.APP_NAME,
    version=settings.APP_VERSION,
    debug=settings.DEBUG,
)


app.include_router(
    health_router,
    prefix=settings.API_PREFIX,
    tags=["Health"],
)


@app.get("/")
async def root():
    return {
        "message": "Webhook Reliability Workbench API",
        "version": settings.APP_VERSION,
    }