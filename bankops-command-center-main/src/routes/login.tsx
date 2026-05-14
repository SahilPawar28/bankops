import { createFileRoute, useNavigate } from "@tanstack/react-router";
import { useState } from "react";
import { CircleDot, Eye, EyeOff, Loader2, ShieldCheck } from "lucide-react";
import { useAuth } from "@/lib/auth";

export const Route = createFileRoute("/login")({ component: LoginPage });

export default function LoginPage() {
  const { signIn, resetPassword, user } = useAuth();
  const navigate = useNavigate();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [showPass, setShowPass] = useState(false);
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [resetSent, setResetSent] = useState(false);
  const [mode, setMode] = useState<"login" | "reset">("login");

  if (user) {
    navigate({ to: "/" });
    return null;
  }

  async function handleLogin(e: React.FormEvent) {
    e.preventDefault();
    setError("");
    setLoading(true);
    try {
      await signIn(email, password);
      navigate({ to: "/" });
    } catch (err: any) {
      const code = err?.code ?? "";
      if (code === "auth/invalid-credential" || code === "auth/user-not-found" || code === "auth/wrong-password") {
        setError("Invalid email or password.");
      } else if (code === "auth/too-many-requests") {
        setError("Too many attempts. Try again later or reset your password.");
      } else {
        setError("Login failed. Check your credentials and try again.");
      }
    } finally {
      setLoading(false);
    }
  }

  async function handleReset(e: React.FormEvent) {
    e.preventDefault();
    if (!email) { setError("Enter your email address first."); return; }
    setError("");
    setLoading(true);
    try {
      await resetPassword(email);
      setResetSent(true);
    } catch {
      setError("Could not send reset email. Check the address and try again.");
    } finally {
      setLoading(false);
    }
  }

  return (
    <div className="min-h-screen bg-background flex items-center justify-center px-4">
      <div className="w-full max-w-sm">
        {/* Logo */}
        <div className="flex flex-col items-center mb-8">
          <div className="size-12 rounded-xl bg-primary/20 grid place-items-center mb-3">
            <CircleDot className="size-6 text-primary" />
          </div>
          <h1 className="text-2xl font-semibold tracking-tight">BankOps</h1>
          <p className="text-sm text-muted-foreground mt-1">Automation Suite — Internal Portal</p>
        </div>

        <div className="rounded-xl border border-border bg-card p-6 shadow-lg">
          {mode === "login" ? (
            <>
              <h2 className="font-semibold mb-1">Sign in to your account</h2>
              <p className="text-xs text-muted-foreground mb-5">
                Authorised personnel only. Activity is logged.
              </p>
              <form onSubmit={handleLogin} className="space-y-4">
                <div>
                  <label className="text-xs font-medium text-muted-foreground block mb-1.5">
                    Work Email
                  </label>
                  <input
                    type="email"
                    autoComplete="email"
                    value={email}
                    onChange={(e) => setEmail(e.target.value)}
                    required
                    placeholder="you@bank.io"
                    className="w-full px-3 py-2 rounded-md bg-input border border-border text-sm outline-none focus:border-primary"
                  />
                </div>
                <div>
                  <label className="text-xs font-medium text-muted-foreground block mb-1.5">
                    Password
                  </label>
                  <div className="relative">
                    <input
                      type={showPass ? "text" : "password"}
                      autoComplete="current-password"
                      value={password}
                      onChange={(e) => setPassword(e.target.value)}
                      required
                      placeholder="••••••••"
                      className="w-full px-3 py-2 pr-10 rounded-md bg-input border border-border text-sm outline-none focus:border-primary"
                    />
                    <button
                      type="button"
                      onClick={() => setShowPass((v) => !v)}
                      className="absolute right-3 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
                    >
                      {showPass ? <EyeOff className="size-4" /> : <Eye className="size-4" />}
                    </button>
                  </div>
                </div>

                {error && (
                  <p className="text-xs text-destructive bg-destructive/10 border border-destructive/20 rounded-md px-3 py-2">
                    {error}
                  </p>
                )}

                <button
                  type="submit"
                  disabled={loading}
                  className="w-full py-2 rounded-md bg-primary text-primary-foreground text-sm font-medium hover:opacity-90 disabled:opacity-60 flex items-center justify-center gap-2"
                >
                  {loading && <Loader2 className="size-4 animate-spin" />}
                  {loading ? "Signing in..." : "Sign In"}
                </button>
              </form>
              <button
                onClick={() => { setMode("reset"); setError(""); }}
                className="w-full mt-3 text-xs text-muted-foreground hover:text-foreground text-center"
              >
                Forgot password?
              </button>
            </>
          ) : (
            <>
              <h2 className="font-semibold mb-1">Reset password</h2>
              <p className="text-xs text-muted-foreground mb-5">
                Enter your work email and we'll send a reset link.
              </p>
              {resetSent ? (
                <div className="text-center py-4">
                  <ShieldCheck className="size-8 text-success mx-auto mb-2" />
                  <p className="text-sm font-medium">Reset email sent</p>
                  <p className="text-xs text-muted-foreground mt-1">Check your inbox at {email}</p>
                  <button
                    onClick={() => { setMode("login"); setResetSent(false); }}
                    className="mt-4 text-xs text-primary hover:underline"
                  >
                    Back to sign in
                  </button>
                </div>
              ) : (
                <form onSubmit={handleReset} className="space-y-4">
                  <div>
                    <label className="text-xs font-medium text-muted-foreground block mb-1.5">Work Email</label>
                    <input
                      type="email"
                      value={email}
                      onChange={(e) => setEmail(e.target.value)}
                      required
                      placeholder="you@bank.io"
                      className="w-full px-3 py-2 rounded-md bg-input border border-border text-sm outline-none focus:border-primary"
                    />
                  </div>
                  {error && (
                    <p className="text-xs text-destructive bg-destructive/10 border border-destructive/20 rounded-md px-3 py-2">{error}</p>
                  )}
                  <button
                    type="submit"
                    disabled={loading}
                    className="w-full py-2 rounded-md bg-primary text-primary-foreground text-sm font-medium hover:opacity-90 disabled:opacity-60 flex items-center justify-center gap-2"
                  >
                    {loading && <Loader2 className="size-4 animate-spin" />}
                    Send Reset Link
                  </button>
                  <button
                    type="button"
                    onClick={() => { setMode("login"); setError(""); }}
                    className="w-full text-xs text-muted-foreground hover:text-foreground text-center"
                  >
                    Back to sign in
                  </button>
                </form>
              )}
            </>
          )}
        </div>

        <p className="text-center text-[11px] text-muted-foreground mt-5">
          BankOps v1.4.2 · Authorised access only · All sessions are monitored
        </p>
      </div>
    </div>
  );
}
