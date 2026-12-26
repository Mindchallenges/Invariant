import { act, fireEvent, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import type { Answer } from "../../sdk";
import sessions from ".";
import type { LeftConversation, Leftovers } from "./entities/contract";
import { UNREACHED, answered, refused } from "./tests/a-task";
import recorded from "./tests/recorded.json";

/** What the engine answers in each state, recorded from it. */
const LEFT = recorded.leftovers as unknown as Readonly<Record<string, Leftovers>>;
const FULL = LEFT["full"]!;
const AT = "GET /api/v1/leftovers";
const EVERYWHERE = ["", "conversation", "leftovers"];

async function show(first: Answer<Leftovers> = answered(FULL), screens: readonly string[] = EVERYWHERE) {
  const ended = { id: "j7", state: "done", ok: true, over: null, headline: "Done", line: "", why: null, output: "" };
  const mac: Record<string, Answer<unknown>> = { [AT]: first, "GET /api/v1/job?id=j7": answered(ended) };
  const base = aHost(mac);
  const host = { ...base, installed: { screens, documentBlocks: [], projectSheets: [] } };
  const shown = await showScreen(sessions, "leftovers", { host });
  const next = async (more: Answer<Leftovers>) => {
    mac[AT] = more;
    await act(() => base.clock.pass(5000));
  };
  return { ...shown, host, mac, next, ask: vi.spyOn(base.actions, "ask").mockResolvedValue() };
}

const text = () => document.body.textContent ?? "";
const part = (title: string) => within(screen.getByRole("heading", { level: 3, name: title }).closest("section")!);
const rowsOf = (title: string) => part(title).getAllByRole("listitem").filter((one) => one.querySelector("p") !== null);
const press = (element: HTMLElement) =>
  act(async () => {
    element.focus();
    fireEvent.click(element);
    await settled();
  });

beforeEach(() => vi.spyOn(document, "visibilityState", "get").mockReturnValue("visible"));

describe("what stayed behind", () => {
  it("is a screen of this feature, with no tab of its own", () => {
    expect(sessions.screens.find(({ path }) => path === "leftovers")).toMatchObject({ title: "Leftovers", tab: "" });
    expect(sessions.tabs).toEqual([]);
  });
  it("has the board's order: the way back, the first line, the conversations, the folders, how they go", async () => {
    await show();
    const parts = ["All lines", "Leftovers", FULL.says, "Conversations without a task, 5", "Left-over folders, 4", FULL.how!, "Technical details"];
    const at = parts.map((one) => text().indexOf(one));
    expect(at.every((one) => one >= 0)).toBe(true);
    expect(at).toEqual([...at].sort((one, other) => one - other));
    expect(screen.getByRole("link", { name: "All lines" }).getAttribute("href")).toBe("/");
    expect(screen.getByRole("heading", { level: 2, name: "Leftovers" })).toBeTruthy();
  });
  it.each(Object.entries(LEFT))("is drawn whole in each state the engine has: %s", async (_name, left) => {
    await show(answered(left));
    expect(screen.getAllByText(left.says)).toHaveLength(1);
    if (left.unread !== null) expect(text()).toContain(left.unread);
    if (left.how !== null) expect(text()).toContain(left.how);
    expect(screen.queryAllByRole("heading", { level: 3 }).map((one) => one.textContent)).toEqual([
      ...(left.conversations.length > 0 ? [`Conversations without a task, ${left.conversations.length}`] : []),
      ...(left.folders.length > 0 ? [`Left-over folders, ${left.folders.length}`] : []),
    ]);
    for (const { says } of [...left.conversations.slice(0, left.shown), ...left.folders.slice(0, left.shown)]) expect(text()).toContain(says);
    expect(screen.queryByText("Technical details") === null).toBe(left.technical.length === 0);
  });
});

describe("a conversation", () => {
  const [first] = FULL.conversations as readonly [LeftConversation, ...LeftConversation[]];
  it("says how it stands and what its agent said last, and can be closed", async () => {
    const { ask } = await show();
    const [row] = rowsOf("Conversations without a task, 5");
    const inside = within(row!);
    expect(first.last).not.toBeNull();
    expect(row!.textContent).toBe(`${first.title}${first.says}${first.last}Close it`);
    await press(inside.getByRole("button", { name: "Close it" }));
    expect(ask).toHaveBeenCalledWith(first.key);
  });
  it("is opened by its name while it is open", async () => {
    await show();
    const [row] = rowsOf("Conversations without a task, 5");
    expect(within(row!).getByRole("link", { name: first.title }).getAttribute("href")).toBe(`/conversation?of=${encodeURIComponent(first.key)}`);
  });
  it("leads nowhere once it has closed, nor where this app has no such screen", async () => {
    const { unmount } = await show(answered(LEFT["reasons"]!));
    const { conversations } = LEFT["reasons"]!;
    const isOpen = rowsOf(`Conversations without a task, ${conversations.length}`).map((row) => within(row).queryByRole("link") !== null);
    expect(isOpen).toEqual([true, false, true]);
    expect(isOpen).toEqual(conversations.slice(0, 3).map(({ opens }) => opens !== null));
    unmount();
    await show(answered(FULL), ["", "leftovers"]);
    expect(screen.queryByRole("link", { name: first.title })).toBeNull();
    expect(text()).toContain(first.title);
  });
  it("has no button where nothing can be done with it, and says why instead", async () => {
    await show(answered(LEFT["reasons"]!));
    const { conversations } = LEFT["reasons"]!;
    await press(screen.getByRole("button", { name: /^\d+ more$/ }));
    const rows = rowsOf(`Conversations without a task, ${conversations.length}`);
    expect(rows).toHaveLength(conversations.length);
    rows.forEach((row, n) => {
      const { action, says } = conversations[n]!;
      expect(within(row).queryAllByRole("button").map((one) => one.textContent)).toEqual(action === null ? [] : [action.words]);
      expect(row.textContent).toContain(says);
    });
  });
  it("wears its project's colour on the project's name alone", async () => {
    await show();
    const [row] = rowsOf("Conversations without a task, 5");
    expect(within(row!).getByText(first.name).className).not.toBe("");
  });
});

describe("a fold", () => {
  it("opens in place, and the keyboard goes on with its first new row", async () => {
    await show();
    expect(rowsOf("Conversations without a task, 5")).toHaveLength(3);
    await press(part("Conversations without a task, 5").getByRole("button", { name: "2 more" }));
    const rows = rowsOf("Conversations without a task, 5");
    expect(rows).toHaveLength(5);
    expect(document.activeElement).toBe(rows[3]);
    expect(part("Conversations without a task, 5").queryByRole("button", { name: "2 more" })).toBeNull();
    // The other list has its own.
    expect(rowsOf("Left-over folders, 4")).toHaveLength(3);
    await press(part("Left-over folders, 4").getByRole("button", { name: "1 more" }));
    expect(rowsOf("Left-over folders, 4")).toHaveLength(4);
  });
  it("stays open when the Mac is asked again, and takes the keyboard no second time", async () => {
    const { next } = await show();
    await press(screen.getByRole("button", { name: "2 more" }));
    act(() => screen.getByRole("link", { name: "All lines" }).focus());
    await next(answered({ ...FULL, conversations: FULL.conversations.slice(0, 4), more_conversations: "1 more" }));
    expect(rowsOf("Conversations without a task, 4")).toHaveLength(4);
    expect(document.activeElement).toBe(screen.getByRole("link", { name: "All lines" }));
  });
  it("is not there where all are in view", async () => {
    await show(answered(LEFT["held"]!));
    expect(screen.queryByRole("button", { name: /more$/ })).toBeNull();
  });
});

describe("a folder", () => {
  it("says whether everything in it has landed, and has no button", async () => {
    await show();
    const rows = rowsOf("Left-over folders, 4");
    expect(rows[0]!.textContent).toBe("A folder in BillingNo task uses it. Everything in it has landed.");
    for (const row of rows) expect(within(row).queryByRole("button")).toBeNull();
  });
});

describe("reading", () => {
  it("says so for as long as the Mac has not answered", async () => {
    const { host, mac } = await show(UNREACHED);
    expect(screen.getByRole("status").textContent).toBe("Reading…");
    mac[AT] = answered(LEFT["nothing"]!);
    await act(() => host.clock.pass(20_000));
    expect(screen.queryByRole("status")).toBeNull();
    expect(text()).toContain("No calls for you here. Nothing is left over.");
  });
  it("says why the Mac will not say it", async () => {
    await show(refused("Oracle is older than this page.", 409));
    expect(screen.getByRole("status").textContent).toBe("Oracle is older than this page.");
  });
  it("keeps what was read when the Mac does not answer any more", async () => {
    const { next } = await show();
    await next(UNREACHED);
    expect(text()).toContain(FULL.says);
    expect(screen.queryByRole("status")).toBeNull();
  });
  it("looks again as soon as an action is over, and the row is gone", async () => {
    const { host, mac } = await show();
    mac[AT] = answered({ ...FULL, conversations: FULL.conversations.slice(1), more_conversations: "1 more" });
    await act(async () => {
      await host.actions.look("j7");
      await settled();
    });
    expect(screen.getByRole("heading", { level: 3, name: "Conversations without a task, 4" })).toBeTruthy();
    expect(screen.queryByText(FULL.conversations[0]!.last!)).toBeNull();
  });
  it("rests while nobody looks, and after a minute lets go of what agents said", async () => {
    const { host, mac } = await show();
    const look = (seen: DocumentVisibilityState) =>
      act(async () => {
        vi.spyOn(document, "visibilityState", "get").mockReturnValue(seen);
        document.dispatchEvent(new Event("visibilitychange"));
        await settled();
      });
    await look("hidden");
    mac[AT] = answered(LEFT["held"]!);
    await act(() => host.clock.pass(59_000));
    expect(text()).toContain(FULL.conversations[0]!.last!);
    await act(() => host.clock.pass(1000));
    expect(text()).not.toContain(FULL.conversations[0]!.last!);
    expect(screen.getByRole("status").textContent).toBe("Reading…");
    await look("visible");
    expect(text()).toContain(LEFT["held"]!.says);
  });
  it("asks for nothing where it is opened and nobody sees it", async () => {
    vi.spyOn(document, "visibilityState", "get").mockReturnValue("hidden");
    await show();
    expect(screen.getByRole("status").textContent).toBe("Reading…");
  });
  it("writes nothing of it into the browser's stores", async () => {
    sessionStorage.clear();
    localStorage.clear();
    await show();
    expect([sessionStorage.length, localStorage.length]).toEqual([0, 0]);
  });
});
