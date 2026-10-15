import { Link, useNavigate, useRouterState } from "@tanstack/react-router";
import { useState, type ReactNode } from "react";
import {
  BarChart3,
  Bell,
  BookOpen,
  ChevronsUpDown,
  LayoutGrid,
  LogOut,
  Menu,
  Plug,
  Plus,
  Search,
  Settings,
  Inbox,
  User,
} from "lucide-react";
import { Button } from "@/components/ui/button";
import { Sheet, SheetContent, SheetTitle } from "@/components/ui/sheet";
import {
  DropdownMenu,
  DropdownMenuContent,
  DropdownMenuItem,
  DropdownMenuLabel,
  DropdownMenuSeparator,
  DropdownMenuTrigger,
} from "@/components/ui/dropdown-menu";
import { Popover, PopoverContent, PopoverTrigger } from "@/components/ui/popover";
import {
  Dialog,
  DialogContent,
  DialogDescription,
  DialogHeader,
  DialogTitle,
} from "@/components/ui/dialog";
import { ME, ORG, WORKSPACE } from "@/lib/data";
import { useStore } from "@/lib/store";
import { Avatar } from "./chips";
import { IntakeForm } from "./intake-form";
import { toast } from "sonner";
import { cn } from "@/lib/utils";

const NAV = [
  { to: "/", label: "Overview", icon: LayoutGrid, exact: true },
  { to: "/tickets", label: "Tickets", icon: Inbox },
  { to: "/knowledge", label: "Knowledge Base", icon: BookOpen },
  { to: "/analytics", label: "Analytics", icon: BarChart3 },
  { to: "/integrations", label: "Integrations", icon: Plug },
  { to: "/settings", label: "Settings", icon: Settings },
] as const;

function SidebarBody({ onNavigate }: { onNavigate?: () => void }) {
  const path = useRouterState({ select: (s) => s.location.pathname });
  const { tickets } = useStore();
  const openCount = tickets.filter((t) => t.status !== "resolved").length;
  return (
    <div className="flex h-full flex-col bg-sidebar text-sidebar-foreground">
      <div className="flex h-14 items-center gap-2 px-4">
        <span className="grid size-6 place-items-center rounded-sm bg-terracotta text-[11px] font-bold text-primary-foreground">
          SP
        </span>
        <span className="text-[15px] font-semibold tracking-tight text-sidebar-accent-foreground">
          SupportPilot
        </span>
      </div>
      <nav className="flex-1 space-y-0.5 px-2 py-2" aria-label="Main">
        {NAV.map((n) => {
          const active = "exact" in n ? path === n.to : path.startsWith(n.to);
          const itemContent = (
            <>
              <n.icon className="size-4 shrink-0" />
              <span className="flex-1">{n.label}</span>
              {n.to === "/tickets" && (
                <span className="text-xs tabular-nums opacity-70">{openCount}</span>
              )}
            </>
          );
          const itemProps = {
            onClick: onNavigate,
            "aria-current": active ? ("page" as const) : undefined,
            className: cn(
              "relative flex items-center gap-2.5 rounded-md px-2.5 py-2 text-sm transition-colors hover:bg-sidebar-accent hover:text-sidebar-accent-foreground",
              active &&
              "bg-sidebar-accent font-medium text-sidebar-accent-foreground before:absolute before:inset-y-1.5 before:-left-2 before:w-0.5 before:rounded-full before:bg-sidebar-primary",
            ),
          };
          if (n.to === "/") {
            return (
              <Link key={n.to} to="/" {...itemProps}>
                {itemContent}
              </Link>
            );
          }
          if (n.to === "/tickets") {
            return (
              <Link
                key={n.to}
                to="/tickets"
                search={{ q: undefined, view: undefined }}
                {...itemProps}
              >
                {itemContent}
              </Link>
            );
          }
          if (n.to === "/knowledge") {
            return (
              <Link key={n.to} to="/knowledge" {...itemProps}>
                {itemContent}
              </Link>
            );
          }
          return (
            <Link
              key={n.to}
              to="/$section"
              params={{ section: n.to.slice(1) as "analytics" | "integrations" | "settings" }}
              {...itemProps}
            >
              {itemContent}
            </Link>
          );
        })}
      </nav>
      <div className="space-y-1 border-t border-sidebar-border p-2">
        <DropdownMenu>
          <DropdownMenuTrigger className="flex w-full items-center gap-2 rounded-md px-2.5 py-2 text-left text-xs hover:bg-sidebar-accent">
            <div className="min-w-0 flex-1">
              <div className="truncate font-medium text-sidebar-accent-foreground">{WORKSPACE}</div>
              <div className="truncate opacity-70">{ORG}</div>
            </div>
            <ChevronsUpDown className="size-3.5 opacity-70" />
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" className="w-56">
            <DropdownMenuLabel>Workspaces</DropdownMenuLabel>
            <DropdownMenuItem>{WORKSPACE} ✓</DropdownMenuItem>
            <DropdownMenuItem
              onClick={() => toast("Workspace switching is not available in this demo")}
            >
              Facilities Helpdesk
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
        <DropdownMenu>
          <DropdownMenuTrigger
            className="flex w-full items-center gap-2.5 rounded-md px-2.5 py-2 text-left hover:bg-sidebar-accent"
            aria-label="Account menu"
          >
            <Avatar
              initials={ME.initials}
              className="bg-sidebar-primary text-sidebar-primary-foreground"
            />
            <div className="min-w-0 flex-1 text-xs">
              <div className="truncate font-medium text-sidebar-accent-foreground">{ME.name}</div>
              <div className="truncate opacity-70">{ME.role}</div>
            </div>
          </DropdownMenuTrigger>
          <DropdownMenuContent align="start" className="w-56">
            <DropdownMenuLabel className="font-normal">
              <div className="text-sm font-medium">{ME.name}</div>
              <div className="text-xs text-muted-foreground">shreyasmshenoy@gmail.com</div>
            </DropdownMenuLabel>
            <DropdownMenuSeparator />
            <DropdownMenuItem asChild>
              <Link to="/$section" params={{ section: "settings" }}>
                <User className="size-4" /> Profile & preferences
              </Link>
            </DropdownMenuItem>
            <DropdownMenuItem
              onClick={() => toast("Signed-out state is not available in this demo")}
            >
              <LogOut className="size-4" /> Sign out
            </DropdownMenuItem>
          </DropdownMenuContent>
        </DropdownMenu>
      </div>
    </div>
  );
}

const NOTIFS = [
  { t: "SP-1047 breached first-response SLA", s: "Escalated · 4th floor Wi‑Fi", tone: "bg-danger" },
  { t: "Elena Vasquez replied on SP-1048", s: "VPN disconnects", tone: "bg-terracotta" },
  { t: "Jira sync pending for ITSD-3361", s: "Milan meeting room Wi‑Fi", tone: "bg-warning" },
];

export function AppShell({
  title,
  crumbs,
  actions,
  children,
}: {
  title: string;
  crumbs?: { label: string; to?: string }[];
  actions?: ReactNode;
  children: ReactNode;
}) {
  const [mobileOpen, setMobileOpen] = useState(false);
  const [q, setQ] = useState("");
  const navigate = useNavigate();
  const { createOpen, setCreateOpen } = useStore();

  return (
    <div className="flex min-h-screen w-full">
      <aside className="sticky top-0 hidden h-screen w-60 shrink-0 lg:block">
        <SidebarBody />
      </aside>
      <Sheet open={mobileOpen} onOpenChange={setMobileOpen}>
        <SheetContent side="left" className="w-64 border-0 p-0">
          <SheetTitle className="sr-only">Navigation</SheetTitle>
          <SidebarBody onNavigate={() => setMobileOpen(false)} />
        </SheetContent>
      </Sheet>

      <div className="flex min-w-0 flex-1 flex-col">
        <header className="sticky top-0 z-20 flex h-14 items-center gap-3 border-b bg-background/95 px-4 backdrop-blur md:px-6">
          <Button
            variant="ghost"
            size="icon"
            className="lg:hidden"
            onClick={() => setMobileOpen(true)}
            aria-label="Open navigation"
          >
            <Menu />
          </Button>
          <div className="min-w-0 flex-1">
            {crumbs && crumbs.length > 0 ? (
              <nav aria-label="Breadcrumb" className="flex min-w-0 items-center gap-1.5 text-sm">
                {crumbs.map((c, i) => (
                  <span key={i} className="flex min-w-0 items-center gap-1.5">
                    {i > 0 && <span className="text-muted-foreground">/</span>}
                    {c.to ? (
                      <Link to={c.to} className="text-muted-foreground hover:text-foreground">
                        {c.label}
                      </Link>
                    ) : (
                      <span className="truncate font-medium">{c.label}</span>
                    )}
                  </span>
                ))}
              </nav>
            ) : (
              <h1 className="truncate text-sm font-semibold">{title}</h1>
            )}
          </div>
          <form
            role="search"
            className="relative hidden w-72 md:block"
            onSubmit={(e) => {
              e.preventDefault();
              navigate({
                to: "/tickets",
                search: { q: q || undefined, view: undefined },
              });
            }}
          >
            <Search className="pointer-events-none absolute left-2.5 top-1/2 size-4 -translate-y-1/2 text-muted-foreground" />
            <label htmlFor="global-search" className="sr-only">
              Search tickets
            </label>
            <input
              id="global-search"
              value={q}
              onChange={(e) => setQ(e.target.value)}
              placeholder="Search tickets, IDs, requesters…"
              className="h-9 w-full rounded-md border bg-card pl-8 pr-3 text-sm placeholder:text-muted-foreground"
            />
          </form>
          <Popover>
            <PopoverTrigger asChild>
              <Button
                variant="ghost"
                size="icon"
                aria-label="Notifications, 3 unread"
                className="relative"
              >
                <Bell />
                <span className="absolute right-2 top-2 size-1.5 rounded-full bg-terracotta" />
              </Button>
            </PopoverTrigger>
            <PopoverContent align="end" className="w-80 p-0">
              <div className="border-b px-3 py-2 text-sm font-medium">Notifications</div>
              {NOTIFS.map((n) => (
                <div key={n.t} className="flex gap-2.5 border-b px-3 py-2.5 last:border-0">
                  <span className={cn("mt-1.5 size-1.5 shrink-0 rounded-full", n.tone)} />
                  <div className="text-sm">
                    <div>{n.t}</div>
                    <div className="text-xs text-muted-foreground">{n.s}</div>
                  </div>
                </div>
              ))}
            </PopoverContent>
          </Popover>
          {actions}
          <Button size="sm" onClick={() => setCreateOpen(true)}>
            <Plus /> <span className="hidden sm:inline">Create ticket</span>
          </Button>
        </header>
        <main className="flex-1 px-4 py-6 md:px-6 lg:px-8">{children}</main>
      </div>

      <Dialog open={createOpen} onOpenChange={setCreateOpen}>
        <DialogContent className="max-h-[90vh] max-w-3xl overflow-y-auto">
          <DialogHeader>
            <DialogTitle>Create ticket</DialogTitle>
            <DialogDescription>Log a request on behalf of an employee.</DialogDescription>
          </DialogHeader>
          <IntakeForm compact onDone={() => setCreateOpen(false)} />
        </DialogContent>
      </Dialog>
    </div>
  );
}

export function PageHeader({
  title,
  subtitle,
  children,
}: {
  title: string;
  subtitle?: ReactNode;
  children?: ReactNode;
}) {
  return (
    <div className="mb-6 flex flex-col gap-3 sm:flex-row sm:items-end sm:justify-between">
      <div className="min-w-0">
        <h2 className="text-xl font-semibold tracking-tight md:text-2xl">{title}</h2>
        {subtitle && <p className="mt-1 text-sm text-muted-foreground">{subtitle}</p>}
      </div>
      {children && <div className="flex flex-wrap items-center gap-2">{children}</div>}
    </div>
  );
}

export function DemoBadge() {
  return (
    <span className="rounded-sm border border-dashed px-1.5 py-0.5 text-[11px] text-muted-foreground">
      Sample data
    </span>
  );
}
