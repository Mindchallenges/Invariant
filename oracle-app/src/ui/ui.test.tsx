import { act, fireEvent, render, screen, within } from "@testing-library/react";
import { renderToString } from "react-dom/server";
import { describe, expect, it, vi } from "vitest";
import { aHost } from "../../tests/a-host";
import { createHandClock } from "../../tests/hand-clock";
import { UNREAD, type PollState } from "../entities/poll";
import { Header } from "./Header";
import { HostProvider, useBusy, useHost, useNow, usePolled, useRunning } from "./host";
import { FullScreen } from "./parts/FullScreen";
import { Button, LinkButton } from "./parts/Button";
import { Line } from "./parts/Line";
import { Sheet } from "./parts/Sheet";
import { answered } from "../entities/answer";
import { useRoomBeside } from "./room";
import { wordsOfHeader, wordsOfProblem } from "./words";

const tabs = [
  { title: "Lines", href: "/", current: true },
  { title: "Library", href: "/documents/", current: false },
];

const read = (warning: string | null, readAt: number): PollState<{ warning: string | null }> => ({
  data: { warning },
  readAt,
  failures: 0,
  problem: null,
});

describe("the header", () => {
  it("names its screens and says which one is open", () => {
    render(<Header tabs={tabs} state={UNREAD} clock={createHandClock()} />);
    expect(screen.getByRole("heading", { level: 1 }).textContent).toBe("Oracle");
    const links = within(screen.getByRole("navigation", { name: "Screens" })).getAllByRole("link");
    expect(links.map((link) => link.getAttribute("aria-current"))).toEqual(["page", null]);
  });
  it("has the way to today's page on every screen, apart from its own", () => {
    const { rerender } = render(<Header tabs={tabs} state={UNREAD} clock={createHandClock()} />);
    const back = () => screen.getByRole("link", { name: "Old page" });
    expect([back().getAttribute("href"), back().closest("nav")]).toEqual(["/old", null]);
    rerender(<Header tabs={[]} state={UNREAD} clock={createHandClock()} />);
    expect(back()).toBeTruthy();
  });
  it("has no bar where there is nothing to open", () => {
    render(<Header tabs={[]} state={UNREAD} clock={createHandClock()} />);
    expect(screen.queryByRole("navigation")).toBeNull();
  });
  it("says how old the data is, second by second, until it is stale", async () => {
    const clock = createHandClock();
    render(<Header tabs={tabs} state={read(null, clock.now())} clock={clock} />);
    const fresh = screen.getByText("Live, updated 0 s ago").className;
    await act(() => clock.pass(4000));
    expect(screen.getByText("Live, updated 4 s ago").className).toBe(fresh);
    await act(() => clock.pass(12_000));
    expect(screen.getByText("Stale, updated 16 s ago").className).not.toBe(fresh);
  });
  it("shows the engine's warning and the problem in one place that is read out", () => {
    const clock = createHandClock();
    const problem = { kind: "unreached" as const };
    const state = { ...read("Signing is off.", clock.now()), failures: 2, problem };
    render(<Header tabs={tabs} state={state} clock={clock} />);
    expect([...screen.getByRole("status").children].map((notice) => notice.textContent)).toEqual([
      "Signing is off.",
      "The Mac did not answer 2 times in a row. Trying again.",
    ]);
  });
});

it("has a sentence for every problem", () => {
  const says = [
    wordsOfProblem({ kind: "unpaired" }, 1),
    wordsOfProblem({ kind: "moved" }, 1),
    wordsOfProblem({ kind: "other-version" }, 1),
    wordsOfProblem({ kind: "unreached" }, 1),
    wordsOfProblem({ kind: "refused", says: "It is busy.", status: 409 }, 1),
  ];
  expect(new Set(says).size).toBe(5);
  expect(says[0]).toBe(
    "This device is not trusted any more. Trust it again from another one or the Mac.",
  );
  expect(says[4]).toBe("It is busy.");
});

it("says in the header what that means for all that stands under it", () => {
  expect(wordsOfHeader({ kind: "unpaired" }, 1)).toMatch(/Until then nothing here is up to date\.$/);
  expect(wordsOfHeader({ kind: "refused", says: "It is busy.", status: 409 }, 1)).toBe("It is busy. Trying again.");
  expect(wordsOfHeader({ kind: "unreached" }, 3)).toContain("3 times in a row");
});

describe("a sheet", () => {
  it("is a dialog with a name, closed by its button and by Escape", () => {
    const onClose = vi.fn();
    const { unmount } = render(
      <Sheet title="Move it" onClose={onClose}>
        <Button>Up</Button>
      </Sheet>,
    );
    const dialog = screen.getByRole<HTMLDialogElement>("dialog", { name: "Move it" });
    expect(dialog.open).toBe(true);
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    fireEvent(dialog, new Event("cancel"));
    expect(onClose).toHaveBeenCalledTimes(2);
    // Closed while it still stands in the page, or the browser gives no focus back.
    const close = vi.spyOn(dialog, "close").mockImplementation(() => expect(dialog.isConnected).toBe(true));
    unmount();
    expect(close).toHaveBeenCalledOnce();
  });
  it("keeps its buttons at its foot, apart from what scrolls", () => {
    const { rerender } = render(<Sheet title="Read it" onClose={vi.fn()} foot={<button type="button">Yes</button>}>A long text</Sheet>);
    const foot = screen.getByRole("button", { name: "Yes" }).parentElement;
    expect(foot?.previousElementSibling?.textContent).toBe("A long text");
    rerender(<Sheet title="Read it" onClose={vi.fn()}>A long text</Sheet>);
    expect(screen.getByRole("dialog").lastElementChild?.textContent).toBe("A long text");
  });
  it("has a small line above its title where it was given one, and a cross that says what it does", () => {
    const { rerender } = render(<Sheet over="Billing" title="Move it" onClose={vi.fn()}>Up</Sheet>);
    expect(screen.getByRole("heading", { name: "Move it" }).previousSibling?.textContent).toBe("Billing");
    const close = screen.getByRole("button", { name: "Close" });
    expect([close.textContent, close.querySelector("svg")?.getAttribute("aria-hidden")]).toEqual(["", "true"]);
    rerender(<Sheet title="Move it" onClose={vi.fn()}>Up</Sheet>);
    expect(screen.getByRole("heading", { name: "Move it" }).previousSibling).toBeNull();
  });
});

it("shows something over the whole screen, its cross first for the keyboard", () => {
  const onClose = vi.fn();
  const larger = <Button>Larger</Button>;
  render(
    <FullScreen name="A line for each project" onClose={onClose} tools={larger}>
      picture
    </FullScreen>,
  );
  const dialog = screen.getByRole<HTMLDialogElement>("dialog", { name: "A line for each project" });
  expect(dialog.open).toBe(true);
  expect(within(dialog).getAllByRole("button").map((one) => one.getAttribute("aria-label") ?? one.textContent)).toEqual(["Close", "Larger"]);
  fireEvent.click(screen.getByRole("button", { name: "Close" }));
  fireEvent(dialog, new Event("cancel"));
  expect(onClose).toHaveBeenCalledTimes(2);
});

it("tells the main button from the others", () => {
  render(
    <>
      <Button main>Save</Button>
      <LinkButton href="/">Open</LinkButton>
    </>,
  );
  const link = screen.getByRole("link", { name: "Open" });
  expect(link.getAttribute("href")).toBe("/");
  expect(link.className).not.toBe(screen.getByRole("button", { name: "Save" }).className);
});

it("draws the button of a line as the main one where copying it is what the sheet is for", () => {
  render(
    <>
      <Line line="a" />
      <Line main line="b" button="Copy the link" />
      <Button main>Save</Button>
    </>,
  );
  const look = (name: string) => screen.getByRole("button", { name }).className;
  expect(look("Copy the link")).toBe(look("Save"));
  expect(look("Copy")).not.toBe(look("Save"));
});

it("knows whether two things stand beside each other from the style sheet, again with each resize", () => {
  const Says = () => (useRoomBeside() ? "beside" : "alone");
  render(<Says />);
  expect(screen.getByText("alone")).toBeTruthy();
  document.documentElement.style.setProperty("--sheet-height", "100%");
  act(() => void window.dispatchEvent(new Event("resize")));
  expect(screen.getByText("beside")).toBeTruthy();
  document.documentElement.style.removeProperty("--sheet-height");
});

it("has room for a third column only in a wider window", () => {
  const Says = () => {
    const [wide, wider] = [useRoomBeside(window.innerWidth), useRoomBeside(window.innerWidth + 1)];
    return wider ? "three" : wide ? "wide enough" : "two";
  };
  document.documentElement.style.setProperty("--sheet-height", "100%");
  render(<Says />);
  expect(screen.getByText("wide enough")).toBeTruthy();
  document.documentElement.style.removeProperty("--sheet-height");
  act(() => void window.dispatchEvent(new Event("resize")));
  expect(screen.getByText("two")).toBeTruthy();
});

it("has a button that sends its form, and one that stays pressed", () => {
  const onSubmit = vi.fn((event: { preventDefault(): void }) => event.preventDefault());
  render(
    <form onSubmit={onSubmit}>
      <Button submit>Save</Button>
      <Button pressed>Pen</Button>
      <Button pressed={false}>Text</Button>
    </form>,
  );
  const button = (name: string) => screen.getByRole("button", { name });
  for (const name of ["Pen", "Save"]) fireEvent.click(button(name));
  expect(onSubmit).toHaveBeenCalledOnce();
  expect(["Save", "Pen", "Text"].map((name) => button(name).getAttribute("aria-pressed"))).toEqual([null, "true", "false"]);
  expect(button("Pen").className).not.toBe(button("Text").className);
});

describe("what the host lends", () => {
  const ports = aHost();
  it("holds the app still for as long as a screen is busy", () => {
    const Typing = ({ on }: { on: boolean }) => (useBusy(on), null);
    const at = (on: boolean) => (
      <HostProvider value={ports}>
        <Typing on={on} />
      </HostProvider>
    );
    const { rerender, unmount } = render(at(true));
    expect(ports.busy.held()).toBe(true);
    rerender(at(false));
    expect(ports.busy.held()).toBe(false);
    rerender(at(true));
    unmount();
    expect(ports.busy.held()).toBe(false);
  });
  it("reads for a screen as long as that is there, and at once when somebody is back", async () => {
    const host = aHost();
    const read = vi.fn(async () => answered("a"));
    const Reading = () => <p>{usePolled(read).data}</p>;
    const { unmount } = render(<HostProvider value={host}><Reading /></HostProvider>);
    expect(await screen.findByText("a")).toBeTruthy();
    await act(() => host.clock.pass(1000));
    expect(read).toHaveBeenCalledTimes(1);
    await act(async () => host.returned());
    expect(read).toHaveBeenCalledTimes(2);
    unmount();
    host.returned();
    await host.clock.pass(60_000);
    expect(read).toHaveBeenCalledTimes(2);
  });
  it("is an error to ask for outside the host", () => {
    const Lost = () => (useHost(), null);
    vi.spyOn(console, "error").mockImplementation(() => undefined);
    expect(() => render(<Lost />)).toThrow("no host around this screen");
    vi.restoreAllMocks();
  });
});

describe("what runs for as long as a screen is there", () => {
  const showing = (runs: Parameters<typeof useRunning>[0]) => {
    const host = aHost({});
    const Running = () => {
      useRunning(runs);
      return null;
    };
    const { unmount } = render(
      <HostProvider value={host}>
        <Running />
      </HostProvider>,
    );
    return { host, unmount };
  };
  it("looks again when somebody is back, where it has something to look at", () => {
    const runs = { start: vi.fn(), stop: vi.fn(), wake: vi.fn() };
    const { host, unmount } = showing(runs);
    host.returned();
    expect([runs.start, runs.wake, runs.stop].map((one) => one.mock.calls.length)).toEqual([1, 1, 0]);
    unmount();
    expect(runs.stop).toHaveBeenCalledOnce();
  });
  it("need not have anything to look at", () => {
    const { host } = showing({ start: () => undefined, stop: () => undefined });
    expect(() => host.returned()).not.toThrow();
  });
});

describe("a screen's first drawing", () => {
  it("knows the time where the page runs already, and none in an exported page", () => {
    const [clock, drawn]: [ReturnType<typeof createHandClock>, number[]] = [createHandClock(), []];
    const Now = () => {
      const now = useNow(clock);
      drawn.push(now);
      return <p>{now}</p>;
    };
    expect(renderToString(<Now />)).toBe("<p>0</p>");
    drawn.length = 0;
    render(<Now />);
    expect(drawn).toEqual([clock.now()]);
    expect(screen.getByText(String(clock.now()))).toBeTruthy();
  });
  it("is told the time as it goes on, also where it began as an exported page", async () => {
    const clock = createHandClock();
    const Now = () => <p>{useNow(clock, 5000)}</p>;
    const container = document.createElement("div");
    container.innerHTML = renderToString(<Now />);
    document.body.append(container);
    render(<Now />, { container, hydrate: true });
    expect(container.textContent).toBe(String(clock.now()));
    const first = clock.now();
    await act(() => clock.pass(4999));
    expect(container.textContent).toBe(String(first));
    await act(() => clock.pass(1));
    expect(container.textContent).toBe(String(first + 5000));
  });
});
