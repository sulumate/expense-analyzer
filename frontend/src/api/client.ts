import type {
  AuthResponse,
  Budget,
  Category,
  DashboardSummary,
  ImportResult,
  Insights,
  Transaction,
  TransactionInput,
  TransactionList,
  User,
} from "../types";

const API_URL = import.meta.env.VITE_API_URL ?? "/api/v1";
const TOKEN_KEY = "tengewise_access_token";

export class ApiError extends Error {
  status: number;

  constructor(status: number, message: string) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token: string) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

const parseError = async (response: Response): Promise<string> => {
  try {
    const payload = (await response.json()) as {
      detail?: string | Array<{ msg: string }>;
    };
    if (typeof payload.detail === "string") return payload.detail;
    if (Array.isArray(payload.detail))
      return payload.detail.map((item) => item.msg).join(", ");
  } catch {
    // A proxy or server may return an empty/non-JSON error response.
  }
  return `Request failed with status ${response.status}`;
};

export const request = async <T>(
  path: string,
  init: RequestInit = {},
): Promise<T> => {
  const headers = new Headers(init.headers);
  const token = tokenStore.get();
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (init.body && !(init.body instanceof FormData))
    headers.set("Content-Type", "application/json");

  const response = await fetch(`${API_URL}${path}`, { ...init, headers });
  if (!response.ok)
    throw new ApiError(response.status, await parseError(response));
  if (response.status === 204) return undefined as T;
  return (await response.json()) as T;
};

export const api = {
  login: (email: string, password: string) =>
    request<AuthResponse>("/auth/login", {
      method: "POST",
      body: JSON.stringify({ email, password }),
    }),
  register: (fullName: string, email: string, password: string) =>
    request<AuthResponse>("/auth/register", {
      method: "POST",
      body: JSON.stringify({ full_name: fullName, email, password }),
    }),
  me: () => request<User>("/auth/me"),
  dashboard: (month: string) =>
    request<DashboardSummary>(`/dashboard/summary?month=${month}`),
  transactions: (query = "") =>
    request<TransactionList>(`/transactions${query ? `?${query}` : ""}`),
  createTransaction: (payload: TransactionInput) =>
    request<Transaction>("/transactions", {
      method: "POST",
      body: JSON.stringify(payload),
    }),
  deleteTransaction: (id: string) =>
    request<void>(`/transactions/${id}`, { method: "DELETE" }),
  categories: () => request<Category[]>("/categories"),
  budgets: (month: string) => request<Budget[]>(`/budgets?month=${month}`),
  saveBudget: (category: string, month: string, limitAmount: string) =>
    request<Budget>("/budgets", {
      method: "PUT",
      body: JSON.stringify({ category, month, limit_amount: limitAmount }),
    }),
  insights: (month: string) => request<Insights>(`/insights?month=${month}`),
  importCsv: (file: File) => {
    const body = new FormData();
    body.append("file", file);
    return request<ImportResult>("/transactions/import", {
      method: "POST",
      body,
    });
  },
  exportCsv: async () => {
    const token = tokenStore.get();
    const response = await fetch(`${API_URL}/transactions/export.csv`, {
      headers: token ? { Authorization: `Bearer ${token}` } : {},
    });
    if (!response.ok)
      throw new ApiError(response.status, await parseError(response));
    return response.blob();
  },
};
