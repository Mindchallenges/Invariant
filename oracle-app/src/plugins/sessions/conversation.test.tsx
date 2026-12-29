import { act, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { aHost, remembering } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import sessions from ".";
import type { Asked, Conversation, Sent, Turn } from "./entities/contract";
import {
  ALWAYS, ASKS_PERMISSION, ASKS_QUESTION, BUSY, DELIVERED, FIX, HELD, HELD_UP, KEY, NOW, PERMIT, QUESTION, QUEUED, READ_ONLY, REFUSED, STOPPED, TAKEN_BACK, TALK, TASK, TWO_QUESTIONS, UNREACHED, UNSURE,
  agent, aMac, answered, conversation, later, posted, refused, sent, steps, you,
} from "./tests/a-task";
import recorded from "./tests/recorded.json";

const FIRST = [you("t1", "Use the short date in the file’s name."), agent("t2", "Done. **Three** tests still expect the long one."), steps("t3", ["Read export.py", "Ran the tests"])];
const [PHONE, TABLET, MAC] = [390, 800, 1280];

interface Shown {
  readonly width?: number;
  readonly sends?: readonly Sent[];
  readonly query?: Record<string, string>;
  readonly set?: (at: ReturnType<typeof aMac>) => void;
}

/** What a browser says of the page: jsdom measures nothing. */
const page = { y: 0, height: 700, whole: 3000 };

async function show(more: Partial<Conversation> = {}, { width = PHONE, sends = [], query = { of: TALK }, set = () => {} }: Shown = {}) {
  vi.stubGlobal("innerWidth", width);
  Object.assign(page, { y: 0, height: 700, whole: 3000 });
  const at = aMac();
  at.mac["/conversation"] = () => answered(conversation(sends, { turns: FIRST, ...more }));
  set(at);
  const base = aHost();
  const host = { ...base, installed: { screens: ["", "task", "conversation", "question", "signoff", "project"], documentBlocks: [], projectSheets: [] }, reader: remembering(at.reader, base.clock), sender: at.sender };
  const shown = await showScreen(sessions, "conversation", { host, query });
  const next = async (then: Partial<Conversation>, now: readonly Sent[] = sends) => {
    at.mac["/conversation"] = () => answered(conversation(now, { turns: [], joins: "t3", ...then }));
    await act(() => base.clock.pass(2000));
  };
  return { ...shown, at, next, clock: base.clock };
}

const press = (element: HTMLElement) =>
  act(async () => {
    element.focus();
    fireEvent.click(element);
    await settled();
  });
const button = (name: string | RegExp) => screen.getByRole<HTMLButtonElement>("button", { name });
const tap = (name: string | RegExp) => press(button(name));
const field = () => screen.getByRole<HTMLTextAreaElement>("textbox", { name: "Message the agent" });
const type = (text: string) => act(async () => void fireEvent.change(field(), { target: { value: text } }));
/** The reader scrolls the page to there. */
const read = (y: number) =>
  act(async () => {
    page.y = y;
    fireEvent.scroll(window);
    await settled();
  });
/** A text that is in sight: the row something folds to is there all the time, and hidden while it is open. */
const seen = (text: string) => screen.getAllByText(text).filter((one) => one.closest("[hidden]") === null);
/** A line that is asked for or allowed: its words stand apart, so that none of them breaks. */
const exact = (line: string) => (_: string, one: Element | null) => one?.matches("pre, p") === true && one.textContent === line;
const said = () => screen.getByRole("region", { name: "What was said" });
const HEAD_ROW = /^Invoice export .*Open the top of the page$/;
const FOOT_ROW = /Open the field$|Open what is asked$/;
const isShown = (name: string | RegExp, role = "button") => screen.queryByRole(role, { name }) !== null;
const isFolded = () => [isShown(HEAD_ROW), isShown(FOOT_ROW)];
const follows = (one: Element, other: Element) => (one.compareDocumentPosition(other) & Node.DOCUMENT_POSITION_FOLLOWING) !== 0;
const canTap = () => [...document.querySelectorAll<HTMLElement>("a[href], button, summary, textarea, input")].filter((one) => one.closest("[hidden]") === null);
const firstAfter = (says: string) => canTap().find((one) => follows(screen.getAllByText(says)[0]!, one));

beforeEach(() => {
  sessionStorage.clear();
  vi.spyOn(document, "visibilityState", "get").mockReturnValue("visible");
  vi.stubGlobal("matchMedia", () => ({ matches: false }));
  vi.spyOn(document.documentElement, "scrollHeight", "get").mockImplementation(() => page.whole);
  vi.stubGlobal("scrollY", 0);
  Object.defineProperty(window, "scrollY", { configurable: true, get: () => page.y });
  Object.defineProperty(window, "innerHeight", { configurable: true, get: () => page.height });
  const go = ({ top }: ScrollToOptions) => void (page.y = Math.max(0, Math.min(top!, page.whole - page.height)));
  vi.stubGlobal("scrollTo", vi.fn(go));
  Object.defineProperty(HTMLElement.prototype, "scrollTo", { configurable: true, value(this: HTMLElement, { top }: ScrollToOptions) { this.scrollTop = top!; } });
  vi.stubGlobal("scrollBy", vi.fn(({ top }: ScrollToOptions) => go({ top: page.y + top! })));
});

describe("a conversation on a phone", () => {
  it("has a screen of its own, on the lines' tab", () => {
    expect(sessions.screens.map(({ path, title, tab }) => [path, title, tab])).toContainEqual(["conversation", "A conversation", ""]);
  });
  it("says whose it is and who waits for whom, and opens where it ends", async () => {
    await show();
    expect(screen.getByRole("link", { name: "Invoice export" }).getAttribute("href")).toBe(`/task?key=${encodeURIComponent(KEY)}`);
    expect(screen.getByText("Billing").parentElement?.textContent).toBe("Billing, conversation");
    expect(screen.getByRole("heading", { level: 2, name: "Invoice export" })).toBeTruthy();
    expect(screen.getByText("The agent waits for your reply. Nothing more happens here until you write.")).toBeTruthy();
    expect([field().placeholder, isFolded(), page.y]).toEqual(["Message the agent", [false, false], 2300]);
  });
  it("leads to the lines where no task belongs to it", async () => {
    await show({ task: null });
    expect(screen.getByRole("link", { name: "All lines" }).getAttribute("href")).toBe("/");
  });
  it("leads to the lines where the address names none, or it is gone", async () => {
    const { host, unmount } = await show({}, { query: {} });
    expect(host.navigation.instead).toHaveBeenCalledWith("");
    unmount();
    const gone = await show({}, { set: (at) => (at.mac["/conversation"] = () => refused("This conversation is not here any more.", 404)) });
    expect(screen.getByText("This conversation is not here any more.")).toBeTruthy();
    await tap("To the lines");
    expect(gone.host.navigation.go).toHaveBeenCalledWith("");
  });
  it("keeps what is typed in sight where it goes while it is open, and sends nothing", async () => {
    const { at, clock, host } = await show();
    await type("Go on.");
    at.mac["/conversation"] = () => refused("This conversation is not here any more.", 404);
    await act(() => clock.pass(2000));
    expect(screen.getByText("You had written this, and it was not sent:")).toBeTruthy();
    expect(screen.getByText("Go on.")).toBeTruthy();
    expect(isShown("Send")).toBe(false);
    await tap("To the lines");
    expect(host.navigation.go).toHaveBeenCalledWith("");
  });
  it("says so while the Mac does not answer, and keeps what is there", async () => {
    const { at, clock, unmount } = await show({}, { set: (one) => (one.mac["/conversation"] = () => UNREACHED) });
    expect(screen.getByText("The Mac did not answer. Trying again.")).toBeTruthy();
    unmount();
    expect(at.sent).toEqual([]);
    const open = await show();
    open.at.mac["/conversation"] = () => UNREACHED;
    await act(() => open.clock.pass(2000));
    expect(screen.getByText("The Mac did not answer. Trying again.")).toBeTruthy();
    expect(within(said()).getByText(/tests still expect/)).toBeTruthy();
    await read(1000);
    expect(isShown(/^Invoice export Not up to date/)).toBe(true);
    void clock;
  });
});

describe("what was said", () => {
  it("stands with the agent named once for each run of its turns, and the user's as typed", async () => {
    await show({ turns: [you("a", "**as** typed"), agent("b", "One."), steps("c", ["Read x"]), agent("d", "Two."), you("e", "Fine.")] });
    const inside = within(said());
    expect(inside.getAllByText("Agent")).toHaveLength(1);
    expect(inside.getByText("**as** typed")).toBeTruthy();
    expect(said().textContent).toMatch(/You.*as.*Agent.*One\..*1 steps.*Two\..*You.*Fine\./s);
  });
  it("lays an agent's reply out", async () => {
    await show({ turns: [agent("a", "# What I did\n\nThe **name** of `a.csv`:\n\n1. short\n   - for each month\n2. dated\n\n```\nnpm test\n```\n[the run](https://example.org)")] });
    const inside = within(said());
    expect(inside.getByRole("heading", { name: "What I did" })).toBeTruthy();
    expect(inside.getByText("name").tagName).toBe("STRONG");
    expect(inside.getByText("a.csv").tagName).toBe("CODE");
    expect(inside.getAllByRole("list")).toHaveLength(2);
    expect(inside.getByText("npm test").closest("pre")).toBeTruthy();
    expect(inside.getByText("the run").textContent).toBe("the run");
  });
  it.each<[string, (key: string, text: string) => Turn]>([["the agent's", agent], ["the user's", you]])("draws hostile text as text: %s", async (_name, by) => {
    const text = `<img src=x onerror="alert(1)"><script>alert(2)</script> <a href="javascript:alert(3)">x</a> [y](javascript:alert(4)) https://example.org ${"w".repeat(5000)} שלום`;
    await show({ turns: [by("a", text)] });
    expect(said().querySelectorAll("img, script, a, iframe, [onerror], [style]")).toHaveLength(0);
    expect(said().textContent).toContain('<img src=x onerror="alert(1)"><script>alert(2)</script>');
    // The device reads each text in its own direction.
    expect(screen.getByText(/w{5000}/).closest("[dir=auto]")).toBeTruthy();
  });
  it("folds steps next to each other into one row, and says where one is under way or a text goes on", async () => {
    await show({ turns: [agent("a", "Long", { cut: true }), steps("b", ["Read x", "Ran <b>y</b>"], { text: "14 steps on the Mac, one is under way now", going: true })] });
    const row = within(said()).getByText("14 steps on the Mac, one is under way now").closest("details")!;
    expect(row.open).toBe(false);
    expect(within(row).getAllByRole("listitem", { hidden: true }).map((one) => one.textContent)).toEqual(["Read x", "Ran <b>y</b>"]);
    expect(screen.getByText("It goes on. The rest is on the Mac.")).toBeTruthy();
  });
  it("says where nothing was said yet, and where the reading ends", async () => {
    const { unmount } = await show({ turns: [] });
    expect(within(said()).getByText("Nothing was said yet.")).toBeTruthy();
    unmount();
    await show({ unread: "What is further back cannot be read here. Use the Mac." });
    expect(within(said()).getByText("What is further back cannot be read here. Use the Mac.")).toBeTruthy();
  });
  it("reads what was before when the reader nears the top, and says why where that fails", async () => {
    const { at } = await show({ earlier: "t1" });
    await read(1500);
    expect(at.looks.filter((one) => one.includes("earlier"))).toHaveLength(0);
    await read(300);
    expect(at.looks.filter((one) => one.includes("earlier"))).toHaveLength(1);
    expect(within(said()).getByText("The Mac did not answer.")).toBeTruthy();
    at.mac["/conversation/earlier"] = () => answered({ turns: [you("t0", "Hello.")], earlier: null, unread: null });
    await tap("Try again");
    expect(said().textContent!.indexOf("Hello.")).toBeLessThan(said().textContent!.indexOf("Use the short date"));
    expect(isShown("Try again")).toBe(false);
  });
  it("shows a way to what is new below, and stays where the reader is", async () => {
    const { next } = await show();
    await read(500);
    await next({ turns: [FIRST[2]!, agent("t4", "It is done.")], mark: "m2" });
    expect(page.y).toBe(500);
    await tap("New messages");
    expect([page.y, isShown("New messages")]).toEqual([2300, false]);
    // At the end it goes along by itself.
    page.whole = 3400;
    await next({ turns: [agent("t4", "It is done."), agent("t5", "All of it.")], joins: "t4", mark: "m3" });
    expect([page.y, isShown("New messages")]).toEqual([2700, false]);
  });
  it("stays where steps were opened at its end, also when nothing new comes in", async () => {
    const { next } = await show();
    page.whole = 3300;
    await act(async () => void within(said()).getByText("2 steps on the Mac").closest("details")!.dispatchEvent(new Event("toggle")));
    await next({});
    expect([page.y, isShown("New messages")]).toEqual([2300, false]);
  });
  it("stays at its end where the window gets smaller, and at the turn that is read", async () => {
    await show();
    page.height = 500;
    await act(async () => void window.dispatchEvent(new Event("resize")));
    expect(page.y).toBe(2500);
    await read(1200);
    page.height = 700;
    await act(async () => void window.dispatchEvent(new Event("resize")));
    expect(page.y).toBe(1200);
  });
  it("moves at once where the device asks for less motion", async () => {
    vi.stubGlobal("matchMedia", () => ({ matches: true }));
    const { next } = await show();
    await read(500);
    await next({ turns: [FIRST[2]!, agent("t4", "It is done.")], mark: "m2" });
    await tap("New messages");
    expect(vi.mocked(window.scrollTo)).toHaveBeenLastCalledWith({ top: 2300, behavior: "instant" });
    expect(document.querySelector("[data-moves=true]")).toBeNull();
  });
  it("goes when nobody has looked for a minute, and is read again", async () => {
    const { clock, at } = await show();
    await type("half a thought");
    const look = async (state: string) => {
      vi.spyOn(document, "visibilityState", "get").mockReturnValue(state as DocumentVisibilityState);
      await act(async () => {
        document.dispatchEvent(new Event("visibilitychange"));
        await settled();
      });
    };
    await look("hidden");
    await act(() => clock.pass(60_000));
    expect(document.body.textContent).not.toContain("tests still expect");
    expect([within(said()).getByText("Reading it again.") !== null, field().value]).toEqual([true, "half a thought"]);
    await look("visible");
    expect(within(said()).getByText(/tests still expect/)).toBeTruthy();
    expect(JSON.stringify({ ...sessionStorage, ...localStorage })).not.toMatch(/tests still expect|half a thought/);
    void at;
  });
  it("asks the Mac nothing while nobody looks, though it still looks for a sending, and has it afterwards", async () => {
    const { clock, at } = await show();
    await type("Change them.");
    at.mac["/conversation/send"] = () => ((at.mac["/conversation"] = () => UNREACHED), UNREACHED);
    await tap("Send");
    const look = (state: DocumentVisibilityState) =>
      act(async () => {
        vi.spyOn(document, "visibilityState", "get").mockReturnValue(state);
        document.dispatchEvent(new Event("visibilitychange"));
        await settled();
      });
    await look("hidden");
    const before = at.looks.length;
    await act(() => clock.pass(300_000));
    expect(at.looks).toHaveLength(before);
    at.mac["/conversation"] = () => answered(conversation([HELD], { turns: FIRST }));
    await look("visible");
    await act(settled);
    expect([within(said()).getByText("A message of yours") !== null, at.sent.length]).toEqual([true, 1]);
  });
  it("keeps no word of what was sent then, says its line, and what can be done where it was not sent", async () => {
    const { clock, at, next } = await show(ASKS_PERMISSION);
    await tap(/^Yes, this once/);
    expect(screen.getByRole("dialog")).toBeTruthy();
    const look = async (state: string) => {
      vi.spyOn(document, "visibilityState", "get").mockReturnValue(state as DocumentVisibilityState);
      await act(async () => {
        document.dispatchEvent(new Event("visibilitychange"));
        await settled();
      });
    };
    const away = async () => (await look("hidden"), await act(() => clock.pass(60_000)));
    await away();
    // The exact line on an open sheet is a text of the conversation too.
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(document.body.textContent).not.toContain(PERMIT.line!);
    await look("visible");
    await next({});
    await type("Change them.");
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Change them."));
    await tap("Send");
    await next({}, [REFUSED]);
    expect(isShown("Send it again")).toBe(true);
    await away();
    expect(document.body.textContent).not.toContain("Change them.");
    await look("visible");
    expect(within(said()).getByText("A message of yours")).toBeTruthy();
    expect(within(said()).getByText(`${REFUSED.says} Its words are not kept here any more. Write it again.`)).toBeTruthy();
    expect(isShown("Send it again")).toBe(false);
  });
});

describe("writing", () => {
  it("sends at a tap, shows what becomes of it under it, and takes it back while it can", async () => {
    const { at, clock } = await show();
    expect(button("Send").disabled).toBe(true);
    await type("Change them.");
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Change them."));
    await tap("Send");
    expect([field().value, at.sent.length]).toEqual(["", 1]);
    const mine = within(said()).getByText("Change them.");
    expect(within(said()).getByText("Sending in 4 seconds").getAttribute("aria-hidden")).toBe("true");
    expect(follows(mine, within(said()).getByText("Sending in 4 seconds"))).toBe(true);
    // Nobody is left without the keyboard, also once the browser has taken it from the arrow, a frame later.
    await act(async () => void (await new Promise(requestAnimationFrame)));
    expect(document.activeElement?.contains(field())).toBe(true);
    await act(() => clock.pass(500));
    await tap("Undo");
    expect([field().value, within(said()).queryByText("Change them.")]).toEqual(["Change them.", null]);
    expect(document.activeElement).not.toBe(document.body);
  });
  it("sends with Command and Return, and Return alone begins a line", async () => {
    const { at } = await show();
    await type("Go on.");
    await act(async () => void fireEvent.keyDown(field(), { key: "Enter" }));
    expect(at.sent).toHaveLength(0);
    await act(async () => {
      fireEvent.keyDown(field(), { key: "Enter", metaKey: true });
      await settled();
    });
    expect(at.sent).toHaveLength(1);
  });
  it.each<[string, Sent, string, string | null]>([
    ["one that waits", QUEUED, "It is sent when the agent is done", "Take it back"],
    ["one that is typed", sent("typed", "Sent, checking that it arrived"), "Sent, checking that it arrived", null],
    ["one that arrived", DELIVERED, "Delivered", null],
    ["one nobody confirmed", UNSURE, UNSURE.says, null],
    ["one that was not sent", REFUSED, REFUSED.says, "Send it again"],
    ["one that cannot be sent", { ...REFUSED, again: false }, REFUSED.says, null],
  ])("says what became of it: %s", async (_name, state, says, way) => {
    const { at, next } = await show();
    await type("Go on.");
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Go on."));
    await tap("Send");
    await next({}, [state]);
    const line = within(said()).getByText(says);
    expect(line.closest("[role=status]")).toBeTruthy();
    expect(["Undo", "Take it back", "Send it again"].filter((name) => isShown(name))).toEqual(way === null ? [] : [way]);
  });
  it("sends again only at a tap, and once", async () => {
    const { at, next, clock } = await show();
    await type("Go on.");
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Go on."));
    await tap("Send");
    await next({}, [REFUSED]);
    await act(() => clock.pass(30_000));
    expect(at.sent).toHaveLength(1);
    at.mac["/conversation/send"] = () => answered(posted({ ...HELD, id: "s2", until: NOW + 60 }, "Go on."));
    await tap("Send it again");
    expect(at.sent).toHaveLength(2);
    expect([within(said()).getAllByText("Go on.").length, within(said()).queryByText(REFUSED.says)]).toEqual([1, null]);
  });
  it("says over the field why something was not sent, with the words still in it", async () => {
    const { at } = await show({}, { set: (one) => (one.mac["/conversation/send"] = () => refused("Not sent: this command opens a menu. Use it on the Mac.")) });
    await type("/model");
    await tap("Send");
    expect(screen.getByText("Not sent: this command opens a menu. Use it on the Mac.").closest("[role=status]")).toBeTruthy();
    expect(field().value).toBe("/model");
    at.mac["/conversation/send"] = () => UNREACHED;
    await tap("Send");
    expect(screen.getByText("The Mac did not answer, and knows of nothing new from you. Nothing was sent. Try again.")).toBeTruthy();
  });
  it("says that it looks for one nobody answered, and holds the page still", async () => {
    const { at, host } = await show();
    await type("Go on.");
    at.mac["/conversation/send"] = () => ((at.mac["/conversation"] = () => UNREACHED), UNREACHED);
    await tap("Send");
    expect(screen.getByText("The Mac did not answer. Looking whether it arrived there.")).toBeTruthy();
    expect([button("Send").disabled, field().readOnly, host.busy.held()]).toEqual([true, true, true]);
  });
  it("says that nobody knows any more, where the Mac started again", async () => {
    const { at, next } = await show();
    await type("Go on.");
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Go on."));
    await tap("Send");
    await next({}, []);
    expect(within(said()).getByText("The Mac started again and does not know what became of it.")).toBeTruthy();
    expect(isShown("Undo")).toBe(false);
  });
  it("names what was sent before a reload by its kind, since its words are gone", async () => {
    await show(BUSY, { sends: [QUEUED, sent("held", "Stopping", { id: "s2", kind: "interrupt", until: NOW + 4, back: "Undo" }), { ...DELIVERED, id: "s3" }] });
    const inside = within(said());
    expect([inside.getByText("A message of yours"), inside.getByText("Stop"), inside.getByText("Stopping in 4 seconds")]).toHaveLength(3);
    expect(inside.queryByText("Delivered")).toBeNull();
  });
  it("stops the agent with the square, which is there while it works, and leaves what is typed", async () => {
    const { at, next } = await show(BUSY);
    expect(field().placeholder).toBe("Message the agent, for when it is done");
    await type("Then the tests.");
    await tap("Stop what the agent does now");
    expect(at.sent.map(({ to }) => to)).toEqual(["/conversation/stop"]);
    expect([within(said()).getByText("Stop").textContent, field().value]).toEqual(["Stop", "Then the tests."]);
    expect(button("Stop what the agent does now").disabled).toBe(true);
    await next(BUSY, [sent("delivered", "Delivered. The agent has stopped what it was doing.", { kind: "interrupt" })]);
    expect(within(said()).getByText("Delivered. The agent has stopped what it was doing.")).toBeTruthy();
    await next({});
    expect(isShown("Stop what the agent does now")).toBe(false);
  });
  it("says how many letters are left once they are few", async () => {
    await show();
    await type("w".repeat(7000));
    expect(screen.queryByText(/letters? left/)).toBeNull();
    await type("w".repeat(7999));
    expect(screen.getByText("1 letter left").getAttribute("role")).toBe("status");
  });
  it("lists the commands after a slash, puts one into the field at a tap, and sends nothing by it", async () => {
    const { at } = await show();
    expect(isShown(/compact/)).toBe(false);
    await type("/");
    expect([isShown(/^Make the conversation shorter \/compact$/), isShown(/^Start the conversation anew \/clear$/)]).toEqual([true, true]);
    expect(screen.getByText("Commands that open a menu work only on the Mac.")).toBeTruthy();
    await type("/cl");
    expect(isShown(/compact/)).toBe(false);
    await tap(/clear/);
    expect([field().value, document.activeElement, at.sent.length, isShown(/^Start the conversation anew/)]).toEqual(["/clear", field(), 0, false]);
    await type("what does / do?");
    expect(screen.queryByText("Commands that open a menu work only on the Mac.")).toBeNull();
  });
  it("gives way to the reason where nothing can be written", async () => {
    await show(READ_ONLY);
    expect(screen.queryByRole("textbox")).toBeNull();
    expect(seen(READ_ONLY.may!.why_not!)).toHaveLength(1);
    expect(isShown("Send")).toBe(false);
  });
  it("still has the square where nothing can be written and the agent works", async () => {
    await show({ may: { ...READ_ONLY.may!, stop: true } });
    expect([screen.queryByRole("textbox"), isShown("Stop what the agent does now")]).toEqual([null, true]);
  });
});

describe("a permission", () => {
  const YES = /^Yes, and do not ask again for this/;
  it("stands in the place of the field with its line and its choices, none of which is sent by a tap", async () => {
    const { at } = await show(ASKS_PERMISSION);
    const asked = within(screen.getByRole("group", { name: PERMIT.says }));
    expect([asked.getByText("This is what it asks for:"), asked.getByText(exact(PERMIT.line!)), asked.getByText(exact(PERMIT.choices[1]!.more!))]).toHaveLength(3);
    expect(asked.getAllByRole("button").map((one) => one.textContent)).toEqual(["Yes, this once", "Yes, and do not ask again for this", "No"]);
    expect(screen.queryByRole("textbox")).toBeNull();
    expect(firstAfter(ASKS_PERMISSION.says!)).toBe(asked.getAllByRole("button")[0]);
    await tap(YES);
    expect([at.sent.length, at.looks.at(-1)]).toEqual([0, `/conversation/choice?of=${encodeURIComponent(TALK)}&choice=2`]);
  });
  it("opens the sheet with the exact line and, for always, the exact rule and where it is kept; the yes is sent once", async () => {
    const { at } = await show(ASKS_PERMISSION);
    await tap(YES);
    const sheet = within(screen.getByRole("dialog", { name: ALWAYS.title }));
    for (const text of ["Billing, Invoice export", ALWAYS.says, "This is what it asks for:", "It adds this rule:", ALWAYS.kept!]) expect(sheet.getByText(text)).toBeTruthy();
    for (const line of [ALWAYS.line, ALWAYS.adds!]) {
      const drawn = sheet.getByText(exact(line));
      expect([...drawn.children].map((one) => one.textContent)).toEqual(line.split(" "));
    }
    const yes = sheet.getByRole("button", { name: "Always allow" });
    await act(async () => {
      fireEvent.click(yes);
      fireEvent.click(yes);
      await settled();
    });
    expect(at.sent).toEqual([{ to: "POST /conversation/choice", body: { of: TALK, choice: 2, turn: ALWAYS.turn } }]);
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(within(said()).getByText("Yes, and do not ask again for this")).toBeTruthy();
    expect(document.activeElement).not.toBe(document.body);
    // While it is on its way nothing can be answered twice.
    expect(screen.getAllByRole<HTMLButtonElement>("button", { name: /^Yes|^No$/ }).every((one) => one.disabled)).toBe(true);
  });
  it("sends nothing where one goes back", async () => {
    const { at } = await show(ASKS_PERMISSION, { set: (one) => (one.mac["/conversation/choice"] = () => answered({ ...ALWAYS, title: "Allow this once?", adds: null, kept: null, run: "Allow once" })) });
    await tap("Yes, this once");
    expect(screen.queryByText("It adds this rule:")).toBeNull();
    await tap("Go back");
    expect([at.sent.length, screen.queryByRole("dialog")]).toEqual([0, null]);
  });
  it("cannot be confirmed for ever, and is asked anew at a tap", async () => {
    const { at, clock } = await show(ASKS_PERMISSION);
    await tap(YES);
    await act(() => clock.pass(121_000));
    expect(screen.getByText("It can no longer be confirmed.")).toBeTruthy();
    expect(isShown("Always allow")).toBe(false);
    at.mac["/conversation/choice"] = () => answered({ ...ALWAYS, expires: NOW + 300, turn: "yes-3" });
    await tap("Look again");
    await tap("Always allow");
    expect(at.sent[0]?.body).toMatchObject({ turn: "yes-3" });
  });
  it("says in the sheet why it cannot be asked or was not sent", async () => {
    const { at } = await show(ASKS_PERMISSION);
    const slow = later<Asked>();
    at.mac["/conversation/choice"] = slow.say;
    await tap(YES);
    expect(within(screen.getByRole("dialog")).getByRole("status").textContent).toBe("Asking the Mac what this would do.");
    await act(async () => {
      slow.come(refused("The agent does not ask for this any more."));
      await settled();
    });
    expect(within(screen.getByRole("dialog")).getByText("The agent does not ask for this any more.")).toBeTruthy();
    expect([isShown("Go back"), isShown("Look again")]).toEqual([true, true]);
  });
  it("says in the sheet that it looks for a yes nobody answered", async () => {
    const { at, clock } = await show(ASKS_PERMISSION);
    await tap(YES);
    at.mac["POST /conversation/choice"] = () => ((at.mac["/conversation"] = () => UNREACHED), UNREACHED);
    await tap("Always allow");
    expect(within(screen.getByRole("dialog")).getByText("The Mac did not answer. Looking whether it arrived there.")).toBeTruthy();
    at.mac["/conversation"] = () => answered(conversation([], { ...ASKS_PERMISSION, turns: FIRST }));
    await act(() => clock.pass(10_000));
    expect(within(screen.getByRole("dialog")).getByText("The Mac did not answer, and knows of nothing new from you. Nothing was sent. Try again.")).toBeTruthy();
    expect(at.sent).toHaveLength(1);
  });
  it("is only read where it cannot be answered here, and the field stays", async () => {
    const says = "The agent waits for your yes or no. Answer it on the Mac: nothing more happens here until you do.";
    await show({ ...ASKS_PERMISSION, says, may: { ...ASKS_PERMISSION.may!, answer: false } });
    const asked = within(screen.getByRole("group", { name: PERMIT.says }));
    expect([asked.getByText(exact(PERMIT.line!)) !== null, asked.queryAllByRole("button"), field() !== null]).toEqual([true, [], true]);
  });
  it("says why above the field where it cannot even be read", async () => {
    const why = "What it asks cannot be read here. Answer it on the Mac.";
    await show({ ...ASKS_PERMISSION, asks: null, may: { ...ASKS_PERMISSION.may!, answer: false, why_not: why } });
    expect(seen(why).map((one) => follows(one, field()))).toEqual([true]);
    await read(1000);
    expect(isShown(new RegExp(why))).toBe(true);
  });
});

describe("a question in the conversation", () => {
  it("with one answer is answered with a tap on it, once, and can be undone", async () => {
    const { at } = await show(ASKS_QUESTION);
    expect(firstAfter(ASKS_QUESTION.says!)?.textContent).toContain("The short one");
    const choice = () => screen.getByRole<HTMLButtonElement>("button", { name: /^The short one 2026-11$/ });
    await press(choice());
    expect(at.sent).toEqual([{ to: "/conversation/answer", body: { of: TALK, turn: "turn-1", answers: [{ choices: [1], other: null }] } }]);
    expect([choice().disabled, within(said()).getByText("The short one") !== null, isShown("Undo")]).toEqual([true, true, true]);
    at.mac["/conversation/undo"] = () => answered({ ...TAKEN_BACK, kind: "question" });
    await tap("Undo");
    expect([choice().disabled, isShown("Undo")]).toEqual([false, false]);
  });
  it("takes one's own words", async () => {
    const { at } = await show(ASKS_QUESTION);
    const row = screen.getByText("In your own words", { selector: "summary *" }).closest("details")!;
    await act(async () => void (row.open = true));
    const own = within(row).getByRole("textbox");
    expect(within(row).getByRole<HTMLButtonElement>("button", { name: "Send the answer" }).disabled).toBe(true);
    await act(async () => void fireEvent.change(own, { target: { value: "The year alone" } }));
    await press(within(row).getByRole("button", { name: "Send the answer" }));
    expect(at.sent[0]?.body).toMatchObject({ answers: [{ choices: [], other: "The year alone" }] });
  });
  it("of several parts is picked first and sent together", async () => {
    const { at, next } = await show({ ...ASKS_QUESTION, asks: TWO_QUESTIONS });
    expect(button("Send the answer").disabled).toBe(true);
    await act(async () => void fireEvent.click(screen.getByRole("radio", { name: "The long one" })));
    await act(async () => void fireEvent.click(screen.getByRole("checkbox", { name: "Amount" })));
    await act(async () => void fireEvent.click(screen.getAllByRole("checkbox", { name: "In your own words" })[0]!));
    expect(button("Send the answer").disabled).toBe(true);
    await act(async () => void fireEvent.change(screen.getByRole("textbox"), { target: { value: "Tax" } }));
    await next({ ...ASKS_QUESTION, asks: { ...TWO_QUESTIONS } });
    await tap("Send the answer");
    expect(at.sent[0]?.body).toMatchObject({ answers: [{ choices: [2], other: null }, { choices: [2], other: "Tax" }] });
    expect(within(said()).getByText(/The long one\s*Amount, Tax/)).toBeTruthy();
  });
  it("is only read where it cannot be answered here", async () => {
    await show({ ...ASKS_QUESTION, asks: TWO_QUESTIONS, may: { ...READ_ONLY.may! } });
    const asked = within(screen.getByRole("group", { name: TWO_QUESTIONS.says }));
    for (const text of ["Which date goes into the file’s name?", "Which columns does it need?", "2026-11"]) expect(asked.getByText(text)).toBeTruthy();
    expect([asked.queryAllByRole("button"), asked.queryAllByRole("radio"), screen.queryByRole("textbox")]).toEqual([[], [], null]);
  });
  it("is not answered where another one stands there by now", async () => {
    const { at } = await show(ASKS_QUESTION, { set: (one) => (one.mac["/conversation/answer"] = () => refused("This answer does not fit what is asked. Nothing was sent.")) });
    await press(button(/^The long one$/));
    expect(at.sent).toHaveLength(1);
    expect(screen.getByText("This answer does not fit what is asked. Nothing was sent.")).toBeTruthy();
  });
});

describe("what waits outside of the conversation", () => {
  const says = "The agent has asked you a question. It goes on once you have answered it.";
  it("has its way right below the first line, folded or not", async () => {
    const { host } = await show({ says, short: "Your call", answer: QUESTION });
    expect(firstAfter(says)).toBe(button("Open the question"));
    await read(1000);
    expect(isFolded()).toEqual([true, true]);
    await tap("Open the question");
    expect(host.navigation.go).toHaveBeenCalledWith("question", { id: "0a" });
  });
  it("stands beside what is asked in it", async () => {
    await show({ ...ASKS_PERMISSION, says: "The agent waits for your yes or no, and has asked you a question.", answer: QUESTION });
    expect([isShown("Open the question"), isShown("Yes, this once")]).toEqual([true, true]);
  });
});

describe("folding while one reads", () => {
  it("folds both to a row each that says what is behind it, and a tap opens that one alone", async () => {
    await show(BUSY);
    await type("Then the tests, all of them.");
    await act(async () => field().blur());
    await read(2290);
    expect(isFolded()).toEqual([false, false]);
    await read(2000);
    expect(isFolded()).toEqual([true, true]);
    expect([isShown(/^Invoice export Under way/), isShown(/^Then the tests, all of them\./)]).toEqual([true, true]);
    expect([screen.queryByRole("textbox"), screen.queryByRole("link", { name: "Invoice export" })]).toEqual([null, null]);
    await tap(FOOT_ROW);
    expect([isFolded(), field().value]).toEqual([[true, false], "Then the tests, all of them."]);
    await tap(HEAD_ROW);
    expect(isFolded()).toEqual([false, true]);
    await read(1500);
    expect(isFolded()).toEqual([true, true]);
  });
  it("gives the keyboard to what opened, and to the row where what had it folded", async () => {
    await show(ASKS_PERMISSION);
    await act(async () => button("No").focus());
    await read(1000);
    expect(document.activeElement).toBe(button(FOOT_ROW));
    expect(document.activeElement?.getAttribute("aria-expanded")).toBe("false");
    await tap(FOOT_ROW);
    expect(document.activeElement?.contains(button("No"))).toBe(true);
    await tap(HEAD_ROW);
    expect(document.activeElement?.contains(screen.getByRole("link", { name: "Invoice export" }))).toBe(true);
  });
  it("says in the row that a permission is asked, once aloud, and opens nothing by itself", async () => {
    const { next } = await show(BUSY);
    await read(1000);
    const aloud = () => [...document.querySelectorAll("[role=status]")].filter((one) => one.textContent === ASKS_PERMISSION.says);
    expect(aloud()).toHaveLength(0);
    await next(ASKS_PERMISSION);
    expect([isShown(/^Invoice export Your call/), isShown(/^Your call: it asks to use the terminal Open what is asked$/), isFolded()]).toEqual([true, true, [true, true]]);
    expect(aloud()).toHaveLength(1);
    // The row is told by its colour too, as the first line is.
    expect(screen.getByText(PERMIT.short).className).toContain("warn");
    await tap(FOOT_ROW);
    expect(isShown("Yes, this once")).toBe(true);
  });
  it("never folds the foot while the field has the keyboard or a message can be undone", async () => {
    const { at, next } = await show();
    await act(async () => field().focus());
    await type("Go on.");
    await read(1000);
    expect(isFolded()).toEqual([true, false]);
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Go on."));
    await tap("Send");
    await read(500);
    expect(isFolded()).toEqual([true, false]);
    await next({}, [QUEUED]);
    await read(100);
    expect(isFolded()).toEqual([true, true]);
  });
  it("counts the reader's scrolling alone, and not what the page does itself", async () => {
    const { next } = await show();
    page.whole = 3600;
    await next({ turns: [FIRST[2]!, agent("t4", "More.")], mark: "m2" });
    await act(async () => void fireEvent.scroll(window));
    expect([page.y, isFolded()]).toEqual([2900, [false, false]]);
  });
  it.each([TABLET, MAC])("does not fold from 720 px on: %i", async (width) => {
    await show({}, { width });
    await read(100);
    expect(isFolded()).toEqual([false, false]);
  });
  it("opens again what is folded where the window gets wider", async () => {
    await show();
    await read(100);
    expect(isFolded()).toEqual([true, true]);
    vi.stubGlobal("innerWidth", TABLET);
    await act(async () => void window.dispatchEvent(new Event("resize")));
    expect([isFolded(), field() !== null]).toEqual([[false, false], true]);
  });
});

describe("on a Mac", () => {
  const beside = () => screen.getByRole("region", { name: "The task" });
  it("has the task at the left with what stops it, its next step, what can be done and what happened", async () => {
    await show({}, { width: MAC, set: (at) => (at.mac["/task"] = () => answered({ ...HELD_UP, step: TASK.step })) });
    const inside = within(beside());
    for (const name of ["Open/closed", "Suggested next step", "More you can do", "Recent"]) expect(inside.getByRole("heading", { name })).toBeTruthy();
    // What only leads to the conversation that stands beside it is left out, and so is what the head says already.
    expect(inside.queryByText(/^None of these/)).toBeNull();
    expect(inside.queryByText("Last message")).toBeNull();
    expect(inside.queryByRole("button", { name: "Open the conversation" })).toBeNull();
    expect(screen.getAllByRole("heading", { name: "Invoice export" })).toHaveLength(1);
    // The way to do what the first line asks for comes before it.
    expect(follows(field(), beside())).toBe(true);
  });
  it("tells a way beside the conversation, where it appears, and opens nothing", async () => {
    const { at, host } = await show({}, { width: MAC, set: (one) => (one.mac["/task"] = () => answered(HELD_UP)) });
    const row = within(beside()).getByText(FIX.title).closest("details")!;
    await act(async () => void (row.open = true));
    const worded = "About “Open/closed”: I choose “Fix the cause”.";
    at.mac["/conversation/send"] = () => answered(posted(HELD, worded));
    await press(within(row).getByRole("button", { name: "Tell the agent to do this" }));
    expect(at.sent[0]?.body).toMatchObject({ about: { rule: STOPPED.rule, way: FIX.id } });
    expect(within(said()).getByText(worded)).toBeTruthy();
    expect(within(row).getByText("Sending in 4 seconds")).toBeTruthy();
    expect(within(row).queryByRole("button", { name: "Open the conversation" })).toBeNull();
    expect(host.navigation.go).not.toHaveBeenCalled();
  });
  it("is the conversation alone where no task belongs to it, or the task cannot be read", async () => {
    const { unmount } = await show({ task: null }, { width: MAC });
    expect(screen.queryByRole("region", { name: "The task" })).toBeNull();
    unmount();
    await show({}, { width: MAC, set: (at) => (at.mac["/task"] = () => refused("This task is not on the line any more.", 404)) });
    expect(screen.queryByRole("region", { name: "The task" })).toBeNull();
    expect(field()).toBeTruthy();
  });
  it("keeps each of the two where its reader is, and shows what is new below", async () => {
    const { next } = await show({}, { width: MAC });
    const column = said().parentElement!;
    Object.defineProperties(column, { scrollHeight: { get: () => 2000 }, clientHeight: { get: () => 500 } });
    column.scrollTop = 300;
    await act(async () => void fireEvent.scroll(column));
    await next({ turns: [FIRST[2]!, agent("t4", "It is done.")], mark: "m2" });
    expect([column.scrollTop, page.y]).toEqual([300, 0]);
    await tap("New messages");
    expect(column.scrollTop).toBe(1500);
  });
  it("lets go of the task beside it too, and has both again", async () => {
    const { clock, at } = await show({}, { width: MAC });
    const look = (state: DocumentVisibilityState) =>
      act(async () => {
        vi.spyOn(document, "visibilityState", "get").mockReturnValue(state);
        document.dispatchEvent(new Event("visibilitychange"));
        await settled();
      });
    expect(beside()).toBeTruthy();
    await look("hidden");
    const before = at.looks.length;
    await act(() => clock.pass(120_000));
    expect([at.looks.length, screen.queryByRole("region", { name: "The task" })]).toEqual([before, null]);
    await look("visible");
    expect(within(beside()).getByRole("heading", { name: "More you can do" })).toBeTruthy();
  });
  it("asks for the task only there", async () => {
    const { at } = await show();
    expect(at.looks.some((one) => one.startsWith("/task"))).toBe(false);
  });
});

describe("from the task's screen", () => {
  it("opens the conversation with the way that was told and its Undo", async () => {
    vi.stubGlobal("innerWidth", PHONE);
    const at = aMac(HELD_UP);
    const worded = "About “Open/closed”: I choose “Fix the cause”.";
    at.mac["/conversation/send"] = () => answered(posted(HELD, worded));
    const base = aHost();
    const host = { ...base, installed: { screens: ["", "task", "conversation"], documentBlocks: [], projectSheets: [] }, reader: remembering(at.reader, base.clock), sender: at.sender };
    const { unmount } = await showScreen(sessions, "task", { host, query: { key: KEY } });
    const row = screen.getByText(FIX.title).closest("details")!;
    await act(async () => void (row.open = true));
    await press(within(row).getByRole("button", { name: "Tell the agent to do this" }));
    await waitFor(() => expect(host.navigation.go).toHaveBeenCalledWith("conversation", { of: TALK }));
    unmount();
    at.mac["/conversation"] = () => answered(conversation([HELD], { turns: FIRST }));
    await showScreen(sessions, "conversation", { host, query: { of: TALK } });
    expect(within(said()).getByText(worded)).toBeTruthy();
    expect([isShown("Undo"), at.sent.length]).toEqual([true, 1]);
  });
});

describe("what the engine answers", () => {
  const talks = Object.entries(recorded.conversations as unknown as Readonly<Record<string, Conversation>>);
  const sheets = Object.entries(recorded.sheets as unknown as Readonly<Record<string, Asked>>);
  const states = Object.entries(recorded.sends as unknown as Readonly<Record<string, Sent>>);
  const showIt = (one: Conversation, more: Shown = {}) => show({}, { ...more, set: (at) => ((at.mac["/conversation"] = () => answered(one)), more.set?.(at)) });

  it.each(talks.flatMap(([name, one]) => [[name, PHONE, one] as const, [name, MAC, one] as const]))("is drawn whole, and what is asked can be done first: %s, %i", async (_name, width, one) => {
    await showIt(one, { width });
    expect(screen.getAllByText(one.says).length).toBeGreaterThan(0);
    expect(screen.getByRole("heading", { level: 2, name: one.title })).toBeTruthy();
    for (const { text, by } of one.turns) if (by !== "agent") expect(within(said()).getAllByText(text).length).toBeGreaterThan(0);
    const { asks, answer, may, tone } = one;
    // What is asked is said by the first line, and the first thing to tap after it is what it asks for.
    const first = firstAfter(one.says);
    if (answer !== null) expect(first?.textContent).toBe(answer.action.words);
    else if (asks !== null && may.answer) expect(first?.closest("[role=group]")?.getAttribute("aria-label")).toBe(asks.says);
    else if (tone === "warn" && may.write) expect(first).toBe(field());
    if (asks !== null) expect(within(screen.getByRole("group", { name: asks.says })).queryAllByRole("button").length > 0).toBe(may.answer);
    expect(screen.queryByRole("textbox", { name: "Message the agent" }) !== null).toBe(may.write && !(asks !== null && may.answer));
    if (may.why_not !== null) expect(seen(may.why_not)).toHaveLength(1);
    expect(isShown("Stop what the agent does now")).toBe(may.stop);
    // Where nothing can be read, nobody says that nothing was said.
    expect(screen.queryByText("Nothing was said yet.")).toBeNull();
    expect(document.querySelectorAll("[tabindex]:not([tabindex='-1'], [tabindex='0'])")).toHaveLength(0);
  });
  it.each(talks)("says in its rows what it asks for while they are folded, and keeps the way to it: %s", async (_name, one) => {
    await showIt(one);
    if (one.turns.length === 0) return;
    await read(1000);
    const [head, foot] = [button(new RegExp(`${one.short} Open the top of the page$`)), button(FOOT_ROW)];
    expect(head.textContent).toContain(one.title);
    // The colour is the line's own, folded as open.
    for (const said of [within(head).getByText(one.short), screen.getAllByText(one.says)[0]!]) expect([/_(warn|bad)_/.exec(said.className)?.[1] ?? "plain", one.says]).toEqual([one.tone, one.says]);
    if (one.asks !== null) expect(foot.textContent).toContain(one.asks.short);
    else if (one.may.why_not !== null) expect(foot.textContent).toContain(one.may.why_not);
    if (one.answer !== null) expect(isShown(one.answer.action.words)).toBe(true);
  });
  it.each(states)("of a sending is said under it, with what can still be done: %s", async (_name, one) => {
    const until = one.until === null ? null : NOW + 4;
    const { at } = await show(one.kind === "interrupt" ? BUSY : {});
    if (one.kind === "interrupt") {
      at.mac["/conversation/stop"] = () => answered({ ...one, until });
      await tap("Stop what the agent does now");
    } else {
      await type("Go on");
      at.mac["/conversation/send"] = () => answered({ ...one, text: "Go on", until });
      await tap("Send");
    }
    const inside = within(said());
    expect(inside.getByText(one.kind === "interrupt" ? "Stop" : "Go on")).toBeTruthy();
    expect(inside.getByText(until === null ? one.says : `${one.says} in 4 seconds`)).toBeTruthy();
    expect(inside.queryAllByRole("button").filter((each) => each.closest("details") === null).map((each) => each.textContent)).toEqual(one.back !== null ? [one.back] : one.again ? ["Send it again"] : []);
  });
  it.each(sheets)("of a choice is on its sheet word for word: %s", async (number, asked) => {
    const one = recorded.conversations.permission as unknown as Conversation;
    const { at } = await showIt(one, { set: (mac) => (mac.mac["/conversation/choice"] = () => answered({ ...asked, expires: NOW + 120 })) });
    await press(button(new RegExp(`^${one.asks!.choices[Number(number) - 1]!.says}$`)));
    const sheet = within(screen.getByRole("dialog", { name: asked.title }));
    for (const text of [asked.says, asked.kept]) if (text !== null) expect(sheet.getByText(text)).toBeTruthy();
    for (const line of [asked.line, asked.adds]) if (line !== null) expect(sheet.getByText(exact(line))).toBeTruthy();
    expect(sheet.getAllByRole("button").map((each) => each.textContent).filter((words) => words !== "")).toEqual([asked.run, "Go back"]);
    expect(at.sent).toEqual([]);
  });
});
