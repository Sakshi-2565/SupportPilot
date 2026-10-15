import { createFileRoute, Link } from "@tanstack/react-router";
import { useEffect, useState } from "react";
import { BarChart3, BookOpen, CheckCircle2, Plug, Settings, ShieldCheck } from "lucide-react";
import { AppShell, PageHeader } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { ARTICLES, DEMO_NOW } from "@/lib/data";
import { useStore } from "@/lib/store";
import { toast } from "sonner";

export const Route = createFileRoute("/$section")({ component: WorkspacePage });

const pageConfig = {
  analytics: {
    title: "Analytics",
    icon: BarChart3,
    description: "A live summary of ticket workload and service levels.",
  },
  integrations: {
    title: "Integrations",
    icon: Plug,
    description: "Connected services shown in this sample workspace.",
  },
  settings: {
    title: "Settings",
    icon: Settings,
    description: "Workspace preferences for this browser session.",
  },
} as const;

function WorkspacePage() {
  const { section } = Route.useParams();
  const { tickets } = useStore();
  const [digest, setDigest] = useState(true);
  useEffect(() => {
    const saved = localStorage.getItem("supportpilot:daily-summary");
    if (saved !== null) setDigest(saved === "enabled");
  }, []);
  const config = pageConfig[section as keyof typeof pageConfig];
  if (!config)
    return (
      <AppShell title="Page not found">
        <div className="surface p-8 text-center">
          <h2 className="font-semibold">Page not found</h2>
          <Button asChild variant="outline" className="mt-4">
            <Link to="/">Return to overview</Link>
          </Button>
        </div>
      </AppShell>
    );

  if (section === "analytics") {
    const open = tickets.filter((t) => t.status !== "resolved").length;
    const resolved = tickets.filter((t) => t.status === "resolved").length;
    const unassigned = tickets.filter((t) => t.status !== "resolved" && !t.assignee).length;
    const risks = tickets.filter(
      (t) =>
        t.status !== "resolved" && new Date(t.slaDue).getTime() < DEMO_NOW.getTime() + 120 * 60_000,
    ).length;
    const byCategory = [...new Set(tickets.map((t) => t.category))].map((c) => ({
      label: c,
      count: tickets.filter((t) => t.category === c && t.status !== "resolved").length,
    }));
    return (
      <AppShell title={config.title}>
        <PageHeader title={config.title} subtitle={config.description} />
        <div className="grid gap-3 sm:grid-cols-2 xl:grid-cols-4">
          {[
            ["Open tickets", open],
            ["Resolved", resolved],
            ["Unassigned", unassigned],
            ["SLA due within 2 hours", risks],
          ].map(([label, value]) => (
            <div key={label} className="surface p-4">
              <p className="text-xs text-muted-foreground">{label}</p>
              <p className="mt-2 text-2xl font-semibold tabular-nums">{value}</p>
            </div>
          ))}
        </div>
        <section className="surface mt-4 p-4">
          <h2 className="font-semibold">Open tickets by category</h2>
          <div className="mt-4 space-y-3">
            {byCategory.map(({ label, count }) => (
              <div key={label}>
                <div className="mb-1 flex justify-between text-sm">
                  <span>{label}</span>
                  <span className="tabular-nums text-muted-foreground">{count}</span>
                </div>
                <div className="h-2 rounded-full bg-muted">
                  <div
                    className="h-2 rounded-full bg-chart-1"
                    style={{ width: `${(count / Math.max(open, 1)) * 100}%` }}
                  />
                </div>
              </div>
            ))}
          </div>
          <p className="mt-4 text-xs text-muted-foreground">
            Figures are calculated from the sample tickets in this workspace.
          </p>
        </section>
      </AppShell>
    );
  }

  if (section === "integrations")
    return (
      <AppShell title={config.title}>
        <PageHeader title={config.title} subtitle={config.description} />
        <div className="grid gap-3 md:grid-cols-2">
          {[
            {
              name: "Jira Service Management",
              detail: "Issue linking · Sample connection",
              icon: CheckCircle2,
            },
            {
              name: "Knowledge Base",
              detail: `${ARTICLES.length} local support guides`,
              icon: BookOpen,
            },
            {
              name: "Identity provider",
              detail: "Sign-in integration · Not configured",
              icon: ShieldCheck,
            },
          ].map((item) => (
            <section key={item.name} className="surface flex items-start gap-3 p-4">
              <item.icon className="mt-0.5 size-5 text-muted-foreground" />
              <div className="min-w-0 flex-1">
                <h2 className="font-semibold">{item.name}</h2>
                <p className="mt-1 text-sm text-muted-foreground">{item.detail}</p>
              </div>
              <span className="rounded border px-2 py-1 text-xs text-muted-foreground">
                {item.name === "Jira Service Management"
                  ? `${tickets.filter((t) => t.jira).length} linked`
                  : item.name === "Knowledge Base"
                    ? "Available"
                    : "Setup required"}
              </span>
            </section>
          ))}
        </div>
        <p className="mt-4 text-xs text-muted-foreground">
          This prototype displays sample connection status; no external services are connected.
        </p>
      </AppShell>
    );

  return (
    <AppShell title={config.title}>
      <PageHeader title={config.title} subtitle={config.description} />
      <section className="surface max-w-2xl divide-y">
        <div className="flex items-center justify-between gap-4 p-4">
          <div>
            <h2 className="font-medium">Daily email summary</h2>
            <p className="text-sm text-muted-foreground">
              Keep a local preference for a daily service desk summary.
            </p>
          </div>
          <input
            aria-label="Daily email summary"
            type="checkbox"
            checked={digest}
            onChange={(e) => setDigest(e.target.checked)}
          />
        </div>
        <div className="p-4">
          <h2 className="font-medium">Workspace details</h2>
          <p className="mt-1 text-sm text-muted-foreground">
            Service desk · {tickets.length} sample tickets · {ARTICLES.length} knowledge guides
          </p>
          <Button
            variant="outline"
            className="mt-3"
            onClick={() => {
              localStorage.setItem("supportpilot:daily-summary", digest ? "enabled" : "disabled");
              toast.success("Preference saved in this browser");
            }}
          >
            Save preferences
          </Button>
        </div>
      </section>
      <p className="mt-3 text-xs text-muted-foreground">
        Account, notification delivery, and theme settings are not connected to a backend.
      </p>
    </AppShell>
  );
}
