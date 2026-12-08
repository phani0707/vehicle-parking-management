"""
Report schemas: daily, weekly, monthly summaries.
"""

from datetime import date, datetime
from typing import List

from pydantic import BaseModel


class DailyReportEntry(BaseModel):
    """Single-hour breakdown within a daily report."""

    hour: int
    entries: int
    exits: int
    revenue: float


class DailyReport(BaseModel):
    """Daily parking summary."""

    report_date: date
    total_entries: int
    total_exits: int
    total_revenue: float
    currency: str
    car_entries: int
    bike_entries: int
    hourly_breakdown: List[DailyReportEntry]


class WeeklyReport(BaseModel):
    """Weekly parking summary."""

    start_date: date
    end_date: date
    total_entries: int
    total_exits: int
    total_revenue: float
    currency: str
    car_entries: int
    bike_entries: int
    daily_revenue: List[float]  # revenue per day, Mon–Sun


class MonthlyReport(BaseModel):
    """Monthly parking summary."""

    year: int
    month: int
    total_entries: int
    total_exits: int
    total_revenue: float
    currency: str
    car_entries: int
    bike_entries: int
    average_daily_revenue: float
    peak_day: str  # date string of busiest day
    peak_day_entries: int


class RevenueReport(BaseModel):
    """Revenue summary across a date range."""

    total_revenue: float
    currency: str
    total_transactions: int
    car_revenue: float
    bike_revenue: float
    average_fee: float
    paid_count: int
    pending_count: int
