"use client";
import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { Actions, ChatMessage } from "@/lib/types";

function ActionList({ actions }: { actions: Actions | null }) {
  if (!actions) return null;
  return (
    <div className="mt-1 space-y-0.5 text-xs">
      {actions.trades.map((t, i) => (
        <div key={`t${i}`} data-testid={`chat-trade-${t.ticker}`} data-status={t.status}
          className={t.status === "executed" ? "text-up" : "text-down"}>
          {t.status === "executed" ? "Executed" : "Failed"}: {t.side} {t.quantity} {t.ticker}
          {t.error ? ` (${t.error})` : ""}
        </div>
      ))}
      {actions.watchlist_changes.map((w, i) => (
        <div key={`w${i}`} data-testid={`chat-watchlist-${w.ticker}`} data-status={w.status}
          className={w.status === "executed" ? "text-primary" : "text-down"}>
          {w.status === "executed" ? "Watchlist" : "Failed"}: {w.action} {w.ticker}
          {w.error ? ` (${w.error})` : ""}
        </div>
      ))}
    </div>
  );
}

export function ChatPanel({ onActions }: { onActions: () => void }) {
  const [open, setOpen] = useState(true);
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api<ChatMessage[]>("/api/chat").then(setMessages).catch(() => {});
  }, []);
  useEffect(() => {
    bottom.current?.scrollIntoView?.({ block: "end" });
  }, [messages, loading]);

  async function send() {
    const text = input.trim();
    if (!text || loading) return;
    setInput("");
    setError("");
    setMessages((m) => [...m, { role: "user", content: text, actions: null }]);
    setLoading(true);
    try {
      const r = await api<{ message: string; actions: Actions }>("/api/chat", { method: "POST", body: { message: text } });
      setMessages((m) => [...m, { role: "assistant", content: r.message, actions: r.actions }]);
      onActions();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <aside data-testid="chat-panel" className="flex flex-col rounded border border-line bg-panel lg:h-[calc(100vh-110px)]">
      <div className="flex items-center justify-between border-b border-line px-3 py-1.5">
        <h2 className="text-xs font-semibold uppercase text-accent">AI assistant</h2>
        <button data-testid="chat-toggle" onClick={() => setOpen(!open)} className="text-xs text-muted">
          {open ? "Collapse" : "Expand"}
        </button>
      </div>
      {open && (
        <>
          <div data-testid="chat-messages" className="flex-1 space-y-2 overflow-y-auto p-3 max-lg:max-h-80">
            {messages.map((m, i) => (
              <div key={m.id ?? i} data-testid={`chat-message-${m.role}`}
                className={`rounded p-2 ${m.role === "user" ? "ml-6 bg-panel-2" : "mr-6 border border-line"}`}>
                <div className="whitespace-pre-wrap">{m.content}</div>
                <ActionList actions={m.actions} />
              </div>
            ))}
            {loading && <div data-testid="chat-loading" className="text-muted">Thinking...</div>}
            <div ref={bottom} />
          </div>
          {error && <div data-testid="chat-error" className="px-3 pb-1 text-xs text-down">{error}</div>}
          <form className="flex gap-2 border-t border-line p-2" onSubmit={(e) => { e.preventDefault(); send(); }}>
            <input data-testid="chat-input" value={input} onChange={(e) => setInput(e.target.value)}
              placeholder="Ask FinAlly..." className="min-w-0 flex-1 rounded border border-line bg-bg px-2 py-1.5" />
            <button data-testid="chat-send" type="submit" disabled={loading} className="rounded bg-submit px-3 py-1.5 font-semibold disabled:opacity-50">Send</button>
          </form>
        </>
      )}
    </aside>
  );
}
