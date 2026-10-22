import { createFileRoute, Link } from "@tanstack/react-router";
import { useState } from "react";
import { Search } from "lucide-react";
import { AppShell, PageHeader } from "@/components/app-shell";
import { ARTICLES, CATEGORIES } from "@/lib/data";

export const Route = createFileRoute("/knowledge/")({ component: KnowledgeIndex });

function KnowledgeIndex() {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("");
  const filtered = ARTICLES.filter(
    (a) =>
      (!category || a.category === category) &&
      (!query || `${a.title} ${a.summary} ${a.id}`.toLowerCase().includes(query.toLowerCase())),
  );
  return (
    <AppShell title="Knowledge Base">
      <PageHeader title="Knowledge Base" subtitle={`${ARTICLES.length} support guides`} />
      <div className="mb-4 flex flex-wrap gap-2">
        <label className="relative min-w-56 flex-1">
          <Search className="absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
          <span className="sr-only">Search guides</span>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Search guides…"
            className="h-9 w-full rounded-md border bg-card pl-8 pr-3 text-sm"
          />
        </label>
        <select
          className="h-9 rounded-md border bg-card px-2 text-sm"
          value={category}
          onChange={(e) => setCategory(e.target.value)}
        >
          <option value="">All categories</option>
          {CATEGORIES.map((c) => (
            <option key={c}>{c}</option>
          ))}
        </select>
      </div>
      <div className="grid gap-3 md:grid-cols-2">
        {filtered.map((a) => (
          <Link
            key={a.id}
            to="/knowledge/$articleId"
            params={{ articleId: a.id }}
            className="surface p-4 transition-colors hover:bg-muted/50"
          >
            <div className="flex justify-between gap-2">
              <span className="font-mono text-xs text-muted-foreground">{a.id}</span>
              <span className="text-xs text-muted-foreground">{a.category}</span>
            </div>
            <h2 className="mt-2 font-semibold">{a.title}</h2>
            <p className="mt-1 text-sm text-muted-foreground">{a.summary}</p>
            <p className="mt-3 text-xs text-muted-foreground">
              {a.platform} · Updated {a.updated} · {a.helpful}% found helpful
            </p>
          </Link>
        ))}
      </div>
      {filtered.length === 0 && (
        <div className="surface p-10 text-center text-sm text-muted-foreground">
          No knowledge-base guides are configured yet.
        </div>
      )}
    </AppShell>
  );
}
