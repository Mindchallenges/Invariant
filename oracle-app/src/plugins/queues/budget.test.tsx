import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import queues from ".";
import type { Budget } from "./entities/contract";
import { at, good, refused } from "./tests/a-line";
import recorded from "./tests/recorded.json";

/** What the engine really answers, written by `python -m budget_recorded`. */
const STATES = recorded as unknown as Readonly<Record<keyof typeof recorded, Budget>>;
const BUDGET = at("budget");
/** The noon they were written at. */
const NOON = 1797422400;

async function shown(first: unknown, screens = ["", "project", "budget", "settings"]) {
  const answers: Record<string, unknown> = { [BUDGET]: first };
  const host = { ...aHost(answers as never), installed: { screens, documentBlocks: [], projectSheets: [] } };
  let passed = 0;
  vi.spyOn(host.clock, "now").mockImplementation(() => NOON * 1000 + passed);
  const drawn = await showScreen(queues, "budget", { host });
  return {
    ...drawn,
    host,
    answer: async (next: unknown) => {
      answers[BUDGET] = next;
      passed += 5000;
      await act(() => host.clock.pass(5000));
    },
  };
}

const state = (name: keyof typeof STATES) => shown(good(STATES[name]));
const text = () => document.body.textContent?.replace(/\s+/g, " ") ?? "";
const row = (name: string) => screen.getAllByRole("listitem").find((one) => one.textContent?.startsWith(name));
const bar = () => screen.queryByRole("img");

describe("the week's budget", () => {
  it.each(Object.entries(STATES))("says all the Mac says of it, each once: %s", async (_name, budget) => {
    const { container } = await shown(good(budget));
    const { says, begins, last, line, then, counts, reads, goes, hours, share } = budget;
    for (const said of [says, begins, last, line, then, counts, reads, goes?.first, goes?.rest, hours?.says]) {
      if (typeof said === "string") expect(text().split(said)).toHaveLength(2);
    }
    expect(bar() === null).toBe(share === null);
    expect(screen.getByRole("heading", { name: "This week’s budget" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "All lines" }).getAttribute("href")).toMatch(/\/$/);
    expect(container.querySelector("[style]")).toBeNull();
  });

  it("draws what is used and where the lines stop from the two numbers, and reads both out", async () => {
    await state("room");
    expect(text()).toContain("62 % of what your plan gives you in a week is used.");
    expect(bar()?.getAttribute("aria-label")).toBe("62 % used, the lines stop at 80 %");
    const [whole, used] = [...(bar()?.querySelectorAll("rect") ?? [])];
    expect([whole?.getAttribute("width"), used?.getAttribute("width")]).toEqual(["100%", "62%"]);
    expect(bar()?.querySelector("line")?.getAttribute("x1")).toBe("80%");
    expect(bar()?.querySelector("text")?.textContent).toBe("the lines stop here, 80 %");
    expect(text()).toContain("Read 4 minutes ago. A reading counts for half an hour, and");
  });

  it("keeps a figure and its sign on one line", async () => {
    await state("room");
    expect(screen.getByText(/^No calls for you/).textContent).toBe("No calls for you. Nothing waits for this budget while it can be read and less than 80\u00a0% is used. Once it cannot be read, Oracle asks you.");
  });

  it("fills the bar where more than all is used, with the mark of 100 at its end", async () => {
    await state("over");
    expect(text()).toContain("104 % of what");
    expect(bar()?.querySelectorAll("rect")[1]?.getAttribute("width")).toBe("100%");
    expect(bar()?.querySelector("line")?.getAttribute("x1")).toBe("100%");
  });

  it.each([
    [10, "start"],
    [50, "middle"],
    [82.5, "end"],
  ])("keeps the words at a mark of %s within the bar", async (limit, anchor) => {
    await shown(good({ ...STATES.room, limit, stops: `${limit} %` }));
    expect(bar()?.querySelector("text")?.getAttribute("text-anchor")).toBe(anchor);
  });

  it("says that what is under way goes on at the limit, its first sentence bold", async () => {
    await state("reached");
    expect(screen.getByText("The tasks under way go on.").tagName).toBe("STRONG");
  });

  it("has the line to run once where it was never read, with a button that copies it", async () => {
    const write = vi.fn(() => Promise.resolve());
    vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText: write } });
    await state("never");
    await act(() => (fireEvent.click(screen.getByRole("button", { name: "Copy" })), settled()));
    expect(write).toHaveBeenCalledWith("invariant hooks statusline");
    vi.unstubAllGlobals();
  });
});

describe("going ahead without it", () => {
  it("asks once over the host's sheet, and is gone after, with the keyboard kept", async () => {
    const { host, answer } = await state("stale");
    const ask = vi.spyOn(host.actions, "ask");
    const button = screen.getByRole("button", { name: "Go ahead without it" });
    act(() => button.focus());
    await act(() => (fireEvent.click(button), settled()));
    expect(ask).toHaveBeenCalledWith("oracle|chain:greenlight");
    await answer(good(STATES.ahead));
    act(() => host.actions.dismiss());
    expect(screen.queryByRole("button", { name: "Go ahead without it" })).toBeNull();
    expect(text()).toContain("You let the lines go ahead without this budget");
    await waitFor(() => expect(document.activeElement?.tagName).toBe("ARTICLE"));
  });

  it("is read at once when it is over, not five seconds later", async () => {
    const { host } = await state("stale");
    const read = vi.spyOn(host.reader, "read");
    await act(() => host.actions.ask("oracle|chain:greenlight"));
    await act(settled);
    expect(read.mock.calls.map(([route]) => route.path)).toContain("/api/v1/budget");
  });

  it("has no button where nobody can say it from here", async () => {
    await state("torn");
    expect(screen.queryAllByRole("button")).toEqual([]);
    expect(text()).toContain("It cannot be let go ahead from here now. Look at it on the Mac.");
  });
});

describe("its rows", () => {
  it("opens the limit's own setting, with what its lock means", async () => {
    await state("room");
    const link = within(row("The lines may use") as HTMLElement).getByRole("link");
    expect(link.textContent).toContain("On this Mac, for every project.");
    expect(link.textContent).toContain("80 %");
    expect(link.textContent).toContain("Asks for your passkey when it gets looser.");
    const { searchParams } = new URL(link.getAttribute("href") ?? "", "http://mac");
    expect(Object.fromEntries(searchParams)).toEqual({ project: "/work/billing/.git", key: "chain.weekly_usage_max" });
  });

  it.each([
    ["there is no project", "no_project", undefined],
    ["the settings are not in this app", "room", ["", "budget"]],
  ] as const)("says where it is changed, and opens nothing, where %s", async (_why, name, screens) => {
    await shown(good(STATES[name]), screens && [...screens]);
    const limit = row("The lines may use") as HTMLElement;
    expect(within(limit).queryByRole("link")).toBeNull();
    expect(limit.textContent).toBe("The lines may use On this Mac, for every project. It is changed at the Mac. 80 %");
  });

  it("has the last five hours only where they are known", async () => {
    const { answer } = await state("room");
    expect(row("In the last 5 hours")?.textContent).toMatch(/The lines do not wait for it\. 12 %$/);
    await answer(good(STATES.stale));
    expect(row("In the last 5 hours")).toBeUndefined();
  });
});

describe("a Mac that does not answer", () => {
  it("says that it reads", async () => {
    await shown(new Promise(() => undefined));
    expect(screen.getByRole("status").textContent).toBe("Reading…");
    expect(screen.queryByRole("list")).toBeNull();
  });
  it("keeps what was read", async () => {
    const { answer } = await state("room");
    await answer({ ok: false, problem: { kind: "unreached" } });
    expect(bar()).toBeTruthy();
    expect(screen.getByRole("status").textContent).not.toBe("");
  });
  it("says why it was refused", async () => {
    await shown(refused("The lines cannot be read now.", 503));
    expect(screen.getByRole("status").textContent).toBe("The lines cannot be read now.");
    expect(bar()).toBeNull();
  });
});
