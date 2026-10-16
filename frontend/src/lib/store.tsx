import {
  createContext,
  useCallback,
  useContext,
  useMemo,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { DEMO_NOW, ME, SEED_TICKETS, type Activity, type Message, type Ticket } from "./data";

interface Store {
  tickets: Ticket[];
  getTicket: (id: string) => Ticket | undefined;
  updateTicket: (
    id: string,
    patch: Partial<Ticket>,
    activity?: Omit<Activity, "id" | "at" | "actor"> & { actor?: string },
  ) => void;
  bulkUpdate: (ids: string[], patch: Partial<Ticket>, text: string) => void;
  addMessage: (id: string, msg: Omit<Message, "id" | "at" | "author">) => void;
  createTicket: (t: Omit<Ticket, "id">) => string;
  createOpen: boolean;
  setCreateOpen: (v: boolean) => void;
}

const Ctx = createContext<Store | null>(null);
let seq = 0;
const uid = () => `x${Date.now().toString(36)}${seq++}`;
// The demo clock advances with real elapsed time so new entries sort after seed data.
const start = Date.now();
export const nowIso = () => new Date(DEMO_NOW.getTime() + (Date.now() - start)).toISOString();

export function StoreProvider({ children }: { children: ReactNode }) {
  const [tickets, setTickets] = useState<Ticket[]>(SEED_TICKETS);
  const [createOpen, setCreateOpen] = useState(false);

  const updateTicket: Store["updateTicket"] = useCallback((id, patch, act) => {
    setTickets((ts) =>
      ts.map((t) =>
        t.id === id
          ? {
              ...t,
              ...patch,
              activity: act
                ? [
                    ...t.activity,
                    {
                      id: uid(),
                      at: nowIso(),
                      actor: act.actor ?? ME.name,
                      kind: act.kind,
                      text: act.text,
                    },
                  ]
                : t.activity,
            }
          : t,
      ),
    );
  }, []);

  const bulkUpdate: Store["bulkUpdate"] = useCallback((ids, patch, text) => {
    setTickets((ts) =>
      ts.map((t) =>
        ids.includes(t.id)
          ? {
              ...t,
              ...patch,
              activity: [
                ...t.activity,
                {
                  id: uid(),
                  at: nowIso(),
                  actor: ME.name,
                  kind: "agent",
                  text: `${text} (bulk action)`,
                },
              ],
            }
          : t,
      ),
    );
  }, []);

  const addMessage: Store["addMessage"] = useCallback((id, msg) => {
    setTickets((ts) =>
      ts.map((t) =>
        t.id === id
          ? {
              ...t,
              firstResponseMin: t.firstResponseMin ?? (msg.kind === "agent" ? 12 : null),
              messages: [...t.messages, { ...msg, id: uid(), at: nowIso(), author: ME.name }],
              activity: [
                ...t.activity,
                {
                  id: uid(),
                  at: nowIso(),
                  actor: ME.name,
                  kind: "agent",
                  text: msg.kind === "note" ? "Added internal note" : "Sent reply to requester",
                },
              ],
            }
          : t,
      ),
    );
  }, []);

  const nextId = useRef(Math.max(...SEED_TICKETS.map((x) => Number(x.id.slice(3)))) + 1);
  const createTicket: Store["createTicket"] = useCallback((t) => {
    const id = `SP-${nextId.current++}`;
    setTickets((ts) => [{ ...t, id }, ...ts]);
    return id;
  }, []);

  const value = useMemo<Store>(
    () => ({
      tickets,
      getTicket: (id) => tickets.find((t) => t.id === id),
      updateTicket,
      bulkUpdate,
      addMessage,
      createTicket,
      createOpen,
      setCreateOpen,
    }),
    [tickets, updateTicket, bulkUpdate, addMessage, createTicket, createOpen],
  );
  return <Ctx.Provider value={value}>{children}</Ctx.Provider>;
}

export function useStore() {
  const s = useContext(Ctx);
  if (!s) throw new Error("useStore must be used within StoreProvider");
  return s;
}

export function slaState(t: Ticket): "met" | "overdue" | "at-risk" | "on-track" {
  if (t.status === "resolved") return "met";
  const mins = (new Date(t.slaDue).getTime() - DEMO_NOW.getTime()) / 60000;
  if (mins < 0) return "overdue";
  if (mins < 120) return "at-risk";
  return "on-track";
}

export function slaLabel(t: Ticket) {
  if (t.status === "resolved") return "Met";
  const mins = Math.round((new Date(t.slaDue).getTime() - DEMO_NOW.getTime()) / 60000);
  const abs = Math.abs(mins);
  const s = abs >= 60 ? `${Math.floor(abs / 60)}h ${abs % 60}m` : `${abs}m`;
  return mins < 0 ? `${s} overdue` : `${s} left`;
}

export function ago(iso: string) {
  const mins = Math.round((DEMO_NOW.getTime() - new Date(iso).getTime()) / 60000);
  if (mins < 1) return "just now";
  if (mins < 60) return `${mins}m ago`;
  if (mins < 60 * 24) return `${Math.floor(mins / 60)}h ago`;
  return `${Math.floor(mins / 1440)}d ago`;
}
