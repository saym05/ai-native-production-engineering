import { render, screen } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { MemoryRouter } from "react-router-dom";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { Advisor } from "./Advisor";

const mocks = vi.hoisted(() => ({ GET: vi.fn(), POST: vi.fn(), user: null as object | null }));
vi.mock("../api/client", () => ({ api: { GET: mocks.GET, POST: mocks.POST } }));
vi.mock("../auth", () => ({ useAuth: () => ({ user: mocks.user }) }));

function show() {
  render(
    <MemoryRouter>
      <Advisor listingId={7} />
    </MemoryRouter>,
  );
}

describe("Advisor", () => {
  beforeEach(() => {
    mocks.user = { id: 1 };
    mocks.GET.mockResolvedValue({ data: { enabled: true } });
    mocks.POST.mockReset();
  });

  it("says it is off, with no question box", async () => {
    mocks.GET.mockResolvedValue({ data: { enabled: false } });
    show();
    expect(await screen.findByText(/switched off/i)).toBeInTheDocument();
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
  });

  it("asks a visitor to log in", async () => {
    mocks.user = null;
    show();
    expect(await screen.findByRole("link", { name: "Log in" })).toBeInTheDocument();
    expect(screen.queryByRole("textbox")).not.toBeInTheDocument();
  });

  it("sends the question and labels the answer as written by AI", async () => {
    mocks.POST.mockResolvedValue({ data: { answer: "Ask about the bills." }, response: {} });
    show();
    await userEvent.click(
      await screen.findByRole("button", { name: "What should I ask the lister?" }),
    );
    expect(screen.getByText(/sent to OpenAI/)).toBeInTheDocument();
    await userEvent.click(screen.getByRole("button", { name: "Ask the advisor" }));
    expect(await screen.findByText("Ask about the bills.")).toBeInTheDocument();
    expect(screen.getByText(/Written by AI/)).toBeInTheDocument();
    expect(mocks.POST).toHaveBeenCalledWith("/api/v1/listings/{listing_id}/advisor", {
      params: { path: { listing_id: 7 } },
      body: { question: "What should I ask the lister?", language: "en" },
    });
  });

  it("reports the hourly limit instead of an answer", async () => {
    mocks.POST.mockResolvedValue({ data: undefined, response: { status: 429 } });
    show();
    await userEvent.type(await screen.findByRole("textbox"), "Is it warm?");
    await userEvent.click(screen.getByRole("button", { name: "Ask the advisor" }));
    expect(await screen.findByText(/Too many questions/)).toBeInTheDocument();
  });
});
