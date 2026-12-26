import { act, fireEvent, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import type { Answer } from "../../sdk";
import documents from ".";
import type { NodeRead, Notes, TasksBehind } from "./entities/contract";
import { block, need, node, page, paragraph, part } from "./tests/a-library";
import { AGENT, KEPT, OTHER, PAGE, PAGES, STATES, UNREACHED, good, kept, note, notes, refused, sent, task, tasks, told } from "./tests/a-notebook";

const BILL = { project: "billing", page: "bill" };
const PAGE_AT = "GET /api/v1/documents/page?project=billing&page=bill";
const NOTES_AT = "GET /api/v1/notes?project=billing&page=bill";
const TASKS_AT = "GET /api/v1/documents/tasks?project=billing&page=bill";
const POST = { keep: "POST /api/v1/notes", change: "POST /api/v1/notes/change", tell: "POST /api/v1/notes/tell", untell: "POST /api/v1/notes/untell" };

/** What the Mac answers, by its address; a test changes it as it goes. */
let mac: Record<string, Answer<unknown>> = {};
let width = 0;

beforeEach(() => {
  mac = { [PAGE_AT]: good(PAGE) };
  width = window.innerWidth;
  sessionStorage.clear();
  localStorage.clear();
  history.replaceState(null, "", "/app/page/");
  class Watching {
    observe() {}
    disconnect() {}
  }
  vi.stubGlobal("IntersectionObserver", Watching);
  vi.stubGlobal("ResizeObserver", Watching);
  vi.stubGlobal("scrollTo", vi.fn());
  vi.stubGlobal("scrollBy", vi.fn());
  vi.stubGlobal("CSS", { escape: (text: string) => text });
  document.elementFromPoint = () => null;
  Element.prototype.scrollIntoView = vi.fn();
});
afterEach(() => {
  vi.unstubAllGlobals();
  window.innerWidth = width;
  document.documentElement.style.removeProperty("--sheet-height");
  document.getSelection()?.removeAllRanges();
});

/** A Mac's window, or a phone's: the style sheet knows where the first begins. */
function room(wide: boolean): void {
  window.innerWidth = wide ? 1440 : 390;
  document.documentElement.style.setProperty("--sheet-height", wide ? "100%" : "auto");
}

const have = (here: Partial<Notes>, behind: TasksBehind = tasks([])) => {
  mac[NOTES_AT] = good(notes(here));
  mac[TASKS_AT] = good(behind);
};

/** @param wide with room for a column at the right */
async function show(wide = true, query: Record<string, string> = BILL) {
  room(wide);
  const host = { ...aHost(mac), installed: { screens: ["project"], documentBlocks: [], projectSheets: [] } };
  return showScreen(documents, "page", { query, host });
}

const tap = async (element: Element) => {
  if (element instanceof HTMLElement) element.focus();
  fireEvent.pointerDown(element);
  fireEvent.click(element);
  await act(settled);
};
const button = (name: string | RegExp) => screen.getByRole("button", { name });
const noButton = (name: string | RegExp) => expect(screen.queryByRole("button", { name })).toBeNull();
const mine = () => within(screen.getByRole("heading", { name: "Your notes" }).closest("section") as HTMLElement);
const sheet = () => within(screen.getByRole("dialog"));
const sheetButtons = () => sheet().getAllByRole("button").map((one) => one.getAttribute("aria-label") ?? one.textContent);
const field = () => sheet().getByRole<HTMLTextAreaElement>("textbox", { name: "What is wrong or missing?" });
const type = (words: string) => fireEvent.change(field(), { target: { value: words } });
const leaveAt = (heading: string) => tap(button(`Leave a note: ${heading}`));
const bodies = (host: { sent: readonly { address: string; body: unknown }[] }) => host.sent.filter(({ address }) => address.includes("/notes"));

describe("beside a page", () => {
  it("draws nothing until the Mac has answered, and nothing for what is not there", async () => {
    const { host } = await show();
    noButton(/Leave a note/);
    expect(screen.queryByRole("complementary")).toBeNull();
    have({});
    await act(() => host.clock.pass(5000));
    expect(screen.queryByText("Your notes")).toBeNull();
    expect(screen.queryByText("Tasks behind this page")).toBeNull();
    expect(screen.getAllByRole("button", { name: /^Leave a note/ }).map((one) => one.textContent)).toEqual([
      "Leave a note: One bill a month",
      "Leave a note: Tokens",
      "Leave a note: Keys",
      "Leave a note: One date",
    ]);
  });
  it("has the tasks, then the notes, in a column where there is room for it", async () => {
    have({ notes: [note("a"), note("b", { place: null, heading: "Doors" })] }, tasks([task("s1", { says: "Being worked on." })]));
    await show();
    expect(within(screen.getByRole("complementary")).getAllByRole("heading").map((one) => one.textContent)).toEqual(["Tasks behind this page", "Your notes"]);
    expect(screen.getByText("Being worked on.")).toBeTruthy();
    expect(mine().getByText("Tokens")).toBeTruthy();
    expect(mine().getByText("On a section that is gone: “Doors”")).toBeTruthy();
    expect(mine().getByText("Words of a")).toBeTruthy();
    const link = screen.getByRole("link", { name: "Show it on the line: Task s1" });
    expect(link.getAttribute("href")).toMatch(/project\/?\?project=billing&stop=s1$/);
  });
  it("has each behind its name where there is less room", async () => {
    have({ notes: [note("a"), note("b")] }, tasks([task("s1"), task("s2"), task("s3")]));
    await show(false);
    expect(screen.queryByRole("complementary")).toBeNull();
    await tap(button("Tasks behind this page, 3"));
    expect(sheet().getByRole("heading", { name: "Tasks behind this page" })).toBeTruthy();
    expect(sheet().getByText("Task s3")).toBeTruthy();
    await tap(sheet().getByRole("button", { name: "Close" }));
    await tap(button("Your notes, 2"));
    expect(sheet().getAllByRole("listitem")).toHaveLength(2);
  });
  it("shows three and opens the rest in place, where the keyboard goes on", async () => {
    have({ notes: ["a", "b", "c", "d", "e"].map((id) => note(id)) }, tasks(["1", "2", "3", "4"].map((key) => task(key))));
    await show();
    expect(screen.queryByText("Words of d")).toBeNull();
    await tap(button("2 more"));
    expect(screen.getByText("Words of e")).toBeTruthy();
    expect(document.activeElement?.textContent).toContain("Words of d");
    noButton("2 more");
    await tap(button("1 more"));
    expect(screen.getByText("Task 4")).toBeTruthy();
  });
  it("says what cannot be read, offers no note meanwhile, and asks again by itself", async () => {
    mac[NOTES_AT] = refused("Your notes cannot be read now. None of them is lost.", 503);
    mac[TASKS_AT] = refused("Which tasks are behind this page cannot be read now.", 503);
    const { host } = await show();
    expect(screen.getByText("Your notes cannot be read now. None of them is lost.")).toBeTruthy();
    expect(screen.getByText("Which tasks are behind this page cannot be read now.")).toBeTruthy();
    noButton(/Leave a note/);
    have({ notes: [note("a")] });
    await act(() => host.clock.pass(5000));
    expect(screen.getByText("Words of a")).toBeTruthy();
    expect(screen.queryByText(/cannot be read now/)).toBeNull();
  });
  it("says the same behind its name where there is less room", async () => {
    mac[NOTES_AT] = refused("Your notes cannot be read now. None of them is lost.", 503);
    await show(false);
    await tap(button("Your notes"));
    expect(sheet().getByRole("status").textContent).toBe("Your notes cannot be read now. None of them is lost.");
  });
  it("leaves a page that is gone to say so itself", async () => {
    mac[NOTES_AT] = refused("There is no such page in these documents.", 404);
    mac[TASKS_AT] = refused("There is no such page in these documents.", 404);
    await show();
    expect(screen.queryByText("There is no such page in these documents.")).toBeNull();
    expect(screen.queryByRole("complementary")).toBeNull();
  });
  it("keeps what was read where the Mac does not answer any more", async () => {
    have({ notes: [note("a")] });
    const { host } = await show();
    mac[NOTES_AT] = UNREACHED;
    await act(() => host.clock.pass(20_000));
    expect(screen.getByText("Words of a")).toBeTruthy();
    expect(button("Leave a note: Tokens")).toBeTruthy();
  });
  it("has nothing of it on a draft", async () => {
    have({ notes: [note("a")] }, tasks([task("s1")]));
    const query = { ...BILL, draft: "s1" };
    mac[`${PAGE_AT}&draft=s1`] = good({ ...PAGE, draft: { session: "s1", task: "Bill by date", says: "This is a draft.", why: null, showing: true } });
    await show(true, query);
    expect(screen.getByText("Show what has landed")).toBeTruthy();
    noButton(/Leave a note/);
    expect(screen.queryByText("Your notes")).toBeNull();
    expect(screen.queryByText("Tasks behind this page")).toBeNull();
  });
  it("leads nowhere this app has no screen for", async () => {
    have({ notes: [note("a")] }, tasks([task("s1")]));
    room(true);
    await showScreen(documents, "page", { query: BILL, host: aHost(mac) });
    expect(screen.getByText("Task s1")).toBeTruthy();
    expect(screen.queryByText(/Show it on the line/)).toBeNull();
  });
  it("looks again where the page is another edition", async () => {
    have({});
    const { host } = await show();
    mac[PAGE_AT] = good({ ...PAGE, edition: "e2" });
    await act(() => host.clock.pass(60_000));
    have({ notes: [note("a")] });
    await tap(button("Show the newest"));
    expect(screen.getByText("Words of a")).toBeTruthy();
  });
});

describe("the first line of a page", () => {
  const CALLS = PAGES.sorting_needs_you.asked;
  it("says what its notes ask for, as they stand now, and else that nothing is", async () => {
    mac[PAGE_AT] = good({ ...PAGE, asked: PAGES.none.asked });
    have({});
    const { host } = await show();
    expect(screen.getByText("No calls for you here. Read it; nothing changes if you do not.")).toBeTruthy();
    mac[NOTES_AT] = good(PAGES.sorting_needs_you);
    await act(() => host.clock.pass(60_000));
    expect(CALLS).toBe("The task that sorts a note here needs you. Until you look at it, the note waits.");
    expect(screen.getByText(CALLS)).toBeTruthy();
    expect(screen.queryByText(/No calls for you here/)).toBeNull();
  });
  it("is the draft's own while one is shown", async () => {
    mac[`${PAGE_AT}&draft=s1`] = good({ ...PAGE, asked: "This is a draft.", draft: { session: "s1", task: "Bill by date", says: "Its changes are marked.", why: null, showing: true } });
    mac[NOTES_AT] = good(PAGES.sorting_needs_you);
    await show(true, { ...BILL, draft: "s1" });
    expect(screen.getByText("This is a draft.")).toBeTruthy();
    expect(screen.queryByText(CALLS)).toBeNull();
  });
});

describe("the mark at a section", () => {
  it("counts its notes, says how many wait for somebody, and opens them", async () => {
    have({ notes: [note("a", { may: ["change", "try", "take_back"], tone: "warn", says: "Not sorted yet: two tasks ended without it." }), note("b"), note("c", { place: "keys", heading: "Keys" })] });
    await show(false);
    expect(button("1 note: Keys")).toBeTruthy();
    await tap(button("2 notes, 1 not sorted: Tokens"));
    expect(sheet().getByRole("heading", { name: "Tokens" })).toBeTruthy();
    expect(sheet().getAllByRole("listitem")).toHaveLength(2);
    expect(sheet().queryByText("Words of c")).toBeNull();
    // Its name is the sheet's, so no row says it again.
    expect(sheet().getAllByText("Tokens")).toHaveLength(1);
  });
  it("is at the title for a note whose section is gone", async () => {
    have({ notes: [note("a", { place: null, heading: "Doors" })] });
    await show(false);
    await tap(button("1 note: One bill a month"));
    expect(sheet().getByText("On a section that is gone: “Doors”")).toBeTruthy();
  });
  it("is at the title for the need a page is about, and nowhere twice", async () => {
    const shown = part(0, [block(node("need", [paragraph("Because.")], { need: "D_1", places: "D_1" }))], { needs: { D_1: need("D_1", { title: "One bill a month" }) } });
    mac[PAGE_AT] = good({ ...PAGE, contents: [], shown });
    have({ notes: [note("a", { place: "D_1", heading: "One bill a month" })] });
    await show(false);
    expect(button("1 note: One bill a month")).toBeTruthy();
    expect(screen.getAllByRole("button", { name: /^Leave a note/ })).toHaveLength(1);
  });
  it("stands at no heading that has no name of its own", async () => {
    const headings: NodeRead[] = [node("heading", "Loose", { level: "2" }), node("need", [], { need: "D_1" })];
    mac[PAGE_AT] = good(page({ shown: part(0, headings.map((one) => block(one)), { needs: { D_1: need("D_1", { title: "Another" }) } }) }));
    have({});
    await show(false);
    expect(screen.getByRole("heading", { name: "Another" })).toBeTruthy();
    noButton(/Leave a note/);
  });
});

describe("how a note stands", () => {
  // Each row of "How a note stands": what it says is the Mac's, what can be done with it the app's.
  const [change, back, again, line] = ["Change it", "Take it back", "Try again", "Show it on the line"];
  const CAN: Record<keyof typeof STATES, readonly string[]> = {
    kept: [change, back],
    held: [change, back],
    failed: [change, again, back],
    twice: [change, again, back],
    off: [change, again, back],
    nothing: [change, back],
    sorting_calls: [line],
    sorting_lost: [line],
    sorting: [line],
    sorting_reopens: [line],
    paused: [change, back, line],
    paused_by_hand: [change, back, line],
    by_hand: [change, back, line],
    line_held: [change, back, line],
    line_held_by_the_budget: [change, back, line],
    line_held_by_starts: [change, back, line],
    waits_for_something: [change, back, line],
    others_first: [change, back, line],
    one_first: [change, back, line],
    beside: [change, back, line],
    comes_next: [change, back, line],
    soon: [change, back, line],
    line_unread: [change, back],
    not_seen_yet: [change, back],
    landed: [],
    dropped: [],
    worked_on: [line],
    task_failed: [line],
    item_by_hand: [line],
    backlog_by_hand: [line],
    backlog_by_itself: [line],
    backlog_behind_yours: [line],
    item_waits: [line],
    item_first: [line],
    not_on_the_line: [],
    backlog_unread: [],
    item_unread: [],
    covered: [line],
  };
  it.each(Object.keys(CAN) as (keyof typeof CAN)[])("as recorded: %s", async (name) => {
    const { says, tone, heading } = STATES[name];
    have({ notes: [STATES[name]] });
    await show();
    const row = within(mine().getByText(says).parentElement as HTMLElement);
    const does = [...row.queryAllByRole("button"), ...row.queryAllByRole("link")].map((one) => one.textContent);
    expect(does).toEqual(CAN[name].map((one) => `${one}: ${heading}`));
    expect(mine().getByText(says).className.includes("warn")).toBe(tone === "warn");
  });
  it("is tried again at a tap, and the keyboard stays with its row", async () => {
    have({ notes: [note("a", { may: ["change", "try", "take_back"], tone: "warn", says: "Not sorted yet: two tasks ended without it." })] });
    const { host } = await show();
    const waiting = note("a");
    mac[POST.change] = kept(waiting);
    mac[NOTES_AT] = good(notes({ notes: [waiting] }));
    await tap(button("Try again: Tokens"));
    expect(bodies(host)).toEqual([{ address: "/api/v1/notes/change", body: { id: "a", do: "try", words: null } }]);
    expect(screen.getByText(waiting.says)).toBeTruthy();
    expect(document.activeElement?.textContent).toContain("Words of a");
  });
  it("says why it was not tried again, and shows how it stands by then", async () => {
    have({ notes: [note("a", { may: ["change", "try", "take_back"] })] });
    await show();
    await tap(button("Try again: Tokens"));
    expect(screen.getByText("The Mac did not answer. Look how it stands, then try again.")).toBeTruthy();
    mac[POST.change] = refused("The line cannot be written just now.");
    await tap(button("Try again: Tokens"));
    expect(screen.getByText("The line cannot be written just now.")).toBeTruthy();
  });
});

describe("leaving a note", () => {
  const open = async (here: Partial<Notes> = {}, heading = "Tokens", wide = true) => {
    have(here);
    const shown = await show(wide);
    await leaveAt(heading);
    return shown;
  };
  it("says where, about what, and what becomes of it, and can be sent once something is typed", async () => {
    await open({ agents: [AGENT] });
    expect(screen.getByRole("dialog", { name: "Leave a note" }).textContent).toContain("Billing, One bill a month");
    expect(sheet().getByText("On: Tokens")).toBeTruthy();
    expect(sheet().getByText("A token opens one door.").tagName).toBe("BLOCKQUOTE");
    expect(sheet().getByText(PAGES.none.becomes ?? "")).toBeTruthy();
    const both = () => ["Add to the backlog", "Send to the agent"].map((name) => sheet().getByRole<HTMLButtonElement>("button", { name }).disabled);
    expect(both()).toEqual([true, true]);
    type("Not said.");
    expect(both()).toEqual([false, false]);
    expect(sheet().queryByText(/letters left/)).toBeNull();
    type("x".repeat(1801));
    expect(sheet().getByText("199 letters left")).toBeTruthy();
  });
  it("quotes nothing where the section begins with a table", async () => {
    await open({}, "Keys");
    expect(sheet().getByText("On: Keys")).toBeTruthy();
    expect(screen.getByRole("dialog").querySelector("blockquote")).toBeNull();
  });
  it("quotes what is marked in that section, and nothing that is marked in another", async () => {
    have({});
    await show();
    const text = screen.getByText(/It is good for a day/).firstChild as Text;
    const mark = () => document.getSelection()?.setBaseAndExtent(text, 24, text, text.length);
    mark();
    await leaveAt("Keys");
    expect(screen.getByRole("dialog").querySelector("blockquote")).toBeNull();
    await tap(sheet().getByRole("button", { name: "Go back" }));
    mark();
    // The browser lets go of it between the finger and the tap.
    fireEvent.pointerDown(button("Leave a note: Tokens"));
    document.getSelection()?.removeAllRanges();
    fireEvent.click(button("Leave a note: Tokens"));
    expect(screen.getByRole("dialog").querySelector("blockquote")?.textContent).toBe("It is good for a day.");
  });
  it("is kept once, closes, and leaves the keyboard at the mark", async () => {
    const { host } = await open();
    type("Not said.");
    const made = note("a", { words: "Not said.", says: "Kept. It goes to an agent to be sorted.", opens: null });
    mac[POST.keep] = kept(made);
    mac[NOTES_AT] = good(notes({ notes: [made] }));
    const add = sheet().getByRole("button", { name: "Add to the backlog" });
    fireEvent.click(add);
    expect(sheet().getByText("Keeping it.")).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Add to the backlog" })).toBeNull();
    fireEvent.click(add);
    await act(settled);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(bodies(host)).toHaveLength(1);
    expect(bodies(host)[0]?.body).toMatchObject({ ...BILL, place: "tokens", need: null, heading: "Tokens", quote: "A token opens one door.", words: "Not said." });
    expect(document.activeElement).toBe(button("1 note: Tokens"));
    expect(screen.getByText("Kept. It goes to an agent to be sorted.")).toBeTruthy();
  });
  it("marks what is private, gives the field the keyboard, and keeps what is typed", async () => {
    await open();
    const [says, [secret = ""]] = [KEPT.private.refused ?? "", KEPT.private.marks];
    type(`The key is ${secret}.`);
    mac[POST.keep] = good(KEPT.private);
    await tap(sheet().getByRole("button", { name: "Add to the backlog" }));
    expect(sheet().getByText(says).className).toContain("bad");
    expect(screen.getByRole("dialog").querySelector("mark")?.textContent).toBe(secret);
    expect(field().getAttribute("aria-invalid")).toBe("true");
    expect(document.activeElement).toBe(field());
    expect(field().value).toBe(`The key is ${secret}.`);
    type("The key is gone.");
    expect(sheet().queryByText(says)).toBeNull();
    expect(sheet().getByRole("button", { name: "Add to the backlog" })).toBeTruthy();
  });
  it("can be tried again as the same note where nobody answered, or it cannot be written", async () => {
    const { host } = await open({ agents: [AGENT] });
    type("Not said.");
    await tap(sheet().getByRole("button", { name: "Add to the backlog" }));
    expect(sheet().getByText("The Mac did not answer. What you typed is still here.")).toBeTruthy();
    expect(sheetButtons()).toEqual(["Close", "Try again", "Go back"]);
    const says = "The Mac cannot keep notes now. Nothing was kept, and what you typed is still here.";
    mac[POST.keep] = refused(says, 503);
    await tap(sheet().getByRole("button", { name: "Try again" }));
    expect(sheet().getByText(says)).toBeTruthy();
    mac[POST.keep] = kept(note("a", { words: "Not said." }));
    await tap(sheet().getByRole("button", { name: "Try again" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(new Set(bodies(host).map(({ body }) => (body as { once: string }).once)).size).toBe(1);
  });
  it("can only be left where the project is gone from this Mac", async () => {
    await open({ agents: [AGENT] });
    type("Not said.");
    mac[POST.keep] = refused("This project is not registered on this Mac.", 404);
    mac[NOTES_AT] = refused("This project is not registered on this Mac.", 404);
    await tap(sheet().getByRole("button", { name: "Add to the backlog" }));
    expect(screen.getAllByText("This project is not registered on this Mac.")).toHaveLength(1);
    expect(sheetButtons()).toEqual(["Close", "Go back"]);
    expect(field().value).toBe("Not said.");
  });
  it("keeps what is typed through a look at the Mac, a reload and the Close button, and not through Go back", async () => {
    const first = await open();
    type("Half a");
    await act(() => first.host.clock.pass(60_000));
    expect(field().value).toBe("Half a");
    // A reload ends no screen: the page is just gone.
    document.body.innerHTML = "";
    await show();
    expect(field().value).toBe("Half a");
    await tap(sheet().getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    await leaveAt("Tokens");
    expect(field().value).toBe("Half a");
    await tap(sheet().getByRole("button", { name: "Go back" }));
    await leaveAt("Tokens");
    expect(field().value).toBe("");
  });
  it("keeps the sheet where the notes cannot be read meanwhile", async () => {
    const { host } = await open();
    type("Half a");
    mac[NOTES_AT] = refused("Your notes cannot be read now. None of them is lost.", 503);
    await act(() => host.clock.pass(60_000));
    expect(field().value).toBe("Half a");
  });
  it.each(["becomes_no_line", "becomes_no_line_by_itself", "becomes_all_by_hand", "becomes_started_by_hand", "becomes_items_by_hand", "becomes_paused"] as const)("says what becomes of it in the project's own way: %s", async (name) => {
    await open(PAGES[name]);
    expect(sheet().getByText(PAGES[name].becomes ?? "")).toBeTruthy();
  });
  it("says that none can be written to where it has no backlog either", async () => {
    const { why_no_agent } = PAGES.agent_not_writable;
    await open({ ...PAGES.no_backlog, agents: [], why_no_agent });
    expect(sheet().getByText(why_no_agent ?? "")).toBeTruthy();
    expect(sheet().queryByRole("textbox")).toBeNull();
  });
  it("goes to the agent alone where the project has no backlog", async () => {
    await open(PAGES.no_backlog);
    expect(sheet().getByText("Billing has no backlog, so a note cannot be kept for it.")).toBeTruthy();
    expect(sheet().queryByRole("button", { name: "Add to the backlog" })).toBeNull();
    type("Not said.");
    expect(sheet().getByRole("button", { name: "Send to the agent" }).className).toContain("main");
  });
  it("has no field where it has no backlog and no agent is at work", async () => {
    await open(PAGES.no_backlog_no_agent);
    expect(screen.getByRole("dialog").textContent?.match(/While a task is under way there, you can send one to its agent\./g)).toHaveLength(1);
    expect(sheet().queryByRole("textbox")).toBeNull();
    expect(sheetButtons()).toEqual(["Close", "Go back"]);
  });
});

describe("a note that is there", () => {
  it("is given other words", async () => {
    have({ notes: [note("a")] });
    const { host } = await show();
    await tap(button("Change it: Tokens"));
    expect(screen.getByRole("dialog", { name: "Change your note" })).toBeTruthy();
    expect(field().value).toBe("Words of a");
    expect(sheet().getByText("It is sorted with these words.")).toBeTruthy();
    type("Better");
    const better = note("a", { words: "Better" });
    mac[POST.change] = kept(better);
    mac[NOTES_AT] = good(notes({ notes: [better] }));
    await tap(sheet().getByRole("button", { name: "Keep it" }));
    expect(bodies(host)).toEqual([{ address: "/api/v1/notes/change", body: { id: "a", do: "change", words: "Better" } }]);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(mine().getByText("Better")).toBeTruthy();
  });
  it("cannot be changed once an agent sorts it: sheet, row and buttons say the same", async () => {
    have({ notes: [note("a")] });
    await show();
    await tap(button("Change it: Tokens"));
    type("Better");
    const says = "An agent is sorting it now, so it cannot be changed. Leave another note.";
    mac[POST.change] = refused(says);
    have({ notes: [note("a", { may: [], says: "An agent is sorting it now.", opens: null })] });
    await tap(sheet().getByRole("button", { name: "Keep it" }));
    expect(sheet().getByText(says)).toBeTruthy();
    expect(field().value).toBe("Better");
    expect(sheetButtons()).toEqual(["Close", "Go back"]);
    await tap(sheet().getByRole("button", { name: "Go back" }));
    noButton(/Change it/);
  });
  it("is taken back after one question, and the keyboard is at the section again", async () => {
    have({ notes: [note("a")] });
    const { host } = await show();
    await tap(button("Take it back: Tokens"));
    expect(screen.getByRole("dialog", { name: "Take this note back?" })).toBeTruthy();
    expect(sheet().getByText("Nobody has sorted it yet. It is gone then.")).toBeTruthy();
    await tap(sheet().getByRole("button", { name: "Go back" }));
    expect(bodies(host)).toEqual([]);
    await tap(button("Take it back: Tokens"));
    mac[POST.change] = kept(null);
    have({});
    await tap(sheet().getByRole("button", { name: "Take it back" }));
    expect(bodies(host)).toEqual([{ address: "/api/v1/notes/change", body: { id: "a", do: "take_back", words: null } }]);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(screen.queryByText("Your notes")).toBeNull();
    expect(document.activeElement?.tagName).toBe("BUTTON");
  });
  it("is not said to be unsorted where an agent has looked at it", async () => {
    have({ notes: [note("a", { open: false, opens: null, says: "No item came of it. The agent says: “It is there.”" })] });
    await show();
    await tap(button("Take it back: Tokens"));
    expect(sheet().getByText("It is gone then.")).toBeTruthy();
  });
  it("cannot be taken back once an agent sorts it, and says so on its sheet", async () => {
    have({ notes: [note("a")] });
    await show();
    await tap(button("Take it back: Tokens"));
    const says = "An agent is sorting it now, so it cannot be taken back.";
    mac[POST.change] = refused(says);
    have({ notes: [note("a", { may: [], says: "An agent is sorting it now.", opens: null })] });
    await tap(sheet().getByRole("button", { name: "Take it back" }));
    expect(sheet().getByText(says)).toBeTruthy();
    expect(sheetButtons()).toEqual(["Close", "Go back"]);
  });
  it("goes back to the list it was tapped in", async () => {
    have({ notes: [note("a"), note("b")] });
    await show(false);
    await tap(button("2 notes: Tokens"));
    const [first] = sheet().getAllByRole("button", { name: "Take it back: Tokens" });
    if (first) await tap(first);
    mac[POST.change] = kept(null);
    have({ notes: [note("b")] });
    await tap(sheet().getByRole("button", { name: "Take it back" }));
    expect(sheet().getByRole("heading", { name: "Tokens" })).toBeTruthy();
    expect(sheet().getAllByRole("listitem")).toHaveLength(1);
  });
});

describe("sending it to an agent", () => {
  const write = async (here: Partial<Notes>) => {
    have(here);
    const shown = await show();
    await leaveAt("Tokens");
    type("Mind this.");
    return shown;
  };
  it("is not offered where no task is under way", async () => {
    await write({});
    expect(sheet().queryByRole("button", { name: /Send/ })).toBeNull();
    expect(sheetButtons()).toEqual(["Close", "Add to the backlog", "Go back"]);
  });
  it("says why where none can be written to, and leaves the backlog", async () => {
    const why = "The agent cannot be written to now. Look at its conversation.";
    await write({ why_no_agent: why });
    expect(sheet().getByText(why)).toBeTruthy();
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "Add to the backlog" }).disabled).toBe(false);
  });
  it("stands under the section with Undo, and gives its words back with it", async () => {
    const { host } = await write({ agents: [AGENT] });
    mac[POST.tell] = good(sent("held"));
    have({ agents: [AGENT], told: [told(sent("held"))] });
    await tap(sheet().getByRole("button", { name: "Send to the agent" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(bodies(host)[0]?.body).toMatchObject({ session: "a1", place: "tokens", words: "Mind this." });
    expect(screen.getByText("Sending")).toBeTruthy();
    expect(document.activeElement?.textContent).toContain("Sending");
    noButton(/1 note/);
    mac[POST.untell] = good(sent("cancelled"));
    have({ agents: [AGENT] });
    await tap(button("Undo"));
    expect(screen.queryByText(/Sending|Taken back/)).toBeNull();
    await leaveAt("Tokens");
    expect(field().value).toBe("Mind this.");
  });
  it("asks which where there are several, the one that changes this page first", async () => {
    const { host } = await write({ agents: [AGENT, OTHER] });
    await tap(sheet().getByRole("button", { name: "Send to an agent" }));
    expect(sheet().getByRole("group", { name: "Which one?" })).toBeTruthy();
    expect(sheet().getAllByRole("radio").map((one) => (one as HTMLInputElement).checked)).toEqual([false, false]);
    expect(sheet().getByRole<HTMLButtonElement>("button", { name: "Send it" }).disabled).toBe(true);
    await tap(sheet().getByRole("button", { name: "Go back" }));
    expect(field().value).toBe("Mind this.");
    await tap(sheet().getByRole("button", { name: "Send to an agent" }));
    fireEvent.click(sheet().getByRole("radio", { name: "Letters" }));
    await tap(sheet().getByRole("button", { name: "Send it" }));
    expect(sheet().getByText("The Mac did not answer. What you typed is still here.")).toBeTruthy();
    mac[POST.tell] = good(sent("queued"));
    have({ agents: [AGENT, OTHER], told: [told(sent("queued"))] });
    await tap(sheet().getByRole("button", { name: "Try again" }));
    expect(bodies(host).map(({ body }) => (body as { session: string }).session)).toEqual(["a2", "a2"]);
    expect(screen.getByText("It is sent when the agent is done")).toBeTruthy();
    expect(button("Take it back")).toBeTruthy();
  });
  it("can be tried again from the field where one agent is there", async () => {
    const { host } = await write({ agents: [AGENT] });
    await tap(sheet().getByRole("button", { name: "Send to the agent" }));
    mac[POST.tell] = good(sent("held"));
    await tap(sheet().getByRole("button", { name: "Try again" }));
    expect(bodies(host).map(({ address }) => address)).toEqual(["/api/v1/notes/tell", "/api/v1/notes/tell"]);
  });
  it("says why it was refused, and leaves what can still be done", async () => {
    await write({ agents: [AGENT] });
    const why = "The agent cannot be written to now. Look at its conversation.";
    mac[POST.tell] = refused(why);
    have({ why_no_agent: why });
    await tap(sheet().getByRole("button", { name: "Send to the agent" }));
    expect(sheet().getAllByText(why)).toHaveLength(1);
    expect(sheetButtons()).toEqual(["Close", "Add to the backlog", "Go back"]);
    expect(field().value).toBe("Mind this.");
  });
  it.each([
    ["Sent, checking that it arrived", "typed", []],
    ["Delivered", "delivered", []],
    ["Not confirmed. Look at it on the Mac.", "not_confirmed", []],
    ["Not sent: someone is typing on the Mac.", "refused", ["Send it again"]],
  ] as const)("says what became of it: %s", async (says, state, can) => {
    have({ told: [told(sent(state))] });
    await show();
    const line = screen.getByText(says);
    expect(within(line.parentElement as HTMLElement).queryAllByRole("button").map((one) => one.textContent)).toEqual(can);
    expect(line.className.includes("bad")).toBe(state === "refused" || state === "not_confirmed");
  });
  it("opens the sheet with its words where it is sent again, and stands there once", async () => {
    await write({ agents: [AGENT] });
    mac[POST.tell] = good(sent("refused"));
    have({ agents: [AGENT], told: [told(sent("refused"))] });
    await tap(sheet().getByRole("button", { name: "Send to the agent" }));
    await tap(button("Send it again"));
    expect(field().value).toBe("Mind this.");
    mac[POST.tell] = good(sent("held", { id: "m2" }));
    have({ agents: [AGENT], told: [told(sent("held", { id: "m2" })), told(sent("refused"))] });
    await tap(sheet().getByRole("button", { name: "Send to the agent" }));
    expect(screen.getByText("Sending")).toBeTruthy();
    expect(screen.queryByText(/Not sent/)).toBeNull();
  });
  it("is shown at the title where its section is gone", async () => {
    have({ told: [told(sent("delivered"), { place: null, heading: "Doors" })] });
    await show();
    expect(screen.getByText("On a section that is gone: “Doors”. Delivered")).toBeTruthy();
  });
});
