"use client";

import { useEffect, useRef, useState } from "react";
import { api } from "@/lib/api";
import type { Actions, ChatMessage } from "@/lib/types";

function ActionLines({ actions }: { actions?: Actions | null }) {
  if (!actions) return null;
  const lines = [
    ...actions.trades.map((t) => ({
      key: `t-${t.ticker}-${t.side}-${t.quantity}`,
      ok: t.status === "executed",
      text: `${t.side} ${t.quantity} ${t.ticker}`,
      error: t.error,
    })),
    ...actions.watchlist_changes.map((w) => ({
      key: `w-${w.ticker}-${w.action}`,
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

export function ChatPanel({ onActions }: { onActions: () => void }) {
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [input, setInput] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.chatHistory().then(setMessages).catch(() => {});
  }, []);
  useEffect(() => {
    bottom.current?.scrollIntoView?.({ block: "end" });
  }, [messages, loading]);

  async function send() {
    const text = input.trim();
    if (!text || loading) return;
    setInput("");
    setError("");
    setMessages((m) => [...m, { role: "user", content: text }]);
    setLoading(true);
    try {
      const reply = await api.chat(text);
      setMessages((m) => [
        ...m,
        { role: "assistant", content: reply.message, actions: reply.actions },
      ]);
      onActions();
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setLoading(false);
    }
  }

  return (
    <aside className="flex h-full min-h-0 flex-col border border-line bg-panel">
      <h2 className="border-b border-line px-3 py-1 text-xs uppercase tracking-wider text-muted">
        AI assistant
      </h2>
      <div className="min-h-0 flex-1 space-y-2 overflow-auto p-3 text-sm" data-testid="chat-log">
        {messages.map((m, i) => (
          <div
            key={m.id ?? i}
            data-testid={`chat-${m.role}`}
            className={m.role === "user" ? "text-primary" : ""}
          >
            {m.content}
            <ActionLines actions={m.actions} />
          </div>
        ))}
        {loading && (
          <div data-testid="chat-loading" className="text-muted">
            Thinking...
          </div>
        )}
        {error && (
          <div data-testid="chat-error" className="text-down">
            {error}
          </div>
        )}
        <div ref={bottom} />
      </div>
      <form
        className="flex gap-1 border-t border-line p-2"
        onSubmit={(e) => {
          e.preventDefault();
          send();
        }}
      >
        <input
          aria-label="chat message"
          value={input}
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask FinAlly..."
          className="w-full border border-line bg-bg px-2 py-1 text-sm"
        />
        <button className="bg-submit px-3 text-sm" disabled={loading}>
          Send
        </button>
      </form>
    </aside>
  );
}
