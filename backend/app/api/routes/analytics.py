from fastapi import APIRouter, Depends, Query
from sqlalchemy.ext.asyncio import AsyncSession

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.analytics import AnalyticsOverview
from app.services.analytics_service import get_analytics_overview

router = APIRouter(prefix="/analytics", tags=["Analytics"])


@router.get("/overview", response_model=AnalyticsOverview)
async def read_analytics_overview(
    days: int = Query(default=30, description="Supported periods: 7, 30, or 90 days"),
    db: AsyncSession = Depends(get_db),
    _current_user: User = Depends(get_current_user),
) -> AnalyticsOverview:
    return await get_analytics_overview(db, period_days=days)
