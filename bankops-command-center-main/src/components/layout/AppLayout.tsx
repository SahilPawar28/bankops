import { useState, useEffect, useRef } from "react";
import { Link, Outlet, useRouterState } from "@tanstack/react-router";
import {
  LayoutDashboard, ArrowLeftRight, ShieldAlert, FileText, GitBranch,
  Settings, Bell, Menu, X, CircleDot, AlertTriangle, Info, CheckCircle2, LogOut,
} from "lucide-react";
import { cn } from "@/lib/utils";
import { useAuth } from "@/lib/auth";

type Notification = { id: string; type: "high" | "medium" | "low"; message: string; time: string; read: boolean; };
const initialNotifications: Notification[] = [
  { id: "1", type: "high",   message: "5 high-severity transactions flagged in the last hour.", time: "2 min ago",  read: false },
  { id: "2", type: "medium", message: "Pipeline run completed with 122 anomalies detected.",   time: "18 min ago", read: false },
  { id: "3", type: "low",    message: "Daily report generated and saved to Firebase Storage.",  time: "1 hr ago",   read: true  },
  { id: "4", type: "medium", message: "ML model scored 50 transactions above threshold.",       time: "3 hr ago",   read: true  },
];

const nav = [
  { to: "/", label: "Dashboard", icon: LayoutDashboard },
  { to: "/transactions", label: "Transactions", icon: ArrowLeftRight },
  { to: "/anomalies", label: "Anomaly Detection", icon: ShieldAlert },
  { to: "/reports", label: "Reports", icon: FileText },
  { to: "/versions", label: "Version Log", icon: GitBranch },
  { to: "/settings", label: "Settings", icon: Settings },
] as const;

function NotificationIcon({ type }: { type: Notification["type"] }) {
  if (type === "high") return <AlertTriangle className="size-3.5 text-destructive" />;
  if (type === "medium") return <Info className="size-3.5 text-warning" />;
  return <CheckCircle2 className="size-3.5 text-success" />;
}

export function AppLayout() {
  const { user, signOut } = useAuth();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [notifOpen, setNotifOpen] = useState(false);
  const [notifications, setNotifications] = useState<Notification[]>(initialNotifications);
  const path = useRouterState({ select: (s) => s.location.pathname });
  const [now, setNow] = useState<Date | null>(null);
  const bellRef = useRef<HTMLDivElement>(null);

  const userInitials = user?.email ? user.email.slice(0, 2).toUpperCase() : "??";
  const userLabel = user?.displayName ?? user?.email ?? "User";

  useEffect(() => {
    setNow(new Date());
    const t = setInterval(() => setNow(new Date()), 1000);
    return () => clearInterval(t);
  }, []);

  useEffect(() => setSidebarOpen(false), [path]);

  useEffect(() => {
    function handleClick(e: MouseEvent) {
      if (bellRef.current && !bellRef.current.contains(e.target as Node)) {
        setNotifOpen(false);
      }
    }
    if (notifOpen) document.addEventListener("mousedown", handleClick);
    return () => document.removeEventListener("mousedown", handleClick);
  }, [notifOpen]);

  const unreadCount = notifications.filter((n) => !n.read).length;

  function markAllRead() {
    setNotifications((prev) => prev.map((n) => ({ ...n, read: true })));
  }

  function dismiss(id: string) {
    setNotifications((prev) => prev.filter((n) => n.id !== id));
  }

  return (
    <div className="min-h-screen flex w-full bg-background text-foreground">
      <aside
        className={cn(
          "fixed lg:static inset-y-0 left-0 z-40 w-64 bg-sidebar border-r border-sidebar-border flex flex-col transition-transform",
          sidebarOpen ? "translate-x-0" : "-translate-x-full lg:translate-x-0"
        )}
      >
        <div className="h-16 flex items-center gap-2 px-5 border-b border-sidebar-border">
          <div className="size-8 rounded-md bg-primary/20 grid place-items-center">
            <CircleDot className="size-4 text-primary" />
          </div>
          <div className="leading-tight">
            <div className="font-semibold tracking-tight text-sidebar-foreground">BankOps</div>
            <div className="text-[10px] uppercase tracking-wider text-muted-foreground">Automation Suite</div>
          </div>
        </div>

        <nav className="flex-1 p-3 space-y-1">
          {nav.map((item) => {
            const active = item.to === "/" ? path === "/" : path.startsWith(item.to);
            const Icon = item.icon;
            return (
              <Link
                key={item.to}
                to={item.to}
                className={cn(
                  "flex items-center gap-3 rounded-md px-3 py-2 text-sm transition-colors",
                  active
                    ? "bg-sidebar-accent text-sidebar-accent-foreground border border-sidebar-border"
                    : "text-sidebar-foreground/80 hover:bg-sidebar-accent/60 hover:text-sidebar-foreground"
                )}
              >
                <Icon className="size-4" />
                <span>{item.label}</span>
              </Link>
            );
          })}
        </nav>

        <div className="p-3 border-t border-sidebar-border">
          <div className="rounded-md bg-sidebar-accent/60 border border-sidebar-border px-3 py-2.5">
            <div className="flex items-center gap-2">
              <span className="relative flex size-2">
                <span className="absolute inline-flex h-full w-full rounded-full bg-success opacity-75 animate-ping" />
                <span className="relative inline-flex size-2 rounded-full bg-success" />
              </span>
              <span className="text-xs font-medium text-sidebar-foreground">Pipeline Live</span>
            </div>
            <div className="mt-1 text-[11px] text-muted-foreground">All systems operational</div>
          </div>
        </div>
      </aside>

      {sidebarOpen && (
        <button
          aria-label="Close sidebar"
          className="fixed inset-0 z-30 bg-black/60 lg:hidden"
          onClick={() => setSidebarOpen(false)}
        />
      )}

      <div className="flex-1 flex flex-col min-w-0">
        <header className="h-16 border-b border-border bg-card/40 backdrop-blur flex items-center px-4 lg:px-6 gap-3">
          <button
            className="lg:hidden p-2 rounded-md hover:bg-muted"
            onClick={() => setSidebarOpen((v) => !v)}
            aria-label="Toggle sidebar"
          >
            {sidebarOpen ? <X className="size-5" /> : <Menu className="size-5" />}
          </button>

          <div className="text-sm text-muted-foreground hidden sm:block">
            {now ? (
              <>
                {now.toLocaleDateString(undefined, { weekday: "long", month: "short", day: "numeric", year: "numeric" })}
                <span className="mx-2 text-border">·</span>
                <span className="font-mono text-foreground">{now.toLocaleTimeString()}</span>
              </>
            ) : null}
          </div>

          <div className="ml-auto flex items-center gap-3">
            <div ref={bellRef} className="relative">
              <button
                onClick={() => setNotifOpen((v) => !v)}
                className="relative p-2 rounded-md hover:bg-muted"
                aria-label="Notifications"
              >
                <Bell className="size-5" />
                {unreadCount > 0 && (
                  <span className="absolute top-1 right-1 min-w-4 h-4 px-1 rounded-full bg-destructive text-destructive-foreground text-[10px] font-semibold grid place-items-center">
                    {unreadCount}
                  </span>
                )}
              </button>

              {notifOpen && (
                <div className="absolute right-0 top-full mt-2 w-80 rounded-xl border border-border bg-popover shadow-xl z-50">
                  <div className="flex items-center justify-between px-4 py-3 border-b border-border">
                    <span className="font-semibold text-sm">Notifications</span>
                    {unreadCount > 0 && (
                      <button onClick={markAllRead} className="text-xs text-primary hover:underline">
                        Mark all read
                      </button>
                    )}
                  </div>
                  <ul className="max-h-80 overflow-y-auto divide-y divide-border">
                    {notifications.length === 0 && (
                      <li className="px-4 py-6 text-center text-sm text-muted-foreground">All caught up!</li>
                    )}
                    {notifications.map((n) => (
                      <li
                        key={n.id}
                        className={cn("px-4 py-3 flex items-start gap-3 hover:bg-secondary/30", !n.read && "bg-primary/5")}
                      >
                        <div className="mt-0.5 shrink-0">
                          <NotificationIcon type={n.type} />
                        </div>
                        <div className="flex-1 min-w-0">
                          <p className={cn("text-xs leading-snug", !n.read && "font-medium text-foreground", n.read && "text-muted-foreground")}>
                            {n.message}
                          </p>
                          <p className="text-[11px] text-muted-foreground mt-1">{n.time}</p>
                        </div>
                        <button
                          onClick={() => dismiss(n.id)}
                          className="shrink-0 p-1 rounded hover:bg-muted text-muted-foreground"
                          aria-label="Dismiss"
                        >
                          <X className="size-3" />
                        </button>
                      </li>
                    ))}
                  </ul>
                </div>
              )}
            </div>

            <div className="flex items-center gap-2.5">
              <div className="text-right hidden sm:block leading-tight">
                <div className="text-sm font-medium truncate max-w-[140px]">{userLabel}</div>
                <div className="text-[11px] text-muted-foreground">Operations</div>
              </div>
              <div className="size-9 rounded-full bg-gradient-to-br from-primary to-chart-5 grid place-items-center text-sm font-semibold text-primary-foreground">
                {userInitials}
              </div>
              <button
                onClick={() => signOut()}
                className="p-2 rounded-md hover:bg-muted text-muted-foreground hover:text-foreground"
                title="Sign out"
              >
                <LogOut className="size-4" />
              </button>
            </div>
          </div>
        </header>

        <main className="flex-1 p-4 lg:p-6 overflow-x-hidden">
          <Outlet />
        </main>
      </div>
    </div>
  );
}
