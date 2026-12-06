import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  AlertTriangle,
  CheckCircle2,
  LoaderCircle,
  Plus,
  Target,
  X,
} from "lucide-react";
import { useState } from "react";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { MonthPicker } from "../components/MonthPicker";
import { formatMoney } from "../lib/format";

export function BudgetsPage({
  month,
  onMonthChange,
}: {
  month: string;
  onMonthChange: (month: string) => void;
}) {
  const [editing, setEditing] = useState<string | null>(null);
  const [limit, setLimit] = useState("");
  const queryClient = useQueryClient();
  const budgets = useQuery({
    queryKey: ["budgets", month],
    queryFn: () => api.budgets(month),
  });
  const categories = useQuery({
    queryKey: ["categories"],
    queryFn: api.categories,
  });
  const save = useMutation({
    mutationFn: ({ category, amount }: { category: string; amount: string }) =>
      api.saveBudget(category, month, amount),
    onSuccess: async () => {
      await queryClient.invalidateQueries({ queryKey: ["budgets"] });
      await queryClient.invalidateQueries({ queryKey: ["dashboard"] });
      setEditing(null);
      setLimit("");
    },
  });

  const totalLimit =
    budgets.data?.reduce(
      (sum, budget) => sum + Number(budget.limit_amount),
      0,
    ) ?? 0;
  const totalSpent =
    budgets.data?.reduce(
      (sum, budget) => sum + Number(budget.spent_amount),
      0,
    ) ?? 0;
  const unbudgetedCategories = categories.data?.filter(
    (category) =>
      !budgets.data?.some((budget) => budget.category === category.name) &&
      category.name !== "Income",
  );

  const beginEditing = (category: string, currentLimit = "") => {
    setEditing(category);
    setLimit(currentLimit);
  };

  return (
    <div className="stack-page">
      <section className="budget-hero">
        <div>
          <span className="budget-hero__icon">
            <Target size={24} />
          </span>
          <div>
            <p className="eyebrow">Planned across categories</p>
            <strong>{formatMoney(totalLimit, "KZT", true)}</strong>
            <span>{formatMoney(totalSpent, "KZT", true)} used so far</span>
          </div>
        </div>
        <div className="budget-hero__progress">
          <span
            style={{
              width: `${Math.min((totalSpent / Math.max(totalLimit, 1)) * 100, 100)}%`,
            }}
          />
        </div>
        <MonthPicker month={month} onChange={onMonthChange} />
      </section>

      <section className="budget-grid">
        {budgets.data?.map((budget) => {
          const used = Math.min(Number(budget.usage_percent), 100);
          return (
            <article
              className={`budget-card budget-card--${budget.status}`}
              key={budget.id}
            >
              <header>
                <span className="budget-card__category">
                  {budget.category.slice(0, 1)}
                </span>
                <div>
                  <h2>{budget.category}</h2>
                  <p>
                    {budget.status === "over"
                      ? "Limit exceeded"
                      : budget.status === "warning"
                        ? "Getting close"
                        : "On track"}
                  </p>
                </div>
                {budget.status === "over" ? (
                  <AlertTriangle size={20} />
                ) : (
                  <CheckCircle2 size={20} />
                )}
              </header>
              <div className="budget-card__numbers">
                <strong>{formatMoney(budget.spent_amount, "KZT", true)}</strong>
                <span>of {formatMoney(budget.limit_amount, "KZT", true)}</span>
              </div>
              <div className="progress-track">
                <span style={{ width: `${used}%` }} />
              </div>
              <footer>
                <span>{budget.usage_percent}% used</span>
                <button
                  className="text-button"
                  onClick={() =>
                    beginEditing(budget.category, budget.limit_amount)
                  }
                >
                  Edit limit
                </button>
              </footer>
            </article>
          );
        })}

        {unbudgetedCategories?.slice(0, 1).map((category) => (
          <button
            className="budget-card budget-card--add"
            key={category.name}
            onClick={() => beginEditing(category.name)}
          >
            <span>
              <Plus size={24} />
            </span>
            <strong>Add another budget</strong>
            <p>Choose a category and set a realistic monthly guardrail.</p>
          </button>
        ))}
      </section>

      {!budgets.isLoading && !budgets.data?.length && (
        <section className="panel empty-panel">
          <EmptyState
            title="No budgets for this month"
            message="Start with one category you want to understand better."
          />
          <button
            className="button button--primary"
            onClick={() =>
              beginEditing(unbudgetedCategories?.[0]?.name ?? "Groceries")
            }
          >
            <Plus size={17} /> Create a budget
          </button>
        </section>
      )}

      {editing && (
        <div
          className="modal-backdrop"
          role="presentation"
          onMouseDown={() => setEditing(null)}
        >
          <section
            className="modal modal--compact"
            role="dialog"
            aria-modal="true"
            onMouseDown={(event) => event.stopPropagation()}
          >
            <header className="modal__header">
              <div>
                <p className="eyebrow">Monthly guardrail</p>
                <h2>{editing}</h2>
              </div>
              <button
                className="icon-button"
                onClick={() => setEditing(null)}
                aria-label="Close"
              >
                <X size={19} />
              </button>
            </header>
            <form
              onSubmit={(event) => {
                event.preventDefault();
                save.mutate({ category: editing, amount: limit });
              }}
            >
              <label>
                Monthly limit
                <div className="input-affix">
                  <span>₸</span>
                  <input
                    autoFocus
                    min="1"
                    onChange={(event) => setLimit(event.target.value)}
                    required
                    type="number"
                    value={limit}
                  />
                </div>
              </label>
              <div className="modal__actions">
                <button
                  className="button button--ghost"
                  type="button"
                  onClick={() => setEditing(null)}
                >
                  Cancel
                </button>
                <button
                  className="button button--primary"
                  disabled={save.isPending}
                  type="submit"
                >
                  {save.isPending && (
                    <LoaderCircle className="spin" size={17} />
                  )}{" "}
                  Save budget
                </button>
              </div>
            </form>
          </section>
        </div>
      )}
    </div>
  );
}
