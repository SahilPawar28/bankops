import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Plus, X, Mail, Slack, CalendarClock, Save } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout/PageHeader";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/settings")({ component: SettingsPage });

function loadFromStorage<T>(key: string, fallback: T): T {
  try {
    const v = localStorage.getItem(key);
    return v ? (JSON.parse(v) as T) : fallback;
  } catch {
    return fallback;
  }
}

function Toggle({ on, onChange }: { on: boolean; onChange: (v: boolean) => void }) {
  return (
    <button
      onClick={() => onChange(!on)}
      className={cn("relative inline-flex h-6 w-11 items-center rounded-full transition-colors",
        on ? "bg-primary" : "bg-secondary border border-border")}
    >
      <span className={cn("inline-block size-5 rounded-full bg-background shadow transition-transform",
        on ? "translate-x-5" : "translate-x-0.5")} />
    </button>
  );
}

function SettingsPage() {
  const [email, setEmail] = useState(() => loadFromStorage("bankops-email-notify", true));
  const [slack, setSlack] = useState(() => loadFromStorage("bankops-slack-notify", false));
  const [autoSched, setAutoSched] = useState(() => loadFromStorage("bankops-auto-sched", true));
  const [smtp, setSmtp] = useState(() =>
    loadFromStorage("bankops-smtp", { host: "smtp.bankops.io", port: "587", sender: "alerts@bankops.io" })
  );
  const [recipients, setRecipients] = useState<string[]>(() =>
    loadFromStorage("bankops-recipients", ["ops@bank.io", "compliance@bank.io", "ciso@bank.io"])
  );
  const [newR, setNewR] = useState("");

  const channels = [
    { key: "email", label: "Email Notifications", desc: "Send anomaly alerts and report digests via email.", on: email, set: setEmail, Icon: Mail },
    { key: "slack", label: "Slack Alerts", desc: "Forward critical alerts to your Slack workspace.", on: slack, set: setSlack, Icon: Slack },
    { key: "sched", label: "Auto-Report Scheduling", desc: "Automatically generate and dispatch scheduled reports.", on: autoSched, set: setAutoSched, Icon: CalendarClock },
  ];

  function saveChannels() {
    localStorage.setItem("bankops-email-notify", JSON.stringify(email));
    localStorage.setItem("bankops-slack-notify", JSON.stringify(slack));
    localStorage.setItem("bankops-auto-sched", JSON.stringify(autoSched));
    toast.success("Channel settings saved");
  }

  function saveSmtp() {
    if (!smtp.host.trim() || !smtp.port.trim() || !smtp.sender.trim()) {
      toast.error("All SMTP fields are required");
      return;
    }
    if (!/^\d+$/.test(smtp.port)) {
      toast.error("Port must be a number");
      return;
    }
    localStorage.setItem("bankops-smtp", JSON.stringify(smtp));
    toast.success("SMTP configuration saved");
  }

  function addRecipient() {
    const v = newR.trim();
    if (!v) return;
    if (!/^[^\s@]+@[^\s@]+\.[^\s@]+$/.test(v)) {
      toast.error("Invalid email address");
      return;
    }
    if (recipients.includes(v)) {
      toast.error("Recipient already added");
      return;
    }
    const next = [...recipients, v];
    setRecipients(next);
    localStorage.setItem("bankops-recipients", JSON.stringify(next));
    setNewR("");
    toast.success("Recipient added");
  }

  function removeRecipient(r: string) {
    const next = recipients.filter((x) => x !== r);
    setRecipients(next);
    localStorage.setItem("bankops-recipients", JSON.stringify(next));
    toast.info("Recipient removed");
  }

  return (
    <div>
      <PageHeader title="Settings & Notifications" subtitle="Configure delivery channels, SMTP, and recipients." />

      <div className="grid grid-cols-1 lg:grid-cols-2 gap-4">
        <div className="rounded-xl border border-border bg-card p-5">
          <h2 className="font-semibold">Notification Channels</h2>
          <p className="text-xs text-muted-foreground mb-4">Toggle delivery integrations.</p>
          <div className="space-y-3">
            {channels.map((c) => (
              <div key={c.key} className="flex items-center gap-3 p-3 rounded-lg border border-border bg-secondary/30">
                <div className="size-9 rounded-md bg-primary/10 grid place-items-center text-primary">
                  <c.Icon className="size-4" />
                </div>
                <div className="flex-1 min-w-0">
                  <div className="text-sm font-medium">{c.label}</div>
                  <div className="text-xs text-muted-foreground">{c.desc}</div>
                </div>
                <Toggle on={c.on} onChange={c.set} />
              </div>
            ))}
          </div>
          <button
            onClick={saveChannels}
            className="mt-4 inline-flex items-center gap-2 px-3 py-2 rounded-md bg-primary text-primary-foreground text-sm hover:opacity-90"
          >
            <Save className="size-3.5" /> Save Channels
          </button>
        </div>

        <div className="rounded-xl border border-border bg-card p-5">
          <h2 className="font-semibold">SMTP Configuration</h2>
          <p className="text-xs text-muted-foreground mb-4">Outbound mail server for alerts and reports.</p>
          <div className="space-y-3">
            <Field label="SMTP Host" value={smtp.host} onChange={(v) => setSmtp({ ...smtp, host: v })} />
            <Field label="Port" value={smtp.port} onChange={(v) => setSmtp({ ...smtp, port: v })} />
            <Field label="Sender Email" value={smtp.sender} onChange={(v) => setSmtp({ ...smtp, sender: v })} type="email" />
            <button
              onClick={saveSmtp}
              className="mt-2 inline-flex items-center gap-2 px-3 py-2 rounded-md bg-primary text-primary-foreground text-sm hover:opacity-90"
            >
              <Save className="size-3.5" /> Save Configuration
            </button>
          </div>
        </div>

        <div className="rounded-xl border border-border bg-card p-5 lg:col-span-2">
          <h2 className="font-semibold">Stakeholder Recipients</h2>
          <p className="text-xs text-muted-foreground mb-4">People who receive scheduled reports and high-severity alerts.</p>

          <div className="flex flex-col sm:flex-row gap-2 mb-4">
            <input
              value={newR}
              onChange={(e) => setNewR(e.target.value)}
              onKeyDown={(e) => e.key === "Enter" && addRecipient()}
              placeholder="email@company.com"
              className="flex-1 px-3 py-2 rounded-md bg-input border border-border text-sm outline-none focus:border-primary"
            />
            <button
              onClick={addRecipient}
              className="inline-flex items-center justify-center gap-1.5 px-3 py-2 rounded-md bg-primary text-primary-foreground text-sm hover:opacity-90"
            >
              <Plus className="size-4" /> Add
            </button>
          </div>

          <ul className="divide-y divide-border rounded-lg border border-border overflow-hidden">
            {recipients.map((r) => (
              <li key={r} className="flex items-center gap-3 px-4 py-3 bg-secondary/20">
                <Mail className="size-4 text-muted-foreground" />
                <span className="text-sm flex-1">{r}</span>
                <button
                  onClick={() => removeRecipient(r)}
                  className="p-1.5 rounded-md hover:bg-destructive/15 text-muted-foreground hover:text-destructive"
                  aria-label={`Remove ${r}`}
                >
                  <X className="size-4" />
                </button>
              </li>
            ))}
            {recipients.length === 0 && (
              <li className="px-4 py-6 text-center text-sm text-muted-foreground bg-secondary/10">No recipients yet.</li>
            )}
          </ul>
        </div>
      </div>
    </div>
  );
}

function Field({ label, value, onChange, type = "text" }: { label: string; value: string; onChange: (v: string) => void; type?: string }) {
  return (
    <label className="block">
      <span className="text-xs text-muted-foreground">{label}</span>
      <input
        type={type}
        value={value}
        onChange={(e) => onChange(e.target.value)}
        className="mt-1 w-full px-3 py-2 rounded-md bg-input border border-border text-sm outline-none focus:border-primary"
      />
    </label>
  );
}
