import { useMemo, useState } from "react";
import { Link } from "@tanstack/react-router";
import { CheckCircle2, Lightbulb, Paperclip, Sparkles } from "lucide-react";
import { toast } from "sonner";
import { Button } from "@/components/ui/button";
import { Input } from "@/components/ui/input";
import { Label } from "@/components/ui/label";
import { Textarea } from "@/components/ui/textarea";
import {
  ARTICLES,
  CATEGORIES,
  DEMO_NOW,
  PRIORITY_LABEL,
  type Category,
  type Priority,
} from "@/lib/data";
import { nowIso, useStore } from "@/lib/store";
import { Chip } from "./chips";
import { cn } from "@/lib/utils";

const KEYWORDS: Record<Category, string[]> = {
  VPN: ["vpn", "globalprotect", "remote", "gateway"],
  Network: ["wifi", "wi-fi", "internet", "network", "printer", "ethernet"],
  "Account & Password": ["password", "locked", "okta", "mfa", "login", "sign in", "access"],
  Software: ["install", "license", "adobe", "teams", "software", "app"],
  Hardware: ["laptop", "monitor", "dock", "keyboard", "charger", "power", "screen"],
  System: ["outlook", "slow", "crash", "blue screen", "update", "freeze"],
};
const IMPACTS = [
  "Just me, minor inconvenience",
  "Can't do part of my job",
  "Can't work at all",
  "Multiple people blocked",
];
const URGENCY: Priority[] = ["low", "medium", "high", "critical"];

function suggest(text: string): { category: Category; priority: Priority; score: number } | null {
  const t = text.toLowerCase();
  let best: Category | null = null;
  let score = 0;
  for (const c of CATEGORIES) {
    const s = KEYWORDS[c].filter((k) => t.includes(k)).length;
    if (s > score) {
      score = s;
      best = c;
    }
  }
  if (!best) return null;
  const priority: Priority = /(can't work|cannot work|everyone|whole|all of us|urgent|outage)/.test(
    t,
  )
    ? "high"
    : /(locked|deadline|client)/.test(t)
      ? "medium"
      : "low";
  return { category: best, priority, score };
}

export function IntakeForm({ compact, onDone }: { compact?: boolean; onDone?: () => void }) {
  const { createTicket } = useStore();
  const [f, setF] = useState({
    subject: "",
    description: "",
    category: "" as Category | "",
    device: "",
    impact: "",
    urgency: "" as Priority | "",
    email: "",
    files: [] as string[],
  });
  const [errors, setErrors] = useState<Record<string, string>>({});
  const [done, setDone] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);
  const set = (k: keyof typeof f, v: unknown) => setF((p) => ({ ...p, [k]: v }));

  const text = `${f.subject} ${f.description}`;
  const ai = useMemo(() => (text.trim().length > 8 ? suggest(text) : null), [text]);
  const articles = useMemo(() => {
    const cat = f.category || ai?.category;
    if (!cat) return [];
    return ARTICLES.filter((a) => a.category === cat).slice(0, 3);
  }, [f.category, ai]);

  function submit(e: React.FormEvent) {
    e.preventDefault();
    const er: Record<string, string> = {};
    if (f.subject.trim().length < 5) er["subject"] = "Add a short subject (at least 5 characters).";
    if (f.description.trim().length < 20)
      er["description"] = "Describe the issue in a little more detail (20+ characters).";
    if (!f.category) er["category"] = "Choose a category.";
    if (!f.urgency) er["urgency"] = "Choose an urgency.";
    if (!/^[^@\s]+@[^@\s]+\.[^@\s]+$/.test(f.email)) er["email"] = "Enter a valid work email.";
    setErrors(er);
    if (Object.keys(er).length) {
      toast.error("Please fix the highlighted fields");
      return;
    }
    setSubmitting(true);
    setTimeout(() => {
      const name = (f.email.split("@")[0] ?? "")
        .split(".")
        .map((p) => (p[0]?.toUpperCase() ?? "") + p.slice(1))
        .join(" ");
      const cat = f.category as Category;
      const id = createTicket({
        subject: f.subject,
        description: f.description,
        requester: { name, email: f.email, dept: "—", title: "Employee", location: "—" },
        device: f.device || "Not specified",
        impact: f.impact || "Not specified",
        attachments: f.files.map((n) => ({ name: n, size: "—" })),
        category: cat,
        priority: f.urgency as Priority,
        status: "new",
        assignee: null,
        team: "Service Desk L1",
        created: nowIso(),
        slaDue: new Date(DEMO_NOW.getTime() + 8 * 3600_000).toISOString(),
        firstResponseMin: null,
        resolvedAt: null,
        ai: {
          diagnosis: "Awaiting analysis — not enough history for this new ticket yet.",
          nextSteps: ["Review the request and confirm category"],
          confidence: ai?.category === cat ? 60 : 45,
          explanation: "Classification based only on keywords in the subject and description.",
          articles: articles.map((a) => a.id),
          draft: "",
        },
        steps: [
          { label: "Triage request", done: false },
          { label: "Investigate", done: false },
          { label: "Resolve and confirm", done: false },
        ],
        jira: null,
        resolution: "",
        messages: [
          { id: "m1", kind: "requester", author: name, body: f.description, at: nowIso() },
        ],
        activity: [
          {
            id: "a1",
            kind: "integration",
            text: "Ticket created from intake form",
            actor: "Web intake",
            at: nowIso(),
          },
        ],
      });
      setSubmitting(false);
      setDone(id);
      toast.success(`Ticket ${id} created`);
    }, 600);
  }

  if (done)
    return (
      <div className="flex flex-col items-center gap-3 py-10 text-center">
        <CheckCircle2 className="size-10 text-success" />
        <h3 className="text-lg font-semibold">Request received</h3>
        <p className="max-w-sm text-sm text-muted-foreground">
          Your ticket ID is <span className="font-mono font-medium text-foreground">{done}</span>.
          You'll get an email confirmation, and the service desk typically responds within 1
          business hour.
        </p>
        <div className="flex gap-2">
          <Button
            variant="outline"
            onClick={() => {
              setDone(null);
              setF({
                subject: "",
                description: "",
                category: "",
                device: "",
                impact: "",
                urgency: "",
                email: "",
                files: [],
              });
            }}
          >
            Submit another
          </Button>
          <Button asChild onClick={onDone}>
            <Link to="/tickets/$ticketId" params={{ ticketId: done }}>
              View ticket
            </Link>
          </Button>
        </div>
      </div>
    );

  const err = (k: string) => errors[k] && <p className="mt-1 text-xs text-danger">{errors[k]}</p>;
  const field = "space-y-1.5";

  return (
    <form onSubmit={submit} noValidate className={cn("grid gap-6", !compact && "lg:grid-cols-12")}>
      <div className={cn("space-y-4", !compact && "lg:col-span-8")}>
        <div className={field}>
          <Label htmlFor="subject">Subject</Label>
          <Input
            id="subject"
            value={f.subject}
            onChange={(e) => set("subject", e.target.value)}
            placeholder="e.g. VPN won't connect from home"
            aria-invalid={!!errors["subject"]}
          />
          {err("subject")}
        </div>
        <div className={field}>
          <Label htmlFor="desc">What's happening?</Label>
          <Textarea
            id="desc"
            rows={5}
            value={f.description}
            onChange={(e) => set("description", e.target.value)}
            placeholder="What were you trying to do, what happened instead, and any error messages."
            aria-invalid={!!errors["description"]}
          />
          {err("description")}
        </div>
        <fieldset className={field}>
          <legend className="mb-1.5 text-sm font-medium">Category</legend>
          <div className="flex flex-wrap gap-1.5">
            {[...CATEGORIES, "Other" as const].map((c) => (
              <button
                type="button"
                key={c}
                onClick={() => set("category", c === "Other" ? "System" : c)}
                aria-pressed={f.category === c}
                className={cn(
                  "rounded-md border px-2.5 py-1 text-sm transition-colors hover:bg-muted",
                  f.category === c &&
                    "border-primary bg-primary text-primary-foreground hover:bg-primary",
                )}
              >
                {c}
              </button>
            ))}
          </div>
          {err("category")}
        </fieldset>
        {ai && (
          <div className="flex flex-wrap items-center gap-2 rounded-md border border-dashed bg-muted/50 px-3 py-2 text-sm">
            <Sparkles className="size-4 text-terracotta" />
            <span className="text-muted-foreground">Suggested:</span>
            <Chip tone="neutral">{ai.category}</Chip>
            <Chip tone={ai.priority === "high" ? "warning" : "neutral"}>
              {PRIORITY_LABEL[ai.priority]} urgency
            </Chip>
            <span className="text-xs text-muted-foreground">from keywords in your description</span>
            <Button
              type="button"
              size="sm"
              variant="outline"
              className="ml-auto h-7"
              onClick={() => {
                set("category", ai.category);
                set("urgency", ai.priority);
              }}
            >
              Apply
            </Button>
          </div>
        )}
        <div className="grid gap-4 sm:grid-cols-2">
          <div className={field}>
            <Label htmlFor="device">Affected device or system</Label>
            <Input
              id="device"
              value={f.device}
              onChange={(e) => set("device", e.target.value)}
              placeholder="e.g. MacBook Pro, Outlook"
            />
          </div>
          <div className={field}>
            <Label htmlFor="email">Your work email</Label>
            <Input
              id="email"
              type="email"
              value={f.email}
              onChange={(e) => set("email", e.target.value)}
              placeholder="name@halden.co"
              aria-invalid={!!errors["email"]}
            />
            {err("email")}
          </div>
          <div className={field}>
            <Label htmlFor="impact">Business impact</Label>
            <select
              id="impact"
              value={f.impact}
              onChange={(e) => set("impact", e.target.value)}
              className="h-9 w-full rounded-md border bg-card px-2 text-sm"
            >
              <option value="">Select…</option>
              {IMPACTS.map((i) => (
                <option key={i}>{i}</option>
              ))}
            </select>
          </div>
          <div className={field}>
            <Label htmlFor="urgency">Urgency</Label>
            <select
              id="urgency"
              value={f.urgency}
              onChange={(e) => set("urgency", e.target.value)}
              aria-invalid={!!errors["urgency"]}
              className="h-9 w-full rounded-md border bg-card px-2 text-sm"
            >
              <option value="">Select…</option>
              {URGENCY.map((u) => (
                <option key={u} value={u}>
                  {PRIORITY_LABEL[u]}
                </option>
              ))}
            </select>
            {err("urgency")}
          </div>
        </div>
        <div className={field}>
          <Label htmlFor="files" className="flex items-center gap-1.5">
            <Paperclip className="size-3.5" /> Attachments{" "}
            <span className="font-normal text-muted-foreground">(optional)</span>
          </Label>
          <Input
            id="files"
            type="file"
            multiple
            onChange={(e) =>
              set(
                "files",
                Array.from(e.target.files ?? []).map((x) => x.name),
              )
            }
          />
        </div>
        <div className="flex justify-end gap-2 pt-2">
          {onDone && (
            <Button type="button" variant="ghost" onClick={onDone}>
              Cancel
            </Button>
          )}
          <Button type="submit" disabled={submitting}>
            {submitting ? "Submitting…" : "Submit request"}
          </Button>
        </div>
      </div>
      <aside className={cn("space-y-3", !compact && "lg:col-span-4")}>
        <div className="surface p-4">
          <div className="mb-2 flex items-center gap-2 text-sm font-medium">
            <Lightbulb className="size-4 text-terracotta" /> Try these first
          </div>
          {articles.length === 0 ? (
            <p className="text-sm text-muted-foreground">
              Describe your issue and relevant guides will appear here.
            </p>
          ) : (
            <ul className="space-y-2">
              {articles.map((a) => (
                <li key={a.id}>
                  <Link
                    to="/knowledge/$articleId"
                    params={{ articleId: a.id }}
                    target="_blank"
                    className="block rounded-md border p-2.5 text-sm hover:bg-muted"
                  >
                    <div className="font-medium">{a.title}</div>
                    <div className="mt-0.5 text-xs text-muted-foreground">
                      {a.id} · {a.helpful}% found helpful
                    </div>
                  </Link>
                </li>
              ))}
            </ul>
          )}
        </div>
      </aside>
    </form>
  );
}
