import { useQuery } from "@tanstack/react-query";
import {
  ArrowRight,
  CircleDollarSign,
  PiggyBank,
  ReceiptText,
  TrendingUp,
  WalletCards,
} from "lucide-react";
import {
  Area,
  AreaChart,
  CartesianGrid,
  Cell,
  Pie,
  PieChart,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from "recharts";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { MetricCard } from "../components/MetricCard";
import { MonthPicker } from "../components/MonthPicker";
import { formatDate, formatMoney } from "../lib/format";
import type { Page } from "../types";

interface DashboardPageProps {
  month: string;
  onMonthChange: (month: string) => void;
  setPage: (page: Page) => void;
}

export function DashboardPage({
  month,
  onMonthChange,
  setPage,
}: DashboardPageProps) {
  const summary = useQuery({
    queryKey: ["dashboard", month],
    queryFn: () => api.dashboard(month),
  });

  if (summary.isLoading) return <DashboardSkeleton />;
  if (!summary.data) {
    return (
      <EmptyState
        title="Dashboard unavailable"
        message="The API did not return your summary. Check the backend and try again."
      />
    );
  }

  const data = summary.data;
  const chartData = data.daily_trend.map((item) => ({
    ...item,
    label: new Date(`${item.date}T00:00:00`).getDate(),
    expense: Number(item.expense),
    income: Number(item.income),
  }));
  const categoryData = data.category_breakdown.map((item) => ({
    ...item,
    amount: Number(item.amount),
  }));

  return (
    <div className="dashboard-grid">
      <div className="page-toolbar dashboard-grid__wide">
        <p>
          Follow the month as it develops. Income, expenses and budgets use the
          same source of truth.
        </p>
        <MonthPicker month={month} onChange={onMonthChange} />
      </div>

      <section
        className="metrics-grid dashboard-grid__wide"
        aria-label="Monthly highlights"
      >
        <MetricCard
          label="Total spending"
          value={formatMoney(data.total_expenses, "KZT", true)}
          detail="vs. previous month"
          icon={ReceiptText}
          tone="orange"
          trend={
            data.expense_change_percent === null
              ? null
              : Number(data.expense_change_percent)
          }
        />
        <MetricCard
          label="Income"
          value={formatMoney(data.total_income, "KZT", true)}
          detail="recorded this month"
          icon={WalletCards}
          tone="green"
        />
        <MetricCard
          label="Cash flow"
          value={formatMoney(data.net_cash_flow, "KZT", true)}
          detail="income minus spending"
          icon={TrendingUp}
          tone="blue"
        />
        <MetricCard
          label="Budget left"
          value={formatMoney(data.budget_remaining, "KZT", true)}
          detail={
            data.budget_total === "0.00"
              ? "set your first budget"
              : "across planned categories"
          }
          icon={PiggyBank}
          tone="purple"
        />
      </section>

      <section className="panel panel--chart dashboard-grid__trend">
        <header className="panel__header">
          <div>
            <p className="eyebrow">Daily rhythm</p>
            <h2>Spending flow</h2>
          </div>
          <div className="chart-legend">
            <span>
              <i className="legend-dot legend-dot--expense" />
              Expenses
            </span>
            <span>
              <i className="legend-dot legend-dot--income" />
              Income
            </span>
          </div>
        </header>
        <div className="chart-wrap">
          <ResponsiveContainer width="100%" height="100%">
            <AreaChart
              data={chartData}
              margin={{ left: -12, right: 8, top: 12, bottom: 0 }}
            >
              <defs>
                <linearGradient id="expenseFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#e88955" stopOpacity={0.32} />
                  <stop offset="100%" stopColor="#e88955" stopOpacity={0.02} />
                </linearGradient>
                <linearGradient id="incomeFill" x1="0" y1="0" x2="0" y2="1">
                  <stop offset="0%" stopColor="#2f8b70" stopOpacity={0.2} />
                  <stop offset="100%" stopColor="#2f8b70" stopOpacity={0.01} />
                </linearGradient>
              </defs>
              <CartesianGrid
                vertical={false}
                stroke="#e9e6de"
                strokeDasharray="4 4"
              />
              <XAxis
                dataKey="label"
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#899088", fontSize: 11 }}
              />
              <YAxis
                axisLine={false}
                tickLine={false}
                tick={{ fill: "#899088", fontSize: 11 }}
                tickFormatter={(value: number) =>
                  `${Math.round(value / 1000)}k`
                }
              />
              <Tooltip
                cursor={{ stroke: "#b8beb8", strokeDasharray: "4 4" }}
                formatter={(value) => formatMoney(Number(value), "KZT", true)}
                labelFormatter={(label) => `Day ${label}`}
              />
              <Area
                type="monotone"
                dataKey="expense"
                stroke="#db7442"
                strokeWidth={2.4}
                fill="url(#expenseFill)"
              />
              <Area
                type="monotone"
                dataKey="income"
                stroke="#2f8b70"
                strokeWidth={2.2}
                fill="url(#incomeFill)"
              />
            </AreaChart>
          </ResponsiveContainer>
        </div>
      </section>

      <section className="panel dashboard-grid__categories">
        <header className="panel__header">
          <div>
            <p className="eyebrow">Where it went</p>
            <h2>Categories</h2>
          </div>
        </header>
        {categoryData.length ? (
          <>
            <div className="donut-wrap">
              <ResponsiveContainer width="100%" height="100%">
                <PieChart>
                  <Pie
                    data={categoryData}
                    dataKey="amount"
                    innerRadius={58}
                    outerRadius={81}
                    paddingAngle={2}
                    stroke="none"
                  >
                    {categoryData.map((item) => (
                      <Cell fill={item.color} key={item.category} />
                    ))}
                  </Pie>
                  <Tooltip
                    formatter={(value) =>
                      formatMoney(Number(value), "KZT", true)
                    }
                  />
                </PieChart>
              </ResponsiveContainer>
              <div className="donut-wrap__total">
                <strong>{categoryData.length}</strong>
                <span>categories</span>
              </div>
            </div>
            <div className="category-list">
              {categoryData.slice(0, 5).map((item) => (
                <div className="category-row" key={item.category}>
                  <span
                    className="category-row__dot"
                    style={{ background: item.color }}
                  />
                  <span>{item.category}</span>
                  <strong>{item.percentage}%</strong>
                  <small>{formatMoney(item.amount, "KZT", true)}</small>
                </div>
              ))}
            </div>
          </>
        ) : (
          <EmptyState
            title="No spending yet"
            message="Add an expense to see the category split."
          />
        )}
      </section>

      <section className="panel dashboard-grid__transactions">
        <header className="panel__header">
          <div>
            <p className="eyebrow">Latest activity</p>
            <h2>Recent transactions</h2>
          </div>
          <button
            className="text-button"
            onClick={() => setPage("transactions")}
          >
            View all <ArrowRight size={15} />
          </button>
        </header>
        {data.recent_transactions.length ? (
          <div className="transaction-list">
            {data.recent_transactions.map((transaction) => (
              <div className="transaction-row" key={transaction.id}>
                <span
                  className={`transaction-row__icon transaction-row__icon--${transaction.transaction_type}`}
                >
                  <CircleDollarSign size={19} />
                </span>
                <span className="transaction-row__main">
                  <strong>{transaction.merchant}</strong>
                  <small>
                    {transaction.category} ·{" "}
                    {formatDate(transaction.occurred_on)}
                  </small>
                </span>
                <strong
                  className={`money money--${transaction.transaction_type}`}
                >
                  {transaction.transaction_type === "expense" ? "−" : "+"}
                  {formatMoney(transaction.amount)}
                </strong>
              </div>
            ))}
          </div>
        ) : (
          <EmptyState
            title="Nothing recorded"
            message="Add your first transaction to start the timeline."
          />
        )}
      </section>

      <section className="panel dashboard-grid__merchants">
        <header className="panel__header">
          <div>
            <p className="eyebrow">Frequent destinations</p>
            <h2>Top merchants</h2>
          </div>
        </header>
        <div className="merchant-list">
          {data.top_merchants.map((merchant, index) => (
            <div key={merchant.merchant}>
              <span className="merchant-rank">{index + 1}</span>
              <span>
                <strong>{merchant.merchant}</strong>
                <small>{merchant.transaction_count} payments</small>
              </span>
              <strong>{formatMoney(merchant.amount, "KZT", true)}</strong>
            </div>
          ))}
        </div>
      </section>
    </div>
  );
}

function DashboardSkeleton() {
  return (
    <div className="skeleton-grid" aria-label="Loading dashboard">
      {Array.from({ length: 8 }, (_, index) => (
        <div className="skeleton" key={index} />
      ))}
    </div>
  );
}
