import {
  ArrowRight,
  BarChart3,
  Check,
  LoaderCircle,
  ShieldCheck,
  Sparkles,
} from "lucide-react";
import { useState } from "react";

import { ApiError } from "../api/client";
import { Logo } from "../components/Logo";
import { useAuth } from "../context/AuthContext";

export function AuthPage() {
  const { login, register } = useAuth();
  const [mode, setMode] = useState<"login" | "register">("login");
  const [fullName, setFullName] = useState("");
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(false);

  const submit = async (event: React.FormEvent) => {
    event.preventDefault();
    setError("");
    setLoading(true);
    try {
      if (mode === "login") await login(email, password);
      else await register(fullName, email, password);
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "Could not connect to TengeWise.",
      );
    } finally {
      setLoading(false);
    }
  };

  const openDemo = async () => {
    setError("");
    setLoading(true);
    try {
      await login("demo@tengewise.app", "demo1234");
    } catch (caught) {
      setError(
        caught instanceof ApiError
          ? caught.message
          : "The demo account is unavailable.",
      );
    } finally {
      setLoading(false);
    }
  };

  return (
    <main className="auth-page">
      <section className="auth-story">
        <div className="auth-story__content">
          <Logo />
          <div className="auth-story__headline">
            <span className="auth-badge">
              <Sparkles size={15} /> Explainable, not mysterious
            </span>
            <h1>
              Make your money <em>make sense.</em>
            </h1>
            <p>
              TengeWise turns everyday transactions into clear habits, realistic
              budgets and insights you can actually verify.
            </p>
          </div>

          <div className="auth-preview" aria-label="Example spending overview">
            <div className="auth-preview__top">
              <span>This month</span>
              <span className="status-pill status-pill--safe">On track</span>
            </div>
            <strong>₸184,320</strong>
            <small>spent across 8 categories</small>
            <div className="auth-preview__chart">
              {[36, 48, 32, 66, 52, 78, 58, 88, 72, 94, 82, 100].map(
                (height, index) => (
                  <i key={index} style={{ height: `${height}%` }} />
                ),
              )}
            </div>
            <div className="auth-preview__insight">
              <BarChart3 size={20} />
              <span>
                <strong>12% below forecast</strong>
                Your daily average is improving
              </span>
            </div>
          </div>

          <div className="auth-story__trust">
            <span>
              <ShieldCheck size={18} /> Demo data included
            </span>
            <span>
              <Check size={18} /> No bank connection required
            </span>
          </div>
        </div>
      </section>

      <section className="auth-form-panel">
        <div className="auth-form-wrap">
          <p className="eyebrow">A clearer financial routine starts here</p>
          <h2>{mode === "login" ? "Welcome back" : "Create your workspace"}</h2>
          <p className="auth-form-wrap__intro">
            {mode === "login"
              ? "Sign in to continue exploring your spending story."
              : "Start with a secure personal account and add data at your own pace."}
          </p>

          <form onSubmit={submit} className="auth-form">
            {mode === "register" && (
              <label>
                Full name
                <input
                  autoComplete="name"
                  minLength={2}
                  onChange={(event) => setFullName(event.target.value)}
                  placeholder="Aruzhan Student"
                  required
                  value={fullName}
                />
              </label>
            )}
            <label>
              Email address
              <input
                autoComplete="email"
                onChange={(event) => setEmail(event.target.value)}
                placeholder="you@example.com"
                required
                type="email"
                value={email}
              />
            </label>
            <label>
              Password
              <input
                autoComplete={
                  mode === "login" ? "current-password" : "new-password"
                }
                minLength={8}
                onChange={(event) => setPassword(event.target.value)}
                placeholder="At least 8 characters"
                required
                type="password"
                value={password}
              />
            </label>
            {error && <p className="form-error">{error}</p>}
            <button
              className="button button--primary button--large"
              disabled={loading}
              type="submit"
            >
              {loading ? (
                <LoaderCircle className="spin" size={18} />
              ) : (
                <ArrowRight size={18} />
              )}
              {mode === "login" ? "Sign in" : "Create account"}
            </button>
          </form>

          <div className="auth-divider">
            <span>or explore instantly</span>
          </div>
          <button
            className="button button--demo"
            disabled={loading}
            onClick={openDemo}
          >
            <Sparkles size={17} /> Open demo workspace
          </button>
          <p className="auth-switch">
            {mode === "login"
              ? "New to TengeWise?"
              : "Already have an account?"}{" "}
            <button
              onClick={() => setMode(mode === "login" ? "register" : "login")}
            >
              {mode === "login" ? "Create an account" : "Sign in"}
            </button>
          </p>
        </div>
      </section>
    </main>
  );
}
