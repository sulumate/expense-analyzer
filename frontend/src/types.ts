export type TransactionType = "expense" | "income";
export type TransactionSource = "manual" | "csv_import" | "demo";

export interface User {
  id: string;
  email: string;
  full_name: string;
  preferred_currency: string;
  created_at: string;
}

export interface AuthResponse {
  access_token: string;
  token_type: string;
  user: User;
}

export interface Transaction {
  id: string;
  transaction_type: TransactionType;
  amount: string;
  currency: string;
  occurred_on: string;
  merchant: string;
  description: string;
  category: string;
  categorization_confidence: string;
  source: TransactionSource;
  note: string;
  created_at: string;
  updated_at: string;
}

export interface Pagination {
  page: number;
  page_size: number;
  total_items: number;
  total_pages: number;
}

export interface TransactionList {
  items: Transaction[];
  pagination: Pagination;
}

export interface Category {
  name: string;
  color: string;
  icon: string;
}

export interface CategoryBreakdown {
  category: string;
  amount: string;
  percentage: string;
  color: string;
}

export interface DailyTrend {
  date: string;
  expense: string;
  income: string;
}

export interface MerchantSummary {
  merchant: string;
  amount: string;
  transaction_count: number;
}

export interface DashboardSummary {
  month: string;
  total_expenses: string;
  total_income: string;
  net_cash_flow: string;
  previous_month_expenses: string;
  expense_change_percent: string | null;
  budget_total: string;
  budget_remaining: string;
  savings_rate_percent: string | null;
  category_breakdown: CategoryBreakdown[];
  daily_trend: DailyTrend[];
  top_merchants: MerchantSummary[];
  recent_transactions: Transaction[];
}

export interface Budget {
  id: string;
  category: string;
  month: string;
  limit_amount: string;
  spent_amount: string;
  remaining_amount: string;
  usage_percent: string;
  status: "on_track" | "warning" | "over";
}

export interface AnomalyInsight {
  transaction_id: string;
  merchant: string;
  category: string;
  occurred_on: string;
  amount: string;
  score: string;
  explanation: string;
}

export interface RecurringInsight {
  merchant: string;
  category: string;
  typical_amount: string;
  occurrences: number;
  interval_days: number;
  next_expected_on: string;
  confidence: string;
}

export interface ForecastInsight {
  current_spend: string;
  projected_spend: string;
  lower_bound: string;
  upper_bound: string;
  days_elapsed: number;
  days_in_month: number;
  confidence: string;
  explanation: string;
}

export interface SmartTip {
  id: string;
  severity: "warning" | "attention" | "info" | "success";
  title: string;
  message: string;
}

export interface Insights {
  month: string;
  anomalies: AnomalyInsight[];
  recurring_payments: RecurringInsight[];
  forecast: ForecastInsight;
  tips: SmartTip[];
}

export interface ImportResult {
  job_id: string;
  filename: string;
  total_rows: number;
  imported_rows: number;
  duplicate_rows: number;
  invalid_rows: number;
  errors: Array<{ row: number; message: string }>;
}

export interface TransactionInput {
  transaction_type: TransactionType;
  amount: string;
  currency: string;
  occurred_on: string;
  merchant: string;
  description: string;
  category?: string;
  note: string;
}

export type Page = "dashboard" | "transactions" | "budgets" | "insights";
