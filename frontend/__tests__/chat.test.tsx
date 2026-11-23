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
const type = (value: string) => fireEvent.change(field(), { target: { value } });
const submit = () => act(async () => { fireEvent.submit(field().closest("form")!); });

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
