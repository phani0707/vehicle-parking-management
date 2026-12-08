import React, { useCallback, useEffect, useState } from 'react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import ErrorAlert from '../components/common/ErrorAlert';
import LoadingSpinner from '../components/common/LoadingSpinner';
import StatsCard from '../components/dashboard/StatsCard';
import { recordPagePerformance } from '../observability/tracing';
import {
  getDailyReport,
  getMonthlyReport,
  getRevenueReport,
  getWeeklyReport,
} from '../services/reportService';
import { formatCurrency } from '../utils/formatters';

function getTodayIso() {
  return new Date().toISOString().slice(0, 10);
}

function getWeekStartIso() {
  const d = new Date();
  d.setDate(d.getDate() - 6);
  return d.toISOString().slice(0, 10);
}

export default function ReportsPage() {
  const now = new Date();
  const [selectedDate, setSelectedDate] = useState(getTodayIso());
  const [weekStart, setWeekStart] = useState(getWeekStartIso());
  const [year, setYear] = useState(now.getFullYear());
  const [month, setMonth] = useState(now.getMonth() + 1);

  const [daily, setDaily] = useState(null);
  const [weekly, setWeekly] = useState(null);
  const [monthly, setMonthly] = useState(null);
  const [revenue, setRevenue] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');

  const loadReports = useCallback(async () => {
    setLoading(true);
    setError('');
    try {
      const [dailyData, weeklyData, monthlyData, revenueData] = await Promise.all([
        getDailyReport(selectedDate),
        getWeeklyReport(weekStart),
        getMonthlyReport(year, month),
        getRevenueReport(),
      ]);
      setDaily(dailyData);
      setWeekly(weeklyData);
      setMonthly(monthlyData);
      setRevenue(revenueData);
    } catch (err) {
      setError(err?.message || 'Failed to load parking reports.');
    } finally {
      setLoading(false);
    }
  }, [selectedDate, weekStart, year, month]);

  useEffect(() => {
    recordPagePerformance('ReportsPage');
    loadReports();
  }, [loadReports]);

  const weeklyChartData =
    weekly?.daily_revenue?.map((val, idx) => ({
      day: `Day ${idx + 1}`,
      revenue: val,
    })) || [];

  return (
    <div className="page-container">
      <div className="page-header">
        <div>
          <h1>Reports & Analytics</h1>
          <p className="page-subtitle">
            Daily, weekly, monthly, and total INR revenue reports
          </p>
        </div>
      </div>

      <ErrorAlert message={error} onDismiss={() => setError('')} />

      <div className="card filter-bar">
        <label className="inline-field">
          <span>Daily Date</span>
          <input
            type="date"
            value={selectedDate}
            onChange={(e) => setSelectedDate(e.target.value)}
          />
        </label>
        <label className="inline-field">
          <span>Week Start</span>
          <input
            type="date"
            value={weekStart}
            onChange={(e) => setWeekStart(e.target.value)}
          />
        </label>
        <label className="inline-field">
          <span>Month</span>
          <select
            value={month}
            onChange={(e) => setMonth(Number(e.target.value))}
          >
            {Array.from({ length: 12 }, (_, idx) => (
              <option key={idx + 1} value={idx + 1}>
                Month {idx + 1}
              </option>
            ))}
          </select>
        </label>
        <label className="inline-field">
          <span>Year</span>
          <input
            type="number"
            min="2020"
            max="2100"
            value={year}
            onChange={(e) => setYear(Number(e.target.value))}
          />
        </label>
      </div>

      {loading ? (
        <LoadingSpinner label="Generating reports..." />
      ) : (
        <>
          {revenue && (
            <div className="stats-grid">
              <StatsCard
                title="Total Revenue (All-Time)"
                value={formatCurrency(revenue.total_revenue, revenue.currency)}
                subtitle={`${revenue.total_transactions} completed sessions`}
                accent="blue"
              />
              <StatsCard
                title="Car Revenue"
                value={formatCurrency(revenue.car_revenue, revenue.currency)}
                subtitle="Floor 1 • ₹50/hr"
                accent="green"
              />
              <StatsCard
                title="Bike Revenue"
                value={formatCurrency(revenue.bike_revenue, revenue.currency)}
                subtitle="Floor 2 • ₹30/hr"
                accent="purple"
              />
              <StatsCard
                title="Average Fee"
                value={formatCurrency(revenue.average_fee, revenue.currency)}
                subtitle={`${revenue.paid_count} paid • ${revenue.pending_count} pending`}
                accent="amber"
              />
            </div>
          )}

          <div className="two-col-layout">
            {daily && (
              <div className="card">
                <div className="card-header">
                  <h3>Daily Report ({daily.report_date})</h3>
                  <p className="card-subtitle">
                    Entries: {daily.total_entries} (Cars: {daily.car_entries}, Bikes:{' '}
                    {daily.bike_entries}) • Exits: {daily.total_exits} • Revenue:{' '}
                    {formatCurrency(daily.total_revenue, daily.currency)}
                  </p>
                </div>
                <div className="chart-box">
                  <ResponsiveContainer width="100%" height={240}>
                    <BarChart data={daily.hourly_breakdown}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="hour" />
                      <YAxis allowDecimals={false} />
                      <Tooltip />
                      <Bar dataKey="entries" name="Entries" fill="#2563eb" />
                      <Bar dataKey="exits" name="Exits" fill="#16a34a" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}

            {weekly && (
              <div className="card">
                <div className="card-header">
                  <h3>
                    Weekly Revenue ({weekly.start_date} → {weekly.end_date})
                  </h3>
                  <p className="card-subtitle">
                    Entries: {weekly.total_entries} • Exits: {weekly.total_exits} • Total:{' '}
                    {formatCurrency(weekly.total_revenue, weekly.currency)}
                  </p>
                </div>
                <div className="chart-box">
                  <ResponsiveContainer width="100%" height={240}>
                    <BarChart data={weeklyChartData}>
                      <CartesianGrid strokeDasharray="3 3" />
                      <XAxis dataKey="day" />
                      <YAxis />
                      <Tooltip />
                      <Bar dataKey="revenue" name="Revenue (INR)" fill="#9333ea" />
                    </BarChart>
                  </ResponsiveContainer>
                </div>
              </div>
            )}
          </div>

          {monthly && (
            <div className="card">
              <div className="card-header">
                <h3>
                  Monthly Summary — {monthly.year}/{String(monthly.month).padStart(2, '0')}
                </h3>
              </div>
              <dl className="ticket-details">
                <div>
                  <dt>Total Entries</dt>
                  <dd>{monthly.total_entries}</dd>
                </div>
                <div>
                  <dt>Cars / Bikes</dt>
                  <dd>
                    {monthly.car_entries} / {monthly.bike_entries}
                  </dd>
                </div>
                <div>
                  <dt>Total Revenue</dt>
                  <dd className="fee-highlight">
                    {formatCurrency(monthly.total_revenue, monthly.currency)}
                  </dd>
                </div>
                <div>
                  <dt>Avg Daily Revenue</dt>
                  <dd>{formatCurrency(monthly.average_daily_revenue, monthly.currency)}</dd>
                </div>
                <div>
                  <dt>Peak Day</dt>
                  <dd>
                    {monthly.peak_day} ({monthly.peak_day_entries} entries)
                  </dd>
                </div>
              </dl>
            </div>
          )}
        </>
      )}
    </div>
  );
}
