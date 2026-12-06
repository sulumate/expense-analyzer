import { lazy, Suspense, useState } from "react";

import { AppShell } from "./components/AppShell";
import { TransactionModal } from "./components/TransactionModal";
import { useAuth } from "./context/AuthContext";
import { currentMonth } from "./lib/format";
import { AuthPage } from "./pages/AuthPage";
import type { Page } from "./types";

const DashboardPage = lazy(() =>
  import("./pages/DashboardPage").then((module) => ({
    default: module.DashboardPage,
  })),
);
const TransactionsPage = lazy(() =>
  import("./pages/TransactionsPage").then((module) => ({
    default: module.TransactionsPage,
  })),
);
const BudgetsPage = lazy(() =>
  import("./pages/BudgetsPage").then((module) => ({
    default: module.BudgetsPage,
  })),
);
const InsightsPage = lazy(() =>
  import("./pages/InsightsPage").then((module) => ({
    default: module.InsightsPage,
  })),
);

function App() {
  const { user, isLoading } = useAuth();
  const [page, setPage] = useState<Page>("dashboard");
  const [month, setMonth] = useState(currentMonth);
  const [transactionModalOpen, setTransactionModalOpen] = useState(false);

  if (isLoading) {
    return (
      <div className="app-loading">
        <span className="spin-ring" />
        <strong>Opening your workspace…</strong>
      </div>
    );
  }
  if (!user) return <AuthPage />;

  return (
    <>
      <AppShell
        page={page}
        setPage={setPage}
        onAddTransaction={() => setTransactionModalOpen(true)}
      >
        <Suspense
          fallback={
            <div className="table-loading">
              <span className="spin-ring" /> Loading view…
            </div>
          }
        >
          {page === "dashboard" && (
            <DashboardPage
              month={month}
              onMonthChange={setMonth}
              setPage={setPage}
            />
          )}
          {page === "transactions" && <TransactionsPage />}
          {page === "budgets" && (
            <BudgetsPage month={month} onMonthChange={setMonth} />
          )}
          {page === "insights" && (
            <InsightsPage month={month} onMonthChange={setMonth} />
          )}
        </Suspense>
      </AppShell>
      <TransactionModal
        open={transactionModalOpen}
        onClose={() => setTransactionModalOpen(false)}
      />
    </>
  );
}

export default App;
