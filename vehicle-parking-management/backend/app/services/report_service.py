"""
Reporting service: daily, weekly, monthly, and overall revenue reports.
"""

import calendar
from collections import defaultdict
from datetime import date, datetime, time, timedelta, timezone

from sqlalchemy.orm import Session

from app.core.config import get_settings
from app.observability.logging import get_logger
from app.observability.tracing import get_tracer
from app.repositories.parking_session_repository import ParkingSessionRepository
from app.schemas.report import (
    DailyReport,
    DailyReportEntry,
    MonthlyReport,
    RevenueReport,
    WeeklyReport,
)

logger = get_logger(__name__)
tracer = get_tracer(__name__)


class ReportService:
    """Aggregates parking session data into operational and revenue reports."""

    def __init__(self, db: Session) -> None:
        self.db = db
        self.session_repo = ParkingSessionRepository(db)
        self.settings = get_settings()

    def get_daily_report(self, report_date: date) -> DailyReport:
        """Generate an hourly breakdown and summary for a specific date."""
        with tracer.start_as_current_span("report.daily") as span:
            span.set_attribute("report.date", report_date.isoformat())
            stats = self.session_repo.get_daily_stats(report_date)
            hourly = [
                DailyReportEntry(**entry) for entry in stats["hourly_breakdown"]
            ]
            logger.info("Generated daily report", extra={"date": report_date.isoformat()})
            return DailyReport(
                report_date=report_date,
                total_entries=stats["total_entries"],
                total_exits=stats["total_exits"],
                total_revenue=stats["total_revenue"],
                currency=self.settings.fee_currency,
                car_entries=stats["car_entries"],
                bike_entries=stats["bike_entries"],
                hourly_breakdown=hourly,
            )

    def get_weekly_report(self, start_date: date) -> WeeklyReport:
        """Generate a 7-day report starting at start_date."""
        with tracer.start_as_current_span("report.weekly"):
            end_date = start_date + timedelta(days=6)
            start_dt = datetime.combine(start_date, time.min, tzinfo=timezone.utc)
            end_dt = datetime.combine(
                end_date + timedelta(days=1), time.min, tzinfo=timezone.utc
            )

            entries = self.session_repo.get_sessions_by_date_range(start_dt, end_dt)
            exits = self.session_repo.get_completed_sessions_by_exit_range(
                start_dt, end_dt
            )

            car_entries = sum(
                1 for s in entries if s.vehicle and s.vehicle.vehicle_type == "car"
            )
            bike_entries = sum(
                1 for s in entries if s.vehicle and s.vehicle.vehicle_type == "bike"
            )

            daily_rev_map = defaultdict(float)
            total_revenue = 0.0
            for s in exits:
                if s.exit_time:
                    day_key = s.exit_time.date()
                    fee = float(s.fee_amount or 0.0)
                    daily_rev_map[day_key] += fee
                    total_revenue += fee

            daily_revenue = [
                round(daily_rev_map[start_date + timedelta(days=offset)], 2)
                for offset in range(7)
            ]

            logger.info(
                "Generated weekly report",
                extra={"start_date": start_date.isoformat()},
            )
            return WeeklyReport(
                start_date=start_date,
                end_date=end_date,
                total_entries=len(entries),
                total_exits=len(exits),
                total_revenue=round(total_revenue, 2),
                currency=self.settings.fee_currency,
                car_entries=car_entries,
                bike_entries=bike_entries,
                daily_revenue=daily_revenue,
            )

    def get_monthly_report(self, year: int, month: int) -> MonthlyReport:
        """Generate a monthly summary including peak day and average daily revenue."""
        with tracer.start_as_current_span("report.monthly"):
            days_in_month = calendar.monthrange(year, month)[1]
            first_day = date(year, month, 1)
            last_day = date(year, month, days_in_month)

            start_dt = datetime.combine(first_day, time.min, tzinfo=timezone.utc)
            end_dt = datetime.combine(
                last_day + timedelta(days=1), time.min, tzinfo=timezone.utc
            )

            entries = self.session_repo.get_sessions_by_date_range(start_dt, end_dt)
            exits = self.session_repo.get_completed_sessions_by_exit_range(
                start_dt, end_dt
            )

            car_entries = sum(
                1 for s in entries if s.vehicle and s.vehicle.vehicle_type == "car"
            )
            bike_entries = sum(
                1 for s in entries if s.vehicle and s.vehicle.vehicle_type == "bike"
            )

            day_counts: dict[str, int] = defaultdict(int)
            for s in entries:
                day_counts[s.entry_time.date().isoformat()] += 1

            if day_counts:
                peak_day = max(day_counts, key=lambda d: day_counts[d])
                peak_day_entries = day_counts[peak_day]
            else:
                peak_day = first_day.isoformat()
                peak_day_entries = 0

            total_revenue = round(
                sum(float(s.fee_amount or 0.0) for s in exits), 2
            )
            avg_daily_revenue = round(total_revenue / days_in_month, 2)

            logger.info(
                "Generated monthly report",
                extra={"year": year, "month": month},
            )
            return MonthlyReport(
                year=year,
                month=month,
                total_entries=len(entries),
                total_exits=len(exits),
                total_revenue=total_revenue,
                currency=self.settings.fee_currency,
                car_entries=car_entries,
                bike_entries=bike_entries,
                average_daily_revenue=avg_daily_revenue,
                peak_day=peak_day,
                peak_day_entries=peak_day_entries,
            )

    def get_revenue_report(self) -> RevenueReport:
        """Generate an overall revenue summary across all recorded transactions."""
        with tracer.start_as_current_span("report.revenue"):
            stats = self.session_repo.get_revenue_stats()
            return RevenueReport(
                total_revenue=stats["total_revenue"],
                currency=self.settings.fee_currency,
                total_transactions=stats["total_transactions"],
                car_revenue=stats["car_revenue"],
                bike_revenue=stats["bike_revenue"],
                average_fee=stats["average_fee"],
                paid_count=stats["paid_count"],
                pending_count=stats["pending_count"],
            )
