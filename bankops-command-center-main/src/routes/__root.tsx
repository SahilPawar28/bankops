import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { createRootRouteWithContext, Link, Outlet, useRouter } from "@tanstack/react-router";
import { Loader2, WifiOff, CheckCircle2 } from "lucide-react";
import { useEffect, useState, useRef } from "react";
import { AuthProvider, useAuth } from "@/lib/auth";
import { AppLayout } from "@/components/layout/AppLayout";
import { Toaster } from "@/components/ui/sonner";
import LoginPage from "./login";

function NotFoundComponent() {
  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <div className="max-w-md text-center">
        <h1 className="text-7xl font-bold text-foreground">404</h1>
        <h2 className="mt-4 text-xl font-semibold">Page not found</h2>
        <p className="mt-2 text-sm text-muted-foreground">The page you're looking for doesn't exist.</p>
        <div className="mt-6">
          <Link to="/" className="inline-flex items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90">
            Go home
          </Link>
        </div>
      </div>
    </div>
  );
}

function ErrorComponent({ error, reset }: { error: Error; reset: () => void }) {
  console.error(error);
  const router = useRouter();
  return (
    <div className="flex min-h-screen items-center justify-center bg-background px-4">
      <div className="max-w-md text-center">
        <h1 className="text-xl font-semibold">Something went wrong</h1>
        <p className="mt-2 text-sm text-muted-foreground">{error.message}</p>
        <div className="mt-6 flex flex-wrap justify-center gap-2">
          <button onClick={() => { router.invalidate(); reset(); }}
            className="inline-flex items-center justify-center rounded-md bg-primary px-4 py-2 text-sm font-medium text-primary-foreground hover:bg-primary/90">
            Try again
          </button>
          <a href="/" className="inline-flex items-center justify-center rounded-md border border-input bg-background px-4 py-2 text-sm font-medium hover:bg-accent">
            Go home
          </a>
        </div>
      </div>
    </div>
  );
}

/** Polls /api/health every 4 seconds. Shows a banner when backend is unreachable. */
function BackendStatusBanner() {
  const [offline, setOffline] = useState(false);
  const [justCameOnline, setJustCameOnline] = useState(false);
  const wasOffline = useRef(false);

  useEffect(() => {
    async function check() {
      try {
        const res = await fetch("/api/health", { signal: AbortSignal.timeout(3000) });
        if (res.ok) {
          if (wasOffline.current) {
            setJustCameOnline(true);
            setTimeout(() => setJustCameOnline(false), 3000);
          }
          wasOffline.current = false;
          setOffline(false);
        } else {
          throw new Error();
        }
      } catch {
        wasOffline.current = true;
        setOffline(true);
      }
    }

    check();
    const id = setInterval(check, 4000);
    return () => clearInterval(id);
  }, []);

  if (justCameOnline) {
    return (
      <div className="fixed bottom-4 left-1/2 -translate-x-1/2 z-50 flex items-center gap-2 rounded-lg bg-success/90 text-white px-4 py-2.5 text-sm shadow-lg backdrop-blur">
        <CheckCircle2 className="size-4" />
        Backend connected — data loading…
      </div>
    );
  }

  if (!offline) return null;

  return (
    <div className="fixed bottom-0 left-0 right-0 z-50 bg-destructive/95 text-destructive-foreground px-4 py-2.5 flex items-center justify-center gap-3 text-sm backdrop-blur">
      <WifiOff className="size-4 shrink-0" />
      <span>
        <strong>Backend offline.</strong> Open a terminal and run:{" "}
        <code className="bg-white/20 px-1.5 py-0.5 rounded font-mono text-xs">cd backend &amp;&amp; python app.py</code>
      </span>
    </div>
  );
}

function AppShell() {
  const { user, loading } = useAuth();

  if (loading) {
    return (
      <div className="min-h-screen bg-background flex items-center justify-center">
        <Loader2 className="size-8 animate-spin text-primary" />
      </div>
    );
  }

  if (!user) return <LoginPage />;

  return (
    <>
      <AppLayout />
      <BackendStatusBanner />
      <Toaster position="bottom-right" richColors />
    </>
  );
}

export const Route = createRootRouteWithContext<{ queryClient: QueryClient }>()({
  component: RootComponent,
  notFoundComponent: NotFoundComponent,
  errorComponent: ErrorComponent,
});

function RootComponent() {
  const { queryClient } = Route.useRouteContext();
  return (
    <QueryClientProvider client={queryClient}>
      <AuthProvider>
        <AppShell />
      </AuthProvider>
    </QueryClientProvider>
  );
}
