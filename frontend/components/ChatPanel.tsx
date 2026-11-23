"use client";

import { useCallback, useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { Actions, ChatMessage } from "@/lib/types";

type Line = { key: string; ok: boolean; text: string; error?: string | null };

function ActionLines({ actions }: { actions?: Actions | null }) {
  if (!actions) return null;
  const lines: Line[] = [
    ...actions.trades.map((t, i) => ({
      key: `trade-${i}`,
      ok: t.status === "executed",
      text: `${t.side} ${t.quantity} ${t.ticker}`,
      error: t.error,
    })),
    ...actions.watchlist_changes.map((w, i) => ({
      key: `watch-${i}`,
      ok: w.status === "executed",
      text: `watchlist ${w.action} ${w.ticker}`,
      error: w.error,
    })),
  ];
  return (
    <ul className="mt-1 space-y-0.5">
      {lines.map((l) => (
        <li
          key={l.key}
          data-testid="chat-action"
          className={`text-xs ${l.ok ? "text-up" : "text-down"}`}
        >
          {l.ok ? "Executed" : "Failed"}: {l.text}
          {l.error ? ` (${l.error})` : ""}
        </li>
      ))}
    </ul>
  );
}

export function ChatPanel({ resetKey, onReply }: { resetKey: number; onReply: () => void }) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [pending, setPending] = useState(false);
  const [error, setError] = useState("");
  const [loading, setLoading] = useState(true);
  const [historyError, setHistoryError] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const bottom = useRef<HTMLDivElement>(null);

  const fetchHistory = useCallback(() => {
    api
      .chatHistory()
      .then((stored) => {
        setMessages(stored);
        setHistoryError(false);
        setError("");
      })
      .catch(() => setHistoryError(true))
      .finally(() => setLoading(false));
  }, []);

  function retryHistory() {
    setHistoryError(false);
    setLoading(true);
    fetchHistory();
  }

  useEffect(fetchHistory, [resetKey, fetchHistory]);
  useEffect(() => {
    bottom.current?.scrollIntoView?.({ block: "end" });
  }, [messages, pending]);

  async function send() {
    const text = input.trim();
    if (!text || pending) return;
    setError("");
    setPending(true);
    try {
      const reply = await api.chat(text);
      setMessages((m) => [
        ...m,
        { role: "user", content: text },
        { role: "assistant", content: reply.message, actions: reply.actions },
      ]);
      setInput("");
      onReply();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setPending(false);
    }
  }

  const empty = !loading && !historyError && messages.length === 0;

  return (
    <aside
      data-testid="chat-panel"
      className="flex h-full min-h-0 flex-col border border-line bg-panel"
    >
      <div className="flex items-center justify-between border-b border-line px-4 py-1">
        <h2 className="text-xs uppercase tracking-wider text-muted">AI assistant</h2>
        <button
          type="button"
          aria-label={collapsed ? "Expand chat" : "Collapse chat"}
          aria-expanded={!collapsed}
          aria-controls="chat-body"
          onClick={() => setCollapsed((c) => !c)}
          className="text-xs uppercase tracking-wider text-muted transition-colors hover:text-fg focus-visible:outline-2 focus-visible:outline-primary"
        >
          {collapsed ? "Expand" : "Collapse"}
        </button>
      </div>
      <div id="chat-body" hidden={collapsed} className="flex min-h-0 flex-1 flex-col">
        <div
          role="log"
          aria-label="chat history"
          tabIndex={0}
          data-testid="chat-log"
          className="min-h-0 flex-1 space-y-2 overflow-auto p-4 text-sm focus-visible:outline-2 focus-visible:outline-primary"
        >
          {loading && (
            <div role="status" data-testid="chat-loading-history" className="text-xs text-muted">
              Loading chat...
            </div>
          )}
          {historyError && (
            <div role="alert" data-testid="chat-error-history" className="flex items-center gap-2 text-down">
              <span>Could not load earlier messages.</span>
              <button
                type="button"
                onClick={retryHistory}
                className="h-8 border border-line px-2 text-sm text-fg hover:text-down focus-visible:outline-2 focus-visible:outline-primary"
              >
                Retry
              </button>
            </div>
          )}
          {empty && (
            <div className="flex flex-col items-center gap-2 p-4 text-center">
              <h3 className="text-base font-semibold text-fg">No messages yet</h3>
              <p className="text-muted">
                Ask about your positions, risk or P&amp;L, or ask FinAlly to trade or change the watchlist.
              </p>
            </div>
          )}
          {messages.map((m, i) => (
            <div key={m.id ?? i} data-testid={`chat-${m.role}`}>
              <div className="text-xs uppercase text-muted">
                {m.role === "user" ? "You" : "FinAlly"}
              </div>
              <div
                className={`whitespace-pre-wrap break-words text-fg ${
                  m.role === "user" ? "border border-line bg-bg px-2 py-1" : ""
                }`}
              >
                {m.content}
              </div>
              {m.role === "assistant" && <ActionLines actions={m.actions} />}
            </div>
          ))}
          {pending && (
            <div role="status" data-testid="chat-loading" className="text-xs text-muted">
              Thinking...
            </div>
          )}
          <div ref={bottom} />
        </div>
        {error && (
          <div role="alert" data-testid="chat-error" className="break-words px-4 text-sm text-down">
            {error}
          </div>
        )}
        <form
          className="flex gap-2 border-t border-line p-2"
          onSubmit={(e) => {
            e.preventDefault();
            send();
          }}
        >
          <input
            aria-label="chat message"
            value={input}
            maxLength={2000}
            readOnly={pending}
            onChange={(e) => {
              setInput(e.target.value);
              setError("");
            }}
            placeholder="Ask FinAlly..."
            className="h-8 w-full border border-line bg-bg px-2 text-sm"
          />
          <button
            type="submit"
            disabled={pending || !input.trim()}
            className="h-8 min-h-11 bg-submit px-4 text-sm text-fg disabled:opacity-50 lg:min-h-8"
          >
            Send
          </button>
        </form>
      </div>
    </aside>
  );
}
