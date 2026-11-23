"use client";

import { useEffect, useRef, useState } from "react";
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
  const bottom = useRef<HTMLDivElement>(null);

  useEffect(() => {
    api.chatHistory().then(setMessages);
  }, []);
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

  return (
    <aside
      data-testid="chat-panel"
      className="flex h-full min-h-0 flex-col border border-line bg-panel"
    >
      <h2 className="border-b border-line px-4 py-1 text-xs uppercase tracking-wider text-muted">
        AI assistant
      </h2>
      <div
        role="log"
        aria-label="chat history"
        tabIndex={0}
        data-testid="chat-log"
        className="min-h-0 flex-1 space-y-2 overflow-auto p-4 text-sm"
      >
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
          onChange={(e) => setInput(e.target.value)}
          placeholder="Ask FinAlly..."
          className="h-8 w-full border border-line bg-bg px-2 text-sm"
        />
        <button
          type="submit"
          disabled={pending || !input.trim()}
          className="h-8 bg-submit px-4 text-sm text-fg disabled:opacity-50"
        >
          Send
        </button>
      </form>
    </aside>
  );
}
