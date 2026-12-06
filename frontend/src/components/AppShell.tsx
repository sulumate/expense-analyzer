import {
  BarChart3,
  Bell,
  LayoutDashboard,
  Lightbulb,
  LogOut,
  Plus,
  ReceiptText,
  Target,
} from "lucide-react";

import { useAuth } from "../context/AuthContext";
import { initials } from "../lib/format";
import type { Page } from "../types";
import { Logo } from "./Logo";

const navigation: Array<{
  page: Page;
  label: string;
  icon: typeof LayoutDashboard;
}> = [
  { page: "dashboard", label: "Overview", icon: LayoutDashboard },
  { page: "transactions", label: "Transactions", icon: ReceiptText },
  { page: "budgets", label: "Budgets", icon: Target },
  { page: "insights", label: "Insights", icon: Lightbulb },
];

const pageTitles: Record<Page, { eyebrow: string; title: string }> = {
  dashboard: { eyebrow: "Your money at a glance", title: "Financial overview" },
  transactions: {
    eyebrow: "Every payment, clearly organised",
    title: "Transactions",
  },
  budgets: {
    eyebrow: "Turn intentions into guardrails",
    title: "Monthly budgets",
  },
  insights: { eyebrow: "Patterns you can understand", title: "Smart insights" },
};

interface AppShellProps {
  page: Page;
  setPage: (page: Page) => void;
  onAddTransaction: () => void;
  children: React.ReactNode;
}

export function AppShell({
  page,
  setPage,
  onAddTransaction,
  children,
}: AppShellProps) {
  const { user, logout } = useAuth();

  return (
    <div className="app-shell">
      <aside className="sidebar">
        <Logo />
        <nav className="sidebar__nav" aria-label="Primary navigation">
          <p className="sidebar__label">Workspace</p>
          {navigation.map((item) => {
            const Icon = item.icon;
            return (
              <button
                className={`nav-item ${page === item.page ? "nav-item--active" : ""}`}
                key={item.page}
                onClick={() => setPage(item.page)}
              >
                <Icon size={19} />
                <span>{item.label}</span>
              </button>
            );
          })}
        </nav>

        <div className="sidebar__lesson">
          <BarChart3 size={22} />
          <strong>Built to explain</strong>
          <p>Every forecast and anomaly comes with the rule behind it.</p>
        </div>

        <div className="sidebar__profile">
          <span className="avatar">{initials(user?.full_name ?? "User")}</span>
          <span className="sidebar__profile-copy">
            <strong>{user?.full_name}</strong>
            <small>Personal workspace</small>
          </span>
          <button
            className="icon-button icon-button--dark"
            onClick={logout}
            aria-label="Log out"
          >
            <LogOut size={17} />
          </button>
        </div>
      </aside>

      <main className="workspace">
        <header className="topbar">
          <div>
            <p className="eyebrow">{pageTitles[page].eyebrow}</p>
            <h1>{pageTitles[page].title}</h1>
          </div>
          <div className="topbar__actions">
            <button
              className="icon-button topbar__notification"
              aria-label="Notifications"
            >
              <Bell size={19} />
              <span />
            </button>
            <button
              className="button button--primary"
              onClick={onAddTransaction}
            >
              <Plus size={18} />
              Add transaction
            </button>
          </div>
        </header>
        <div className="page-content">{children}</div>
      </main>

      <nav className="mobile-nav" aria-label="Mobile navigation">
        {navigation.map((item) => {
          const Icon = item.icon;
          return (
            <button
              className={page === item.page ? "mobile-nav__active" : ""}
              key={item.page}
              onClick={() => setPage(item.page)}
            >
              <Icon size={20} />
              <span>{item.label}</span>
            </button>
          );
        })}
      </nav>
    </div>
  );
}
