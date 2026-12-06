import { useQuery } from "@tanstack/react-query";
import {
  AlertCircle,
  ArrowRight,
  CalendarClock,
  CheckCircle2,
  Info,
  Lightbulb,
  Repeat2,
  ShieldAlert,
  Sparkles,
  TrendingUp,
} from "lucide-react";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { MonthPicker } from "../components/MonthPicker";
import { formatDate, formatMoney } from "../lib/format";

const tipIcons = {
  warning: AlertCircle,
  attention: ShieldAlert,
  info: Info,
  success: CheckCircle2,
};

export function InsightsPage({
  month,
  onMonthChange,
}: {
  month: string;
  onMonthChange: (month: string) => void;
}) {
  const insights = useQuery({
    queryKey: ["insights", month],
    queryFn: () => api.insights(month),
  });

  if (insights.isLoading)
    return (
      <div className="table-loading">
        <span className="spin-ring" /> Analysing patterns…
      </div>
    );
  if (!insights.data)
    return (
      <EmptyState
        title="Insights unavailable"
        message="Add transactions and try again."
      />
    );

  const data = insights.data;
  const forecastProgress = Math.min(
    (data.forecast.days_elapsed / data.forecast.days_in_month) * 100,
    100,
  );

  return (
    <div className="insights-layout">
      <div className="page-toolbar insights-layout__wide">
        <p>
          Rules are intentionally visible so every result can be checked and
          discussed.
        </p>
        <MonthPicker month={month} onChange={onMonthChange} />
      </div>

      <section className="forecast-card insights-layout__wide">
        <div className="forecast-card__copy">
          <span className="forecast-card__icon">
            <TrendingUp size={24} />
          </span>
          <p className="eyebrow">End-of-month projection</p>
          <h2>{formatMoney(data.forecast.projected_spend, "KZT", true)}</h2>
          <p>{data.forecast.explanation}</p>
          <span
            className={`confidence confidence--${data.forecast.confidence}`}
          >
            {data.forecast.confidence} confidence
          </span>
        </div>
        <div className="forecast-card__range">
          <header>
            <span>Expected range</span>
            <strong>
              {formatMoney(data.forecast.lower_bound, "KZT", true)} —{" "}
              {formatMoney(data.forecast.upper_bound, "KZT", true)}
            </strong>
          </header>
          <div className="forecast-scale">
            <span
              className="forecast-scale__fill"
              style={{ width: `${forecastProgress}%` }}
            />
            <i style={{ left: `${forecastProgress}%` }} />
          </div>
          <footer>
            <span>Day 1</span>
            <span>
              Today · {formatMoney(data.forecast.current_spend, "KZT", true)}
            </span>
            <span>Day {data.forecast.days_in_month}</span>
          </footer>
        </div>
      </section>

      <section className="panel insights-layout__tips">
        <header className="panel__header">
          <div>
            <p className="eyebrow">Actionable, not generic</p>
            <h2>Things to notice</h2>
          </div>
          <Sparkles size={20} />
        </header>
        <div className="tip-list">
          {data.tips.map((tip) => {
            const Icon = tipIcons[tip.severity];
            return (
              <article className={`tip tip--${tip.severity}`} key={tip.id}>
                <span>
                  <Icon size={19} />
                </span>
                <div>
                  <strong>{tip.title}</strong>
                  <p>{tip.message}</p>
                </div>
                <ArrowRight size={17} />
              </article>
            );
          })}
        </div>
      </section>

      <section className="panel insights-layout__anomalies">
        <header className="panel__header">
          <div>
            <p className="eyebrow">Robust median + MAD</p>
            <h2>Unusual payments</h2>
          </div>
          <Lightbulb size={20} />
        </header>
        {data.anomalies.length ? (
          <div className="anomaly-list">
            {data.anomalies.map((item) => (
              <article key={item.transaction_id}>
                <span className="anomaly-list__score">{item.score}</span>
                <div>
                  <strong>{item.merchant}</strong>
                  <p>{item.explanation}</p>
                  <small>
                    {item.category} · {formatDate(item.occurred_on)}
                  </small>
                </div>
                <strong>{formatMoney(item.amount, "KZT", true)}</strong>
              </article>
            ))}
          </div>
        ) : (
          <EmptyState
            title="No unusual payments"
            message="Nothing is far outside your recorded spending pattern."
          />
        )}
      </section>

      <section className="panel insights-layout__recurring">
        <header className="panel__header">
          <div>
            <p className="eyebrow">Stable 24–38 day intervals</p>
            <h2>Recurring payments</h2>
          </div>
          <Repeat2 size={20} />
        </header>
        {data.recurring_payments.length ? (
          <div className="recurring-list">
            {data.recurring_payments.map((item) => (
              <article key={`${item.merchant}-${item.next_expected_on}`}>
                <span className="recurring-list__icon">
                  <CalendarClock size={19} />
                </span>
                <div>
                  <strong>{item.merchant}</strong>
                  <small>Next around {formatDate(item.next_expected_on)}</small>
                </div>
                <span>
                  <strong>
                    {formatMoney(item.typical_amount, "KZT", true)}
                  </strong>
                  <small>{item.confidence}</small>
                </span>
              </article>
            ))}
          </div>
        ) : (
          <EmptyState
            title="No recurring pattern yet"
            message="Three stable monthly payments are needed for detection."
          />
        )}
      </section>
    </div>
  );
}
