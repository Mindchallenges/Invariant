import { act, fireEvent, screen, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { aHost, remembering } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import sessions from ".";
import type { Task } from "./entities/contract";
import {
  CANNOT_TELL, DELIVERED, FILE, FIX, HELD, HELD_UP, KEY, OTHER, PASS, PERMISSION, QUESTION, REFUSED, STOPPED, TAKEN_BACK, TASK, UNREACHED, UNSURE, aMac, answered, conversation, refused,
} from "./tests/a-task";
import recorded from "./tests/recorded.json";

const EVERYWHERE = ["", "project", "task", "conversation", "page", "signoff", "question"];

async function show(task: Task = TASK, { set = () => {}, screens = EVERYWHERE, query = { key: KEY } }: { set?: (at: ReturnType<typeof aMac>) => void; screens?: string[]; query?: Record<string, string> } = {}) {
  const at = aMac(task);
  set(at);
  const ended = { id: "j7", state: "done", ok: true, over: null, headline: "Not run", line: "", why: null, output: "" };
  const base = aHost({ "GET /api/v1/job?id=j7": answered(ended) });
  const host = { ...base, installed: { screens, documentBlocks: [], projectSheets: [] }, reader: remembering(at.reader, base.clock), sender: at.sender };
  const shown = await showScreen(sessions, "task", { host, query });
  const next = async (more: Task) => {
    at.mac["/task"] = () => answered(more);
    await act(() => base.clock.pass(5000));
  };
  return { ...shown, at, next, clock: base.clock, ask: vi.spyOn(base.actions, "ask").mockResolvedValue() };
}

const text = () => document.body.textContent ?? "";
const inOrder = (...parts: string[]) => {
  let from = 0;
  for (const part of parts) {
    const at = text().indexOf(part, from);
    expect(at, `"${part}" after "${text().slice(Math.max(0, from - 60), from)}"`).toBeGreaterThanOrEqual(0);
    from = at + part.length;
  }
};
const press = async (element: HTMLElement) =>
  act(async () => {
    element.focus();
    fireEvent.click(element);
    await settled();
  });
const tap = (name: string | RegExp) => press(screen.getByRole("button", { name }));
/** A way's row, opened. */
async function way(title: string, at = 0) {
  const row = screen.getAllByText(title).map((one) => one.closest("details")).filter((one) => one !== null)[at]!;
  await act(async () => void (row.open = true));
  return { row, ...within(row) };
}
const follows = (one: Element, other: Element) => (one.compareDocumentPosition(other) & Node.DOCUMENT_POSITION_FOLLOWING) !== 0;
/** What can be tapped, in the order of the page, which is the keyboard's and a screen reader's too. */
const tapped = () => [...document.querySelectorAll<HTMLElement>("a[href], button, summary, textarea")];
/** The first of it after the line that says what is asked. */
const firstAfter = (says: string) => tapped().find((one) => follows(screen.getByText(says), one));
const TELL = "Tell the agent to do this";
const field = () => ({ name: "Say more to the agent, if you like" });

beforeEach(() => {
  sessionStorage.clear();
  vi.spyOn(document, "visibilityState", "get").mockReturnValue("visible");
});

describe("the feature", () => {
  it("has a task's screen, its conversation's and the leftovers', on the lines' tab, and none of its own", () => {
    expect([sessions.id, sessions.tabs]).toEqual(["oracle-sessions", []]);
    expect(sessions.screens.map(({ path, title, tab }) => [path, title, tab])).toEqual([["task", "A task", ""], ["conversation", "A conversation", ""], ["leftovers", "Leftovers", ""]]);
  });
});

describe("how it stands", () => {
  it("is said in the board's order", async () => {
    await show();
    inOrder(
      "All lines", "Billing, a new feature", "Invoice export", TASK.says,
      "What is going on", "The last test run had 3 failures. The agent has stopped",
      "Suggested next step", "Run the tests again. It runs the tests this task last ran", "Run the tests again",
      "Last message", "You", "Use the short date", "Agent", "Three tests still expect", "Open the conversation",
      "How far it is", "5 of 7 parts of its plan are done.", "Design", "Checking", "here now, 3 tests fail", "Landing", "comes last",
      "More you can do", "Open in Terminal", "Read its design", "Show it on the line",
      "Recent", "The test run failed", "12 minutes ago", "Its plan was changed", "1 day ago",
      "Runs on a large model", "Technical details",
    );
    expect(screen.getByRole("heading", { level: 2, name: "Invoice export" })).toBeTruthy();
    expect(screen.getByRole("link", { name: "All lines" }).getAttribute("href")).toBe("/");
    const parts = within(screen.getByRole("list", { name: "How far it is" })).getAllByRole("listitem");
    expect(parts.map((one) => one.getAttribute("aria-current"))).toEqual([null, null, "step", null]);
  });
  it("leaves out what the Mac does not know", async () => {
    await show({ ...TASK, route: null, going: [], step: null, last: [], far: null, more: [], recent: [], facts: [], technical: [], conversation: null, closed: "Its conversation is closed." });
    for (const gone of ["What is going on", "Suggested next step", "How far it is", "More you can do", "Recent", "Technical details", "Open the conversation", "Runs on"]) {
      expect(screen.queryByText(gone)).toBeNull();
    }
    expect(screen.getByText("Billing").parentElement?.textContent).toBe("Billing");
    inOrder("Last message", "Nothing was said yet.", "Its conversation is closed.");
  });

  it("does not say again that its conversation is closed where the first line has it among others", async () => {
    const closed = "Its conversation is closed.";
    await show({ ...TASK, says: `Nothing is asked. ${closed}`, step: null, last: [], conversation: null, closed });
    expect(screen.getAllByText((text) => text.includes(closed))).toHaveLength(1);
  });
  it("says how far its plan is where its route is not known", async () => {
    await show({ ...TASK, far: { says: "5 of 7 parts of its plan are done.", parts: [] } });
    expect(screen.queryByRole("list", { name: "How far it is" })).toBeNull();
    expect(screen.getByText("5 of 7 parts of its plan are done.")).toBeTruthy();
  });
  it("has the request that waits for the user right under its first line, as the one main button", async () => {
    const { host } = await show({ ...TASK, signoff: { kind: "screen", to: "signoff", query: { id: "0a" } } });
    const [look, step] = [screen.getByRole("button", { name: "Look at it" }), screen.getByRole("button", { name: "Run the tests again" })];
    inOrder(TASK.says, "Look at it", "What is going on");
    expect(look.className).not.toBe(step.className);
    await press(look);
    expect(host.navigation.go).toHaveBeenCalledWith("signoff", { id: "0a" });
  });
  it("has an answer the agent waits for right below its first line, before two rules that stop it", async () => {
    const task = { ...HELD_UP, says: "The agent has asked you a question. Nothing more happens here until you answer.", answer: QUESTION, step: TASK.step, stopped: [STOPPED, OTHER] };
    const { host } = await show(task);
    inOrder(task.says, "Answer its question. Which date goes into the file’s name?", "Open the question", "What stops it", "Open/closed", "Plain words", "Suggested next step", "Last message", "Open the conversation");
    const [answer, step] = ["Open the question", "Run the tests again"].map((name) => screen.getByRole("button", { name }));
    expect(firstAfter(task.says)).toBe(answer);
    expect(answer!.className).not.toBe(step!.className);
    expect(step!.className).toBe(screen.getByRole("button", { name: "Reply" }).className);
    await press(answer!);
    expect(host.navigation.go).toHaveBeenCalledWith("question", { id: "0a" });
  });
  it("has a permission above both columns of a Mac, and one way to the conversation", async () => {
    const task = { ...TASK, says: "The agent waits for your answer in its conversation.", answer: PERMISSION, step: null };
    await show(task);
    const open = screen.getByRole("button", { name: "Open the conversation" });
    expect(firstAfter(task.says)).toBe(open);
    expect(open.closest("header")).toBe(screen.getByRole("heading", { level: 2 }).closest("header"));
    for (const later of ["What is going on", "How far it is"]) expect(follows(open, screen.getByRole("heading", { name: later }))).toBe(true);
    expect(screen.queryByText("Suggested next step")).toBeNull();
  });
  it("has a sign-off before an answer, and still one main button", async () => {
    await show({ ...TASK, signoff: { kind: "screen", to: "signoff", query: { id: "0a" } }, answer: QUESTION, step: null });
    inOrder(TASK.says, "Look at it", "Answer its question.", "Open the question");
    expect(screen.getByRole("button", { name: "Look at it" }).className).not.toBe(screen.getByRole("button", { name: "Open the question" }).className);
    expect(screen.getByRole("button", { name: "Open the question" }).className).toBe(screen.getByRole("button", { name: "Open the conversation" }).className);
  });
  it("has no second way to the conversation where the suggested step opens it", async () => {
    await show({ ...TASK, step: PERMISSION });
    expect(screen.getAllByRole("button", { name: "Open the conversation" })).toHaveLength(1);
  });
  it("asks before each step, and shows how an earlier one ended", async () => {
    const { ask, host } = await show();
    const look = vi.spyOn(host.actions, "look");
    await tap("Run the tests again");
    await tap(/^Open in Terminal/);
    expect(ask.mock.calls).toEqual([["do:test"], ["do:terminal"]]);
    await tap(/^The test run failed/);
    expect(look).toHaveBeenCalledWith("j7");
    expect(screen.queryByRole("button", { name: /Its plan was changed/ })).toBeNull();
    await tap(/^Show it on the line/);
    expect(host.navigation.go).toHaveBeenCalledWith("project", { project: "/work/billing" });
  });
  it("opens a stop where another feature asks for one", async () => {
    const opens = { kind: "stop", to: "k", query: {} } as const;
    const { host } = await show({ ...TASK, more: [{ title: "Its queue", says: "", action: { id: "x", words: "", confirm: null, note: null, opens } }] });
    await tap("Its queue");
    expect(host.navigation.go).toHaveBeenCalledWith("", { stop: "k" });
  });
  it("opens its conversation", async () => {
    const { host } = await show();
    await tap("Open the conversation");
    expect(host.navigation.go).toHaveBeenCalledWith("conversation", { of: TASK.conversation });
  });
  it("looks again at once when an action is over", async () => {
    const { at, host } = await show();
    at.looks.length = 0;
    await act(async () => host.actions.look("j7"));
    expect(at.looks).toContain(`/task?key=${encodeURIComponent(KEY)}`);
  });
});

describe("a task nobody looks at", () => {
  it("goes from the page after a minute with what was said last, and is read again", async () => {
    const { clock } = await show(HELD_UP);
    const row = await way(FILE.title);
    fireEvent.change(row.getByRole("textbox", field()), { target: { value: "Only the export." } });
    const look = (state: DocumentVisibilityState) =>
      act(async () => {
        vi.spyOn(document, "visibilityState", "get").mockReturnValue(state);
        document.dispatchEvent(new Event("visibilitychange"));
        await settled();
      });
    await look("hidden");
    await act(() => clock.pass(59_000));
    expect(text()).toContain("Three tests still expect");
    await act(() => clock.pass(1000));
    expect(text()).not.toContain("Three tests still expect");
    expect(screen.getByRole("status").textContent).toBe("Reading it again.");
    await look("visible");
    expect(text()).toContain("Three tests still expect");
    const again = await way(FILE.title);
    expect(again.getByRole<HTMLTextAreaElement>("textbox", field()).value).toBe("Only the export.");
  });
});

describe("what the engine answers", () => {
  it.each(Object.entries(recorded.tasks as unknown as Readonly<Record<string, Task>>))("is drawn whole: %s", async (_name, task) => {
    await show(task);
    inOrder(task.name, task.title, task.says);
    for (const { title, ways, copies } of task.stopped) {
      expect(screen.getByRole("heading", { level: 3, name: title })).toBeTruthy();
      expect(copies.map(({ way: id }) => id).sort()).toEqual(task.can_tell ? [] : ways!.open.map(({ id }) => id).sort());
    }
    for (const { says } of task.recent) expect(screen.getAllByText(says).length).toBeGreaterThan(0);
    expect(screen.getAllByText(task.says)).toHaveLength(1);
    // What the first line asks for comes first; where it asks for nothing, what is suggested does.
    const asked = task.signoff !== null ? "Look at it" : (task.answer?.action.words ?? task.stopped[0]?.ways?.open[0]?.title ?? task.step?.action.words);
    if (asked !== undefined) expect(firstAfter(task.says)?.textContent).toContain(asked);
    expect(document.querySelectorAll("[tabindex]:not([tabindex='-1'], [tabindex='0'])")).toHaveLength(0);
    // One and no more: a step that is drawn has one button, and the last message does not lead there too.
    for (const step of [task.answer, task.step]) {
      if (step !== null) expect(screen.getAllByRole(step.action.opens?.kind === "today" ? "link" : "button", { name: step.action.words })).toHaveLength(1);
    }
    expect(screen.queryAllByRole("button", { name: TELL, hidden: true }).length > 0).toBe(task.can_tell && task.stopped.length > 0);
  });
});

describe("a task that is not there", () => {
  it("leads to the lines where the address names none", async () => {
    const { host } = await show(TASK, { query: {} });
    expect(host.navigation.instead).toHaveBeenCalledWith("");
  });
  it("says so, and leads to the lines", async () => {
    const { host } = await show(TASK, { set: (at) => (at.mac["/task"] = () => refused("This task is not on the line any more.", 404)) });
    expect(screen.getByRole("status").textContent).toBe("This task is not on the line any more.");
    await tap("To the lines");
    expect(host.navigation.go).toHaveBeenCalledWith("");
  });
  it("is said too when it goes while it is open, and nothing can be done with it any more", async () => {
    const { at, clock } = await show();
    at.mac["/task"] = () => refused("This task is not on the line any more.", 404);
    await act(() => clock.pass(5000));
    expect(screen.getByText("This task is not on the line any more.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: "Run the tests again" })).toBeNull();
  });
  it("stays as it was while the Mac does not answer", async () => {
    const { unmount } = await show(TASK, { set: (at) => (at.mac["/task"] = () => UNREACHED) });
    expect(screen.getByRole("status").textContent).toBe("The Mac did not answer. Trying again.");
    unmount();
    const { at, clock } = await show();
    at.mac["/task"] = () => UNREACHED;
    await act(() => clock.pass(5000));
    expect(screen.getByRole("button", { name: "Run the tests again" })).toBeTruthy();
    expect(screen.getByText("The Mac did not answer. Trying again.")).toBeTruthy();
  });
});

describe("what stops it", () => {
  it("comes first, with what follows framed and the ways after it", async () => {
    await show(HELD_UP);
    inOrder(
      HELD_UP.says, "What stops it", "Open/closed", STOPPED.found!, "Permanent.",
      "Ways through", FIX.title, "Recommended", PASS.title, PASS.when, FILE.title, "Not possible here",
      "None of these? Write to the agent in your own words.", "Reply", "Last message", "Technical details",
    );
    expect(screen.getAllByText("Permanent.")[0]?.closest("details")).toBeNull();
    expect(screen.getAllByText("Rule")).toHaveLength(1);
  });
  it("is three things at most, each with its own ways, and how many more there are", async () => {
    await show({ ...HELD_UP, stopped: [STOPPED, { ...OTHER, ways: null }], stopped_more: 2 });
    expect(screen.getAllByText("What stops it")).toHaveLength(2);
    expect(screen.getByRole("region", { name: "Ways through: Open/closed" })).toBeTruthy();
    inOrder("Plain words", "What it found cannot be read now.", "The ways through cannot be read now. Write to the agent, or look at it on the Mac.", "2 more. They show here once one of these is settled.");
  });
  it("sends the chosen way once, opens the conversation with it, and says what became of it when one is back", async () => {
    const { at, clock, host } = await show(HELD_UP);
    const row = await way(FILE.title);
    expect(row.getByText(FILE.then)).toBeTruthy();
    fireEvent.change(row.getByRole("textbox", field()), { target: { value: "Only the export." } });
    await press(row.getByRole("button", { name: TELL }));
    expect(at.sent[0]?.body).toMatchObject({ text: "Only the export.", about: { rule: STOPPED.rule, way: FILE.id } });
    expect(vi.mocked(host.navigation.go).mock.calls).toEqual([["conversation", { of: TASK.conversation }]]);
    expect(row.getByText("Sending in 4 seconds")).toBeTruthy();
    expect(row.queryByRole("textbox")).toBeNull();
    // What was tapped is gone; the keyboard is where it was.
    expect(row.row.contains(document.activeElement)).toBe(true);
    const other = await way(FIX.title);
    expect(other.getByRole<HTMLButtonElement>("button", { name: TELL }).disabled).toBe(true);
    await press(row.getByRole("button", { name: "Undo" }));
    expect(row.getByText(TAKEN_BACK.says)).toBeTruthy();
    expect(row.getByRole<HTMLTextAreaElement>("textbox", field()).value).toBe("Only the export.");
    expect(row.row.contains(document.activeElement)).toBe(true);
    at.mac["/conversation/send"] = () => answered({ ...HELD, id: "s2" });
    await press(row.getByRole("button", { name: TELL }));
    at.mac["/conversation"] = () => answered(conversation([{ ...DELIVERED, id: "s2" }]));
    await act(() => clock.pass(1000));
    expect(row.getByText("Delivered")).toBeTruthy();
    expect(row.getByRole("button", { name: "Open the conversation" })).toBeTruthy();
    expect(other.getByRole<HTMLButtonElement>("button", { name: TELL }).disabled).toBe(false);
  });
  it("counts down by the second, and tells who listens only once", async () => {
    const { at, clock } = await show(HELD_UP);
    at.mac["/conversation"] = () => answered(conversation([HELD]));
    const row = await way(FIX.title);
    await press(row.getByRole("button", { name: TELL }));
    await act(() => clock.pass(3000));
    const counts = row.getByText("Sending in 1 second");
    expect([counts.getAttribute("aria-hidden"), counts.parentElement?.getAttribute("role")]).toEqual(["true", "status"]);
    expect(within(counts.parentElement!).getByText("Sending")).toBeTruthy();
    await act(() => clock.pass(1000));
    expect(row.queryByText(/Sending in/)).toBeNull();
  });
  it("can be told again where it was not sent, and nowhere else", async () => {
    const { at } = await show(HELD_UP);
    at.mac["/conversation/send"] = () => answered(REFUSED);
    const row = await way(FIX.title);
    await press(row.getByRole("button", { name: TELL }));
    expect(row.getByText(REFUSED.says)).toBeTruthy();
    at.mac["/conversation/send"] = () => answered(UNSURE);
    await press(row.getByRole("button", { name: TELL }));
    expect(row.getByText(UNSURE.says)).toBeTruthy();
    expect(row.queryByRole("button", { name: TELL })).toBeNull();
    expect(row.getByRole("button", { name: "Open the conversation" })).toBeTruthy();
  });
  it("says when it has changed meanwhile, and loses nothing that was typed", async () => {
    const { at, next } = await show(HELD_UP);
    const row = await way(FILE.title);
    fireEvent.change(row.getByRole("textbox", field()), { target: { value: "Only the export." } });
    at.mac["/conversation/send"] = () => refused("This has changed. Look again.");
    await press(row.getByRole("button", { name: TELL }));
    expect(row.getByText("This has changed. Look again.").closest('[role="status"]')).toBeTruthy();
    await next({ ...HELD_UP, stopped: [{ ...STOPPED, ways: { open: [FIX], withheld: [] } }] });
    inOrder("This has changed. Look again.", "You had written this, and it was not sent:", "Only the export.");
    await tap("Put it away");
    expect(screen.queryByText("Only the export.")).toBeNull();
  });
  it.each([
    [() => UNREACHED, "The Mac did not answer, and knows of no choice of yours. Nothing was sent. Try again."],
    [() => refused("Too many messages are waiting already. Nothing was sent."), "Too many messages are waiting already. Nothing was sent."],
  ])("says why it came to nothing, and opens nothing", async (send, says) => {
    const { host } = await show(HELD_UP, { set: (at) => (at.mac["/conversation/send"] = send) });
    const row = await way(FIX.title);
    await press(row.getByRole("button", { name: TELL }));
    expect(row.getByText(says)).toBeTruthy();
    expect(host.navigation.go).not.toHaveBeenCalled();
    expect(row.getByRole<HTMLButtonElement>("button", { name: TELL }).disabled).toBe(false);
  });
  it("says that it looks for it while nobody answers, and holds the app still", async () => {
    const { at, host } = await show(HELD_UP);
    at.mac["/conversation/send"] = () => ((at.mac["/conversation"] = () => UNREACHED), UNREACHED);
    const row = await way(FIX.title);
    await press(row.getByRole("button", { name: TELL }));
    expect(row.getByText("The Mac did not answer. Looking whether your choice arrived there.")).toBeTruthy();
    expect(host.busy.held()).toBe(true);
  });
  it("says why nothing can be written there now", async () => {
    const closed = conversation([], { turn: null, may: { write: false, stop: false, answer: false, why_not: null, hint: "" } });
    await show(HELD_UP, { set: (at) => (at.mac["/conversation"] = () => answered(closed)) });
    const row = await way(FIX.title);
    await press(row.getByRole("button", { name: TELL }));
    expect(row.getByText("This page cannot write to the task’s conversation. Answer it on the Mac.")).toBeTruthy();
  });
  it("shows under the first line what was told before a reload, or past what is gone by now", async () => {
    const { unmount, next } = await show(HELD_UP);
    const row = await way(FILE.title);
    await press(row.getByRole("button", { name: TELL }));
    expect(screen.queryByText(`You told the agent: “${FILE.title}”.`)).toBeNull();
    await next(TASK);
    inOrder(TASK.says, `You told the agent: “${FILE.title}”.`, "The Mac started again and does not know what became of it. Look at the conversation.");
    unmount();
    await show(HELD_UP, { set: (at) => (at.mac["/conversation"] = () => answered(conversation([DELIVERED]))) });
    inOrder(HELD_UP.says, `You told the agent: “${FILE.title}”.`, "Delivered", "What stops it");
    expect(screen.getAllByText("Delivered")).toHaveLength(1);
  });
  it("lets another way be told once nobody knows what became of the first", async () => {
    const { clock } = await show(HELD_UP);
    const row = await way(FIX.title);
    await press(row.getByRole("button", { name: TELL }));
    await act(() => clock.pass(1000));
    expect(row.getByText(/^The Mac started again and does not know/)).toBeTruthy();
    const other = await way(FILE.title);
    expect(other.getByRole<HTMLButtonElement>("button", { name: TELL }).disabled).toBe(false);
  });
  it("gives what to say on the Mac where this page cannot write, and why", async () => {
    const { at } = await show(CANNOT_TELL);
    const fix = await way(FIX.title);
    expect(fix.getByText("Answer it in its own conversation on the Mac, with this sentence:")).toBeTruthy();
    expect(fix.getByText((_, one) => one?.tagName === "CODE" && one.textContent === "Fix what stops the landing.")).toBeTruthy();
    expect(fix.getByRole("button", { name: "Copy the sentence" })).toBeTruthy();
    expect(fix.getByText(CANNOT_TELL.why_not!)).toBeTruthy();
    expect([fix.queryByRole("textbox"), fix.queryByRole("button", { name: TELL })]).toEqual([null, null]);
    const once = await way(PASS.title);
    expect(once.getByText("Run this line at the Mac:")).toBeTruthy();
    expect(once.getByRole("button", { name: "Copy the line" })).toBeTruthy();
    const file = await way(FILE.title);
    expect(file.getAllByText(CANNOT_TELL.why_not!)).toHaveLength(1);
    expect(file.queryByText(/^Answer it in its own/)).toBeNull();
    expect(at.sent).toEqual([]);
  });
  it("asks for no words of your own where they cannot be written here", async () => {
    await show(CANNOT_TELL);
    expect(screen.queryByText(/^None of these/)).toBeNull();
    expect(screen.getByRole("button", { name: "Open the conversation" })).toBeTruthy();
  });
  it("says once why nothing can be sent and nothing opened, where that is one sentence", async () => {
    const closed = "It cannot be told whether its conversation is still open. Look on the Mac.";
    await show({ ...CANNOT_TELL, conversation: null, closed, why_not: closed, last: [] });
    await way(FIX.title);
    expect(screen.getAllByText(closed).every((one) => one.closest("details") !== null)).toBe(true);
  });
  it("has no way to reply where there is no conversation", async () => {
    await show({ ...CANNOT_TELL, conversation: null, closed: "Its conversation is closed.", why_not: null });
    expect(screen.queryByText(/^None of these/)).toBeNull();
    const fix = await way(FIX.title);
    expect(fix.getByText("This page cannot write to the task’s conversation. Answer it on the Mac.")).toBeTruthy();
  });
});
