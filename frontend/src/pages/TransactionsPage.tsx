import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import {
  Download,
  FileUp,
  Search,
  SlidersHorizontal,
  Trash2,
  UploadCloud,
} from "lucide-react";
import { useDeferredValue, useState } from "react";

import { api } from "../api/client";
import { EmptyState } from "../components/EmptyState";
import { ImportModal } from "../components/ImportModal";
import { formatDate, formatMoney } from "../lib/format";

export function TransactionsPage() {
  const [search, setSearch] = useState("");
  const [category, setCategory] = useState("");
  const [type, setType] = useState("");
  const [page, setPage] = useState(1);
  const [importOpen, setImportOpen] = useState(false);
  const deferredSearch = useDeferredValue(search);
  const queryClient = useQueryClient();
  const categories = useQuery({
    queryKey: ["categories"],
    queryFn: api.categories,
  });
  const params = new URLSearchParams({
    page: String(page),
    page_size: "20",
  });
  if (deferredSearch) params.set("search", deferredSearch);
  if (category) params.set("category", category);
  if (type) params.set("transaction_type", type);
  const transactions = useQuery({
    queryKey: ["transactions", params.toString()],
    queryFn: () => api.transactions(params.toString()),
  });
  const remove = useMutation({
    mutationFn: api.deleteTransaction,
    onSuccess: () =>
      queryClient.invalidateQueries({ queryKey: ["transactions"] }),
  });

  const exportCsv = async () => {
    const blob = await api.exportCsv();
    const url = URL.createObjectURL(blob);
    const link = document.createElement("a");
    link.href = url;
    link.download = "tengewise-transactions.csv";
    link.click();
    URL.revokeObjectURL(url);
  };

  return (
    <div className="stack-page">
      <section className="page-toolbar page-toolbar--surface">
        <div className="search-field">
          <Search size={18} />
          <input
            aria-label="Search transactions"
            onChange={(event) => {
              setSearch(event.target.value);
              setPage(1);
            }}
            placeholder="Search merchants or descriptions"
            value={search}
          />
        </div>
        <div className="filter-group">
          <span className="filter-label">
            <SlidersHorizontal size={16} /> Filters
          </span>
          <select
            aria-label="Transaction type"
            value={type}
            onChange={(event) => {
              setType(event.target.value);
              setPage(1);
            }}
          >
            <option value="">All types</option>
            <option value="expense">Expenses</option>
            <option value="income">Income</option>
          </select>
          <select
            aria-label="Category"
            value={category}
            onChange={(event) => {
              setCategory(event.target.value);
              setPage(1);
            }}
          >
            <option value="">All categories</option>
            {categories.data?.map((item) => (
              <option key={item.name}>{item.name}</option>
            ))}
          </select>
        </div>
        <div className="toolbar-actions">
          <button className="button button--ghost" onClick={exportCsv}>
            <Download size={17} /> Export
          </button>
          <button
            className="button button--secondary"
            onClick={() => setImportOpen(true)}
          >
            <FileUp size={17} /> Import CSV
          </button>
        </div>
      </section>

      <section className="panel transaction-table-panel">
        <header className="panel__header table-summary">
          <div>
            <p className="eyebrow">Complete ledger</p>
            <h2>
              {transactions.data?.pagination.total_items ?? 0} transactions
            </h2>
          </div>
          <span className="privacy-note">Private to your account</span>
        </header>
        {transactions.isLoading ? (
          <div className="table-loading">
            <span className="spin-ring" /> Loading transactions…
          </div>
        ) : transactions.data?.items.length ? (
          <>
            <div className="data-table-wrap">
              <table className="data-table">
                <thead>
                  <tr>
                    <th>Date</th>
                    <th>Merchant</th>
                    <th>Category</th>
                    <th>Source</th>
                    <th className="data-table__amount">Amount</th>
                    <th>
                      <span className="sr-only">Actions</span>
                    </th>
                  </tr>
                </thead>
                <tbody>
                  {transactions.data.items.map((transaction) => (
                    <tr key={transaction.id}>
                      <td data-label="Date">
                        {formatDate(transaction.occurred_on)}
                      </td>
                      <td data-label="Merchant">
                        <span className="table-merchant">
                          <strong>{transaction.merchant}</strong>
                          <small>
                            {transaction.description || "No description"}
                          </small>
                        </span>
                      </td>
                      <td data-label="Category">
                        <span className="category-tag">
                          {transaction.category}
                        </span>
                      </td>
                      <td data-label="Source">
                        <span
                          className={`source-tag source-tag--${transaction.source}`}
                        >
                          {transaction.source.replace("_", " ")}
                        </span>
                      </td>
                      <td
                        className={`data-table__amount money money--${transaction.transaction_type}`}
                        data-label="Amount"
                      >
                        {transaction.transaction_type === "expense" ? "−" : "+"}
                        {formatMoney(transaction.amount)}
                      </td>
                      <td className="data-table__action">
                        <button
                          className="icon-button icon-button--danger"
                          aria-label={`Delete ${transaction.merchant}`}
                          disabled={remove.isPending}
                          onClick={() => {
                            if (
                              window.confirm(
                                `Delete the transaction from ${transaction.merchant}?`,
                              )
                            ) {
                              remove.mutate(transaction.id);
                            }
                          }}
                        >
                          <Trash2 size={16} />
                        </button>
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
            <footer className="pagination">
              <span>
                Page {transactions.data.pagination.page} of{" "}
                {transactions.data.pagination.total_pages}
              </span>
              <div>
                <button
                  className="button button--ghost"
                  disabled={page <= 1}
                  onClick={() => setPage((current) => Math.max(1, current - 1))}
                >
                  Previous
                </button>
                <button
                  className="button button--ghost"
                  disabled={page >= transactions.data.pagination.total_pages}
                  onClick={() => setPage((current) => current + 1)}
                >
                  Next
                </button>
              </div>
            </footer>
          </>
        ) : (
          <div className="empty-panel">
            <EmptyState
              title={
                search || category || type
                  ? "No matching transactions"
                  : "Your ledger is empty"
              }
              message={
                search || category || type
                  ? "Try clearing a filter or use a broader search."
                  : "Add a payment manually or import a CSV bank statement."
              }
            />
            {!search && !category && !type && (
              <button
                className="button button--secondary"
                onClick={() => setImportOpen(true)}
              >
                <UploadCloud size={17} /> Import a statement
              </button>
            )}
          </div>
        )}
      </section>
      <ImportModal open={importOpen} onClose={() => setImportOpen(false)} />
    </div>
  );
}
