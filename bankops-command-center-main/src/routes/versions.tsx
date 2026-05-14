import { createFileRoute } from "@tanstack/react-router";
import { useState } from "react";
import { Rocket, GitCommit, X } from "lucide-react";
import { toast } from "sonner";
import { PageHeader } from "@/components/layout/PageHeader";
import { versions as initialVersions } from "@/lib/mock-data";
import { cn } from "@/lib/utils";

export const Route = createFileRoute("/versions")({ component: VersionsPage });

type Version = typeof initialVersions[number];

const tagClass: Record<Version["status"], string> = {
  Stable: "bg-success/15 text-success border-success/30",
  "In Progress": "bg-primary/15 text-primary border-primary/30",
  Deprecated: "bg-muted text-muted-foreground border-border",
};

function VersionsPage() {
  const [versionList, setVersionList] = useState<Version[]>(initialVersions);
  const [showForm, setShowForm] = useState(false);
  const [form, setForm] = useState({ version: "", description: "", author: "" });
  const [deploying, setDeploying] = useState(false);

  async function handleDeploy() {
    if (!form.version.trim() || !form.description.trim() || !form.author.trim()) {
      toast.error("All fields are required");
      return;
    }
    if (!/^v\d+\.\d+/.test(form.version.trim())) {
      toast.error("Version must follow semver format (e.g. v2.1.0)");
      return;
    }
    setDeploying(true);
    toast.loading("Deploying…", { id: "deploy" });
    await new Promise((r) => setTimeout(r, 1600));

    const newVersion: Version = {
      version: form.version.trim(),
      date: new Date().toISOString().slice(0, 10),
      author: form.author.trim(),
      description: form.description.trim(),
      status: "In Progress",
    };
    setVersionList((prev) => [newVersion, ...prev]);
    setForm({ version: "", description: "", author: "" });
    setShowForm(false);
    setDeploying(false);
    toast.success("Deployment initiated", {
      id: "deploy",
      description: `${newVersion.version} is now In Progress`,
    });
  }

  return (
    <div>
      <PageHeader
        title="Version Log"
        subtitle="Pipeline release history and deployment status."
        actions={
          <button
            onClick={() => setShowForm((v) => !v)}
            className="inline-flex items-center gap-2 px-3 py-2 rounded-md bg-primary text-primary-foreground text-sm hover:opacity-90"
          >
            <Rocket className="size-4" /> Deploy New Version
          </button>
        }
      />

      {showForm && (
        <div className="rounded-xl border border-border bg-card p-5 mb-4">
          <div className="flex items-center justify-between mb-4">
            <h2 className="font-semibold">New Deployment</h2>
            <button onClick={() => setShowForm(false)} className="p-1.5 rounded-md hover:bg-muted text-muted-foreground">
              <X className="size-4" />
            </button>
          </div>
          <div className="grid grid-cols-1 sm:grid-cols-3 gap-3">
            <label className="block">
              <span className="text-xs text-muted-foreground">Version *</span>
              <input
                placeholder="v2.1.0"
                value={form.version}
                onChange={(e) => setForm((f) => ({ ...f, version: e.target.value }))}
                className="mt-1 w-full px-3 py-2 rounded-md bg-input border border-border text-sm outline-none focus:border-primary"
              />
            </label>
            <label className="block sm:col-span-2">
              <span className="text-xs text-muted-foreground">Description *</span>
              <input
                placeholder="What changed in this release…"
                value={form.description}
                onChange={(e) => setForm((f) => ({ ...f, description: e.target.value }))}
                className="mt-1 w-full px-3 py-2 rounded-md bg-input border border-border text-sm outline-none focus:border-primary"
              />
            </label>
            <label className="block">
              <span className="text-xs text-muted-foreground">Author *</span>
              <input
                placeholder="Your name"
                value={form.author}
                onChange={(e) => setForm((f) => ({ ...f, author: e.target.value }))}
                className="mt-1 w-full px-3 py-2 rounded-md bg-input border border-border text-sm outline-none focus:border-primary"
              />
            </label>
            <div className="sm:col-span-2 flex items-end gap-2">
              <button
                onClick={handleDeploy}
                disabled={deploying}
                className="inline-flex items-center gap-2 px-4 py-2 rounded-md bg-primary text-primary-foreground text-sm hover:opacity-90 disabled:opacity-60"
              >
                <Rocket className="size-4" /> {deploying ? "Deploying…" : "Confirm Deploy"}
              </button>
              <button
                onClick={() => setShowForm(false)}
                className="px-4 py-2 rounded-md border border-border text-sm hover:bg-muted"
              >
                Cancel
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="rounded-xl border border-border bg-card p-6">
        <ol className="relative border-l border-border ml-3">
          {versionList.map((v) => (
            <li key={`${v.version}-${v.date}`} className="ml-6 pb-8 last:pb-0">
              <span className="absolute -left-[9px] flex size-4 items-center justify-center rounded-full bg-primary/20 ring-4 ring-card">
                <GitCommit className="size-3 text-primary" />
              </span>
              <div className="flex flex-wrap items-center gap-3">
                <span className="font-mono text-base font-semibold">{v.version}</span>
                <span className={cn("text-xs px-2 py-0.5 rounded-full border", tagClass[v.status])}>{v.status}</span>
                <span className="text-xs text-muted-foreground">
                  {new Date(v.date).toLocaleDateString(undefined, { month: "short", day: "numeric", year: "numeric" })}
                </span>
              </div>
              <p className="mt-1.5 text-sm text-foreground/90">{v.description}</p>
              <p className="mt-1 text-xs text-muted-foreground">by {v.author}</p>
            </li>
          ))}
        </ol>
      </div>
    </div>
  );
}
