import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { afterEach, expect, test, vi } from "vitest";
import { ChatPanel } from "@/components/ChatPanel";
import { api } from "@/lib/api";
import type { ChatMessage } from "@/lib/types";

vi.mock("@/lib/api", () => ({
  api: { chatHistory: vi.fn(), chat: vi.fn() },
}));

const history = vi.mocked(api.chatHistory);
const chat = vi.mocked(api.chat);

const noActions = { trades: [], watchlist_changes: [] };
const stored: ChatMessage[] = [
  { id: "1", role: "user", content: "buy some AAPL then MSFT" },
  {
    id: "2",
    role: "assistant",
    content: "Done.",
    actions: {
      trades: [
        { ticker: "AAPL", side: "buy", quantity: 1, status: "executed", error: null },
        { ticker: "MSFT", side: "buy", quantity: 1000000, status: "failed", error: "insufficient cash" },
      ],
      watchlist_changes: [],
    },
  },
];

afterEach(() => {
  vi.resetAllMocks();
});

async function renderPanel(messages: ChatMessage[] = [], onReply = vi.fn()) {
  history.mockResolvedValue(messages);
  const view = render(<ChatPanel resetKey={0} onReply={onReply} />);
  await act(async () => {});
  return { ...view, onReply };
}

const field = () => screen.getByLabelText("chat message") as HTMLInputElement;
const sendButton = () => screen.getByRole("button", { name: "Send" });
const type = (value: string) => fireEvent.change(field(), { target: { value } });
const submit = () => act(async () => { fireEvent.submit(field().closest("form")!); });
const pendingChat = () => new Promise<never>(() => {});
const deferred = () => {
  let resolve!: (v: { message: string; actions: typeof noActions }) => void;
  const promise = new Promise<{ message: string; actions: typeof noActions }>((r) => { resolve = r; });
  return { promise, resolve };
};

test("stored history renders oldest first with speaker labels and executed and failed lines", async () => {
  await renderPanel(stored);
  expect(history).toHaveBeenCalledTimes(1);
  expect(within(screen.getByTestId("chat-user")).getByText("You")).toBeInTheDocument();
  const reply = screen.getByTestId("chat-assistant");
  expect(within(reply).getByText("FinAlly")).toBeInTheDocument();
  const lines = screen.getAllByTestId("chat-action");
  expect(lines[0]).toHaveTextContent("Executed: buy 1 AAPL");
  expect(lines[0]).toHaveClass("text-up");
  expect(lines[1]).toHaveTextContent("Failed: buy 1000000 MSFT (insufficient cash)");
  expect(lines[1]).toHaveClass("text-down");
});

test("a sent message appends the reply and calls onReply once", async () => {
  chat.mockResolvedValue({ message: "Hello there", actions: noActions });
  const { onReply } = await renderPanel();
  type("  hi  ");
  await submit();
  expect(chat).toHaveBeenCalledWith("hi");
  expect(within(screen.getByTestId("chat-assistant")).getByText("Hello there")).toBeInTheDocument();
  expect(screen.getByTestId("chat-user")).toHaveTextContent("hi");
  expect(field().value).toBe("");
  expect(onReply).toHaveBeenCalledTimes(1);
});

test("while a reply is pending the loading row shows, Send is disabled, the input is read-only, and a second submit sends nothing", async () => {
  chat.mockReturnValue(pendingChat());
  await renderPanel();
  type("buy 1 AAPL");
  act(() => { fireEvent.submit(field().closest("form")!); });
  expect(screen.getByTestId("chat-loading")).toHaveTextContent("Thinking...");
  expect(screen.getByTestId("chat-loading")).toHaveAttribute("role", "status");
  expect(sendButton()).toBeDisabled();
  expect(field()).toHaveAttribute("readOnly");
  act(() => { fireEvent.submit(field().closest("form")!); });
  expect(chat).toHaveBeenCalledTimes(1);
});

test("a rejected chat shows the token-naming detail verbatim, keeps the text, skips onReply and re-enables Send", async () => {
  const detail = "AI chat is not configured: missing ANTHROPIC_AUTH_TOKEN";
  chat.mockRejectedValue(new Error(detail));
  const { onReply } = await renderPanel();
  type("buy 1 AAPL");
  await submit();
  expect(screen.getByTestId("chat-error")).toHaveTextContent(detail);
  expect(screen.getByRole("alert")).toHaveTextContent(detail);
  expect(field().value).toBe("buy 1 AAPL");
  expect(onReply).not.toHaveBeenCalled();
  expect(sendButton()).toBeEnabled();
});

test("the error clears when the input changes", async () => {
  chat.mockRejectedValue(new Error("boom"));
  await renderPanel();
  type("hi");
  await submit();
  expect(screen.getByTestId("chat-error")).toBeInTheDocument();
  type("hi!");
  expect(screen.queryByTestId("chat-error")).not.toBeInTheDocument();
});

test("whitespace-only input makes no chat call and keeps Send disabled", async () => {
  await renderPanel();
  type("   ");
  expect(sendButton()).toBeDisabled();
  await submit();
  expect(chat).not.toHaveBeenCalled();
});

test("a history failure shows the alert, and Retry reloads and renders the messages", async () => {
  history.mockRejectedValueOnce(new Error("down"));
  render(<ChatPanel resetKey={0} onReply={vi.fn()} />);
  await act(async () => {});
  expect(screen.getByRole("alert")).toHaveTextContent("Could not load earlier messages.");
  history.mockResolvedValueOnce(stored);
  await act(async () => { fireEvent.click(screen.getByRole("button", { name: "Retry" })); });
  expect(history).toHaveBeenCalledTimes(2);
  expect(screen.queryByRole("alert")).not.toBeInTheDocument();
  expect(screen.getAllByTestId("chat-action")).toHaveLength(2);
});

test("zero stored messages show the No messages yet empty state", async () => {
  await renderPanel();
  expect(screen.getByRole("heading", { name: "No messages yet" })).toBeInTheDocument();
  expect(screen.getByText(/Ask about your positions/)).toBeInTheDocument();
});

test("Loading chat... shows while the history request is in flight", async () => {
  history.mockReturnValue(pendingChat());
  render(<ChatPanel resetKey={0} onReply={vi.fn()} />);
  expect(screen.getByTestId("chat-loading-history")).toHaveTextContent("Loading chat...");
  expect(screen.queryByText("No messages yet")).not.toBeInTheDocument();
});

test("collapse hides the body but keeps the messages mounted, and expand shows them without refetching", async () => {
  await renderPanel(stored);
  const toggle = screen.getByRole("button", { name: "Collapse chat" });
  expect(toggle).toHaveAttribute("aria-expanded", "true");
  expect(toggle).toHaveAttribute("aria-controls", "chat-body");
  fireEvent.click(toggle);
  expect(screen.getByRole("button", { name: "Expand chat" })).toHaveAttribute("aria-expanded", "false");
  expect(document.getElementById("chat-body")).toHaveAttribute("hidden");
  expect(screen.getByTestId("chat-log")).toBeInTheDocument();
  expect(screen.getAllByTestId("chat-action")).toHaveLength(2);
  fireEvent.click(screen.getByRole("button", { name: "Expand chat" }));
  expect(document.getElementById("chat-body")).not.toHaveAttribute("hidden");
  expect(history).toHaveBeenCalledTimes(1);
});

test("a changed resetKey refetches history and renders the new empty state", async () => {
  history.mockResolvedValueOnce(stored);
  const { rerender } = render(<ChatPanel resetKey={0} onReply={vi.fn()} />);
  await act(async () => {});
  expect(screen.getAllByTestId("chat-action")).toHaveLength(2);
  history.mockResolvedValueOnce([]);
  rerender(<ChatPanel resetKey={1} onReply={vi.fn()} />);
  await act(async () => {});
  expect(history).toHaveBeenCalledTimes(2);
  expect(screen.queryByTestId("chat-action")).not.toBeInTheDocument();
  expect(screen.getByRole("heading", { name: "No messages yet" })).toBeInTheDocument();
});

test("a second submit while pending makes no second chat call", async () => {
  const reply = deferred();
  chat.mockReturnValue(reply.promise);
  await renderPanel();
  type("first");
  act(() => { fireEvent.submit(field().closest("form")!); });
  act(() => { fireEvent.submit(field().closest("form")!); });
  expect(chat).toHaveBeenCalledTimes(1);
  await act(async () => { reply.resolve({ message: "ok", actions: noActions }); });
});
