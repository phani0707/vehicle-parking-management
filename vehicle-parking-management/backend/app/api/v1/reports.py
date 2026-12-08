"""
Reporting routes: daily, weekly, monthly, and revenue summaries.
"""

from datetime import date, datetime, timezone
from typing import Optional

from fastapi import APIRouter, Depends, Query
from sqlalchemy.orm import Session

from app.api.deps import get_current_user, get_db
from app.models.user import User
from app.schemas.report import DailyReport, MonthlyReport, RevenueReport, WeeklyReport
from app.services.report_service import ReportService

router = APIRouter(prefix="/reports", tags=["Reports"])


@router.get("/daily", response_model=DailyReport)
def daily_report(
    report_date: Optional[date] = Query(default=None),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> DailyReport:
    """Get daily parking entries, exits, and revenue breakdown."""
    target_date = report_date or datetime.now(timezone.utc).date()
    return ReportService(db).get_daily_report(target_date)


@router.get("/weekly", response_model=WeeklyReport)
def weekly_report(
    start_date: date = Query(...),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> WeeklyReport:
    """Get a 7-day parking summary starting from start_date."""
    return ReportService(db).get_weekly_report(start_date)


@router.get("/monthly", response_model=MonthlyReport)
def monthly_report(
    year: int = Query(..., ge=2000, le=2100),
    month: int = Query(..., ge=1, le=12),
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> MonthlyReport:
    """Get a monthly parking summary including peak day and average daily revenue."""
    return ReportService(db).get_monthly_report(year, month)


@router.get("/revenue", response_model=RevenueReport)
def revenue_report(
    db: Session = Depends(get_db),
    _: User = Depends(get_current_user),
) -> RevenueReport:
    """Get overall parking revenue breakdown across cars and bikes."""
    return ReportService(db).get_revenue_report()
