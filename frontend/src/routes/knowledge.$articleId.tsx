import { createFileRoute, Link } from "@tanstack/react-router";
import { ArrowLeft, BookOpen } from "lucide-react";
import { AppShell } from "@/components/app-shell";
import { Button } from "@/components/ui/button";
import { articleById } from "@/lib/data";

export const Route = createFileRoute("/knowledge/$articleId")({ component: KnowledgeArticle });

function KnowledgeArticle() {
  const { articleId } = Route.useParams();
  const article = articleById(articleId);
  if (!article)
    return (
      <AppShell title="Guide not found">
        <div className="surface p-8 text-center">
          <h2 className="font-semibold">Guide not found</h2>
          <Button asChild variant="outline" className="mt-4">
            <Link to="/knowledge">Back to knowledge base</Link>
          </Button>
        </div>
      </AppShell>
    );
  return (
    <AppShell
      title={article.title}
      crumbs={[{ label: "Knowledge Base", to: "/knowledge" }, { label: article.id }]}
    >
      <article className="surface mx-auto max-w-3xl p-5 md:p-8">
        <div className="flex items-center gap-2 text-xs text-muted-foreground">
          <BookOpen className="size-4" />
          {article.id} · {article.category} · {article.platform}
        </div>
        <h1 className="mt-3 text-2xl font-semibold">{article.title}</h1>
        <p className="mt-2 text-muted-foreground">{article.summary}</p>
        <div className="mt-6 rounded-md bg-muted/50 p-4">
          <h2 className="text-sm font-semibold">Before you begin</h2>
          {article.prerequisites.length ? (
            <ul className="mt-2 list-inside list-disc space-y-1 text-sm">
              {article.prerequisites.map((p) => (
                <li key={p}>{p}</li>
              ))}
            </ul>
          ) : (
            <p className="mt-2 text-sm text-muted-foreground">No prerequisites.</p>
          )}
        </div>
        <h2 className="mt-6 text-lg font-semibold">Steps</h2>
        <ol className="mt-3 space-y-4">
          {article.steps.map((step, i) => (
            <li key={step} className="flex gap-3">
              <span className="grid size-7 shrink-0 place-items-center rounded-full bg-primary text-sm font-medium text-primary-foreground">
                {i + 1}
              </span>
              <p className="pt-1 text-sm leading-6">{step}</p>
            </li>
          ))}
        </ol>
        <footer className="mt-8 flex flex-wrap items-center justify-between gap-3 border-t pt-4 text-xs text-muted-foreground">
          <span>
            Maintained by {article.owner} · Updated {article.updated}
          </span>
          <span>{article.helpful}% found this guide helpful</span>
        </footer>
        <Button asChild variant="ghost" className="mt-3">
          <Link to="/knowledge">
            <ArrowLeft /> All guides
          </Link>
        </Button>
      </article>
    </AppShell>
  );
}
