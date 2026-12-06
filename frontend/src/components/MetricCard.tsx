import { ArrowDownRight, ArrowUpRight, type LucideIcon } from "lucide-react";

interface MetricCardProps {
  label: string;
  value: string;
  detail: string;
  icon: LucideIcon;
  tone?: "green" | "orange" | "blue" | "purple";
  trend?: number | null;
}

export function MetricCard({
  label,
  value,
  detail,
  icon: Icon,
  tone = "green",
  trend,
}: MetricCardProps) {
  const positive = typeof trend === "number" && trend >= 0;
  return (
    <article className="metric-card">
      <div className={`metric-card__icon metric-card__icon--${tone}`}>
        <Icon size={20} />
      </div>
      <p>{label}</p>
      <strong>{value}</strong>
      <div className="metric-card__detail">
        {typeof trend === "number" && (
          <span className={positive ? "trend trend--up" : "trend trend--down"}>
            {positive ? (
              <ArrowUpRight size={14} />
            ) : (
              <ArrowDownRight size={14} />
            )}
            {Math.abs(trend).toFixed(1)}%
          </span>
        )}
        <span>{detail}</span>
      </div>
    </article>
  );
}
