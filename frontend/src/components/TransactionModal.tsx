import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { CalendarDays, LoaderCircle, X } from "lucide-react";
import { useEffect, useState } from "react";

import { ApiError, api } from "../api/client";
import type { TransactionInput, TransactionType } from "../types";

const emptyForm = (): TransactionInput => ({
  transaction_type: "expense",
  amount: "",
  currency: "KZT",
  occurred_on: new Date().toISOString().slice(0, 10),
  merchant: "",
  description: "",
  category: undefined,
  note: "",
});

export function TransactionModal({
  open,
  onClose,
}: {
  open: boolean;
  onClose: () => void;
}) {
  const [form, setForm] = useState<TransactionInput>(emptyForm);
  const queryClient = useQueryClient();
  const categories = useQuery({
    queryKey: ["categories"],
    queryFn: api.categories,
    enabled: open,
  });
  const mutation = useMutation({
    mutationFn: api.createTransaction,
    onSuccess: async () => {
      await queryClient.invalidateQueries();
      setForm(emptyForm());
      onClose();
    },
  });

  useEffect(() => {
    if (!open) mutation.reset();
  }, [open, mutation]);

  if (!open) return null;

  const update = <K extends keyof TransactionInput>(
    key: K,
    value: TransactionInput[K],
  ) => setForm((current) => ({ ...current, [key]: value }));

  return (
    <div className="modal-backdrop" role="presentation" onMouseDown={onClose}>
      <section
        className="modal"
        role="dialog"
        aria-modal="true"
        aria-labelledby="transaction-modal-title"
        onMouseDown={(event) => event.stopPropagation()}
      >
        <header className="modal__header">
          <div>
            <p className="eyebrow">Keep your picture current</p>
            <h2 id="transaction-modal-title">Add a transaction</h2>
          </div>
          <button className="icon-button" onClick={onClose} aria-label="Close">
            <X size={19} />
          </button>
        </header>

        <form
          className="form-grid"
          onSubmit={(event) => {
            event.preventDefault();
            mutation.mutate(form);
          }}
        >
          <div className="segmented-control form-grid__wide">
            {(["expense", "income"] as TransactionType[]).map((type) => (
              <button
                className={
                  form.transaction_type === type
                    ? "segmented-control__active"
                    : ""
                }
                key={type}
                type="button"
                onClick={() => update("transaction_type", type)}
              >
                {type === "expense" ? "Expense" : "Income"}
              </button>
            ))}
          </div>

          <label>
            Amount
            <div className="input-affix">
              <span>₸</span>
              <input
                autoFocus
                inputMode="decimal"
                min="0.01"
                name="amount"
                onChange={(event) => update("amount", event.target.value)}
                placeholder="0.00"
                required
                step="0.01"
                type="number"
                value={form.amount}
              />
            </div>
          </label>

          <label>
            Date
            <div className="input-with-icon">
              <CalendarDays size={17} />
              <input
                name="date"
                onChange={(event) => update("occurred_on", event.target.value)}
                required
                type="date"
                value={form.occurred_on}
              />
            </div>
          </label>

          <label className="form-grid__wide">
            Merchant or source
            <input
              maxLength={160}
              name="merchant"
              onChange={(event) => update("merchant", event.target.value)}
              placeholder="e.g. Magnum supermarket"
              required
              value={form.merchant}
            />
          </label>

          <label>
            Category
            <select
              name="category"
              onChange={(event) =>
                update("category", event.target.value || undefined)
              }
              value={form.category ?? ""}
            >
              <option value="">Auto-detect</option>
              {categories.data?.map((category) => (
                <option key={category.name} value={category.name}>
                  {category.name}
                </option>
              ))}
            </select>
          </label>

          <label>
            Short description
            <input
              maxLength={300}
              name="description"
              onChange={(event) => update("description", event.target.value)}
              placeholder="Optional context"
              value={form.description}
            />
          </label>

          {mutation.error && (
            <p className="form-error form-grid__wide">
              {mutation.error instanceof ApiError
                ? mutation.error.message
                : "Could not save transaction."}
            </p>
          )}

          <div className="modal__actions form-grid__wide">
            <button
              className="button button--ghost"
              type="button"
              onClick={onClose}
            >
              Cancel
            </button>
            <button
              className="button button--primary"
              type="submit"
              disabled={mutation.isPending}
            >
              {mutation.isPending && (
                <LoaderCircle className="spin" size={17} />
              )}
              Save transaction
            </button>
          </div>
        </form>
      </section>
    </div>
  );
}
