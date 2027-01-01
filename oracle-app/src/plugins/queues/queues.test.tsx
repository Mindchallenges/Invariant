import { act, cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import queues from ".";
import type { Action, Line } from "./entities/contract";
import { BILLING, WEBSITE, at, card, end, good, keyOf, line, lines, project, refused, run, sheet, space, stop, stops } from "./tests/a-line";

const LINES = at("lines");
const PROJECT = at("line", { project: BILLING });
const STOP = at("stop", { key: keyOf("Q5") });
const moreOf = (side: string, from: string) => at("stops", { project: BILLING, side, from: keyOf(from) });

/** A line's items as a browser would lay them out: each 124 px wide, a split 276. */
const WIDTHS = { item: 124, split: 276, box: 390 };
let scrolled: { left?: number; behavior?: string }[] = [];
let calm = false;

const isLine = (element: Element) => element.matches("ol[aria-label$='line']");
const itemsOf = (element: Element) => [...element.children] as HTMLElement[];
const wide = (item: Element) => (item.querySelector("ol") === null ? WIDTHS.item : WIDTHS.split);

beforeEach(() => {
  scrolled = [];
  calm = false;
  WIDTHS.box = 390;
  const proto = HTMLElement.prototype;
  vi.spyOn(proto, "offsetWidth", "get").mockImplementation(function width(this: HTMLElement) {
    return this.tagName === "LI" ? wide(this) : 0;
  });
  vi.spyOn(proto, "offsetLeft", "get").mockImplementation(function left(this: HTMLElement) {
    const before = this.parentElement === null ? [] : itemsOf(this.parentElement);
    return before.slice(0, before.indexOf(this)).reduce((sum, one) => sum + wide(one), 0);
  });
  vi.spyOn(Element.prototype, "clientWidth", "get").mockImplementation(() => WIDTHS.box);
  vi.spyOn(Element.prototype, "scrollWidth", "get").mockImplementation(function whole(this: Element) {
    return isLine(this) ? itemsOf(this).reduce((sum, one) => sum + wide(one), 0) : 0;
  });
  proto.scrollTo = vi.fn(function scrollTo(this: HTMLElement, to: { left?: number; behavior?: string }) {
    scrolled.push(to);
    this.scrollLeft = to.left ?? 0;
  }) as never;
  vi.stubGlobal("matchMedia", () => ({ matches: calm }));
  vi.stubGlobal("scrollBy", vi.fn());
});

afterEach(() => {
  vi.restoreAllMocks();
  vi.unstubAllGlobals();
});

/** The first screen over a Mac whose answers a test can change. */
async function front(first = lines(), more: Record<string, unknown> = {}, query: Record<string, string> = {}, screens = ["", "project"]) {
  const recorded: Record<string, never> = { [LINES]: good(first), ...more } as never;
  const host = { ...aHost(recorded), installed: { screens, documentBlocks: [], projectSheets: [] } };
  await showScreen(queues, "", { host, query });
  return {
    host,
    answer: async (what: string, next: unknown) => {
      recorded[what] = next as never;
      await act(() => host.clock.pass(5000));
    },
  };
}

const box = (name = "Billing") => screen.getByRole("list", { name: `${name}’s line` });
const cells = () => within(box()).getAllByRole("button");
const named = (element: Element | null | undefined) => element?.getAttribute("aria-label");
const scrollTo = (left: number) => {
  box().scrollLeft = left;
  fireEvent.scroll(box());
};
const tap = async (name: string | RegExp) => {
  fireEvent.click(screen.getByRole("button", { name }));
  await act(settled);
};

const long = (more: Partial<Line> = {}) =>
  line({ past: run(20, 27), now: [stop("Q28", "running")], next: run(29, 36, "ready"), earlier: end(19, "earlier", "Q20"), later: end(24, "more", "Q36"), ...more });

it("says since when a card waits, as the stops do", async () => {
  const noon = new Date(2026, 11, 16, 12).getTime() / 1000;
  const ago = (hours: number) => ({ since: noon - hours * 3600 });
  const host = aHost({ [LINES]: good(lines({ waits: [card("A", ago(3)), card("B", ago(24)), card("C", ago(96)), card("D", ago(24 * 365)), card("E")] })) } as never);
  vi.spyOn(host.clock, "now").mockReturnValue(noon * 1000);
  await showScreen(queues, "", { host: { ...host, installed: { screens: ["", "project"], documentBlocks: [], projectSheets: [] } } });
  const calls = within(screen.getByRole("region", { name: "Your calls" })).getAllByRole("listitem");
  expect(calls.map((one) => /Since .*?(?=Choose)/.exec(one.textContent ?? "")?.[0])).toEqual([
    "Since this morning", "Since yesterday", "Since 12 Dec", "Since 16 Dec 2025", undefined,
  ]);
});

describe("the name of the browser's tab", () => {
  beforeEach(() => {
    document.title = "Lines · Oracle";
  });
  const asked = (...ids: string[]) => lines({ waits: ids.map((id) => card(id)) });
  it("counts what calls, each that a fold holds too, and is plain once nothing does", async () => {
    const { answer } = await front(lines({ waits: [card("A"), card("B", { holds: [card("C"), card("D")] })] }));
    expect(document.title).toBe("(3) Lines · Oracle");
    await answer(LINES, good(asked("A")));
    expect(document.title).toBe("(1) Lines · Oracle");
    await answer(LINES, good(lines()));
    expect(document.title).toBe("Lines · Oracle");
  });
  it("is plain while it is not known what calls", async () => {
    await showScreen(queues, "", { host: aHost({ [LINES]: refused("It cannot be read now.", 503) } as never) });
    expect(document.title).toBe("Lines · Oracle");
  });
  it("is counted again where the frame has put the plain one back meanwhile", async () => {
    const { host } = await front(asked("A"));
    document.title = "Lines · Oracle";
    await act(() => host.clock.pass(5000));
    expect(document.title).toBe("(1) Lines · Oracle");
  });
  it("is plain again when the lines are left, and another screen's own stays", async () => {
    await front(asked("A"));
    cleanup();
    expect(document.title).toBe("Lines · Oracle");
    await front(asked("A"));
    document.title = "Settings · Oracle";
    cleanup();
    expect(document.title).toBe("Settings · Oracle");
  });
});

describe("the first screen", () => {
  it("has a tab of its own, and one project and the budget are on it too", () => {
    expect(queues.tabs).toEqual([{ title: "Lines", screen: "" }]);
    expect(queues.screens.map(({ path, tab }) => [path, tab])).toEqual([["", undefined], ["project", ""], ["suggestions", ""], ["budget", ""]]);
  });
  it("says that nothing is asked, and draws a line for each project", async () => {
    await front(lines({ lines: [line(), line({ project: WEBSITE, name: "Website", tint: 1, says: "Your call", tone: "warn" })] }));
    expect(screen.getByText("No calls for you.")).toBeTruthy();
    expect(screen.queryByRole("region", { name: "Your calls" })).toBeNull();
    expect(screen.getAllByRole("heading", { level: 2 }).map((one) => one.textContent)).toEqual(["Billing", "Website"]);
    const region = within(screen.getByRole("region", { name: "Billing" }));
    expect(region.getByRole("link", { name: "Billing" }).getAttribute("href")).toBe("/project?project=%2Fwork%2Fbilling");
    expect(region.getByText("2 to do, 3 finished")).toBeTruthy();
    expect(region.getAllByRole("listitem")).toHaveLength(6);
  });
  it("names each stop by its project, its title and how it stands, and marks the current step", async () => {
    await front();
    const running = screen.getByRole("button", { name: "Billing: Task Q4, running" });
    expect(running.getAttribute("aria-current")).toBe("step");
    expect(screen.getByRole("button", { name: "Billing: Task Q3, finished" }).getAttribute("aria-current")).toBeNull();
  });
  it("draws every kind of stop", async () => {
    const kinds = ["finished", "failed", "asks", "reopening", "stuck", "running", "quiet", "never", "held", "waits", "offer", "ready"] as const;
    await front(lines({ lines: [line({ past: [], now: [], next: kinds.map((kind, n) => stop(`Q${n}`, kind)) })] }));
    expect(cells().map(named)).toEqual(kinds.map((kind, n) => `Billing: Task Q${n}, ${kind}`));
    expect(within(box()).getByText("?")).toBeTruthy();
  });
  it("says why a project cannot be read, and that a line has nothing on it", async () => {
    await front(lines({ lines: [
      line({ unread: "It cannot be read on the Mac now.", past: [], now: [], next: [], says: "Cannot be read", tone: "bad", totals: "" }),
      line({ project: WEBSITE, name: "Website", past: [], now: [], next: [], says: "Nothing to do", rests: true }),
    ] }));
    expect(screen.getByText("It cannot be read on the Mac now.")).toBeTruthy();
    expect(screen.getByText("No task stands on this line yet.")).toBeTruthy();
    expect(screen.queryByRole("button", { name: /^Now/ })).toBeNull();
  });
  it("says so where no project is registered", async () => {
    await front(lines({ lines: [] }));
    expect(screen.getByText(/^No project is registered on this Mac yet\./)).toBeTruthy();
  });
  it("folds the projects with nothing to do, and opens them in place", async () => {
    const resting = ["a", "b", "c", "d"].map((name) => line({ project: name, name, rests: true, now: [], next: [] }));
    await front(lines({ lines: [resting[0] as Line, line(), ...resting.slice(1)], resting: "4 projects have nothing to do" }));
    const names = () => screen.getAllByRole("heading", { level: 2 }).map((one) => one.textContent);
    expect(names()).toEqual(["Billing"]);
    const fold = screen.getByRole("button", { name: "4 projects have nothing to do" });
    expect(fold.getAttribute("aria-expanded")).toBe("false");
    fireEvent.click(fold);
    expect(names()).toEqual(["Billing", "a", "b", "c", "d"]);
    fireEvent.click(fold);
    expect(names()).toEqual(["Billing"]);
  });
  it("leads from a count to what it counts, where there is something", async () => {
    await front(lines({ counts: [
      { id: "landings", says: "4 landings", under: null, opens: { kind: "today", to: "reviews", query: {} } },
      { id: "budget", says: "15 % used", under: null, opens: null },
      { id: "books", says: "3 pages", under: null, opens: { kind: "screen", to: "documents", query: {} } },
      { id: "gone", says: "2 rules", under: null, opens: { kind: "screen", to: "rules", query: {} } },
      { id: "one", says: "1 stop", under: null, opens: { kind: "stop", to: keyOf("Q5"), query: {} } },
    ] }), { [STOP]: good(sheet()) }, {}, ["", "documents"]);
    expect(screen.getByRole("link", { name: "4 landings" }).getAttribute("href")).toBe("/old?open=reviews");
    expect(screen.getByRole("link", { name: "3 pages" }).getAttribute("href")).toBe("/documents");
    for (const plain of ["15 % used", "2 rules"]) expect(screen.getByText(plain).tagName).toBe("SPAN");
    await tap("1 stop");
    expect(screen.getByRole("dialog", { name: "Task Q5" })).toBeTruthy();
  });
  it("says how much is free in a row of its own, first and under the lines, which leads to its limit", async () => {
    await front(lines({ counts: [space(), { id: "budget", says: "15 % used", under: null, opens: null }] }), {}, {}, ["", "settings"]);
    const row = screen.getByRole("link", { name: "137 GB free on the Mac You are told under 100 GB." });
    expect(row.getAttribute("href")).toBe("/settings?key=storage.warn_below");
    expect(within(row).getByText("You are told under 100 GB.")).toBeTruthy();
    expect(row.querySelector("svg")).not.toBeNull();
    const follows = (one: Element, other: Element) => one.compareDocumentPosition(other) === Node.DOCUMENT_POSITION_FOLLOWING;
    expect(follows(screen.getByRole("region", { name: "Billing" }), row)).toBe(true);
    expect(follows(row, screen.getByText("15 % used"))).toBe(true);
    // The others stand in a list of their own, as they did.
    expect(row.closest("ul")).not.toBe(screen.getByText("15 % used").closest("ul"));
    // It asks for nothing.
    expect(screen.getByText("No calls for you.")).toBeTruthy();
    expect(document.title).not.toContain("(");
  });
  it("says it among the other counts while nothing stands under it", async () => {
    await front(lines({ counts: [space({ says: "The space on the Mac cannot be read now", under: null })] }), {}, {}, ["", "settings"]);
    const link = screen.getByRole("link", { name: "The space on the Mac cannot be read now" });
    expect(link.querySelector("svg")).toBeNull();
    expect(screen.queryByText("null")).toBeNull();
  });
  it("shows no way where the app has no screen for it", async () => {
    await front(lines({ counts: [space()] }));
    expect(screen.queryByRole("link", { name: /GB free/ })).toBeNull();
    const row = screen.getByText("137 GB free on the Mac").closest("li");
    expect(row?.textContent).toBe("137 GB free on the Mac You are told under 100 GB.");
    expect(row?.querySelector("svg")).toBeNull();
  });
  it("keeps the lines when the Mac does not answer, and says how old they are", async () => {
    const { answer } = await front();
    await answer(LINES, { ok: false, problem: { kind: "unreached" } });
    expect(screen.getByText("The Mac did not answer. Trying again.")).toBeTruthy();
    expect(screen.getByText(/^Live, updated \d+ s ago$/)).toBeTruthy();
    expect(cells()).toHaveLength(6);
  });
  it("says what it does before the first answer, and why there is none", async () => {
    const host = aHost();
    vi.spyOn(host.reader, "read").mockReturnValue(new Promise(() => undefined));
    await showScreen(queues, "", { host });
    expect(screen.getByRole("status").textContent).toBe("Reading the lines.");
  });
});

describe("the user's calls", () => {
  const answerIt: Action = { id: "question", words: "Answer", confirm: null, opens: { kind: "screen", to: "question", query: { id: "7" } }, note: null };
  const calls = [
    card("a", { says: "Billing asks: which one?", still: "Nothing else starts until then.", action: answerIt }),
    card("b"),
    card("c", { action: null, where: "On the Mac, look at the line.", name: null, says: "The budget cannot be read." }),
    card("fold", { says: "2 more", action: null, holds: [card("d"), card("e")] }),
  ];
  it("stand in the engine's order, each with its button or where to act", async () => {
    const { host } = await front(lines({ nothing: null, waits: calls }), {}, {}, ["", "question"]);
    const list = within(screen.getByRole("region", { name: "Your calls" }));
    expect(list.getAllByRole("listitem").map((one) => one.textContent)).toEqual([
      "Billing asks: which one? Nothing else starts until then.Answer",
      "Billing: b is cut off.Choose what to do",
      "The budget cannot be read.On the Mac, look at the line.",
      "2 more",
    ]);
    fireEvent.click(list.getByRole("button", { name: "Answer" }));
    expect(host.navigation.go).toHaveBeenCalledWith("question", { id: "7" });
  });
  it("say that the Mac runs short, what waits, and what to do in the place of a button", async () => {
    const room = "Make room on the Mac: delete what you no longer need there.";
    const still = "No new task starts by itself until 50 GB are free again. What is under way goes on.";
    const short = card("space", { kind: "space", project: null, name: null, tint: null, says: "Only 44 GB are free on the Mac.", still, action: null, where: room });
    await front(lines({ nothing: null, waits: [short, card("b")] }));
    const [first] = within(screen.getByRole("region", { name: "Your calls" })).getAllByRole("listitem");
    expect(first?.textContent).toBe(`Only 44 GB are free on the Mac. ${still}${room}`);
    expect(first?.querySelector("strong")?.textContent).toBe("Only 44 GB are free on the Mac.");
    expect(first?.querySelector("button, a")).toBeNull();
    expect(document.title).toContain("(2)");
  });
  it("open their fold in place, and keep it open when they are read again", async () => {
    const { answer } = await front(lines({ nothing: null, waits: calls }));
    await tap("2 more");
    expect(screen.getByText(/d is cut off/)).toBeTruthy();
    await answer(LINES, good(lines({ nothing: null, waits: [...calls] })));
    expect(screen.getByText(/e is cut off/)).toBeTruthy();
    await tap("2 more");
    expect(screen.queryByText(/d is cut off/)).toBeNull();
  });
  it("say where to act when this app has no screen for the answer", async () => {
    await front(lines({ nothing: null, waits: [calls[0] as never] }));
    expect(screen.queryByRole("button", { name: "Answer" })).toBeNull();
    expect(screen.getByText("Look at it on the Mac.")).toBeTruthy();
  });
  it("open the stop to choose on", async () => {
    await front(lines({ nothing: null, waits: [card("b")] }), { [STOP]: good(sheet({ stands: "Cut off." })) });
    await tap("Choose what to do");
    expect(within(screen.getByRole("dialog")).getByText("Cut off.")).toBeTruthy();
    expect(location.search).toBe(`?${new URLSearchParams({ stop: keyOf("Q5") }).toString()}`);
  });
});

describe("a line that scrolls", () => {
  const AT_NOW = 8 * 124;
  it("opens at now with the last finished stop before it, and stays there", async () => {
    const { answer } = await front(lines({ lines: [long()] }));
    expect(box().scrollLeft).toBe(AT_NOW);
    await answer(LINES, good(lines({ lines: [long({ past: run(19, 27), earlier: null })] })));
    expect(box().scrollLeft).toBe(AT_NOW);
    WIDTHS.box = 1280;
    fireEvent(window, new Event("resize"));
    expect(box().scrollLeft).toBe(6 * 124);
  });
  it("stays at the stop its reader sees, whatever comes in before it", async () => {
    const { answer } = await front(lines({ lines: [long()] }));
    scrollTo(5 * 124 + 30);
    // One has ended: it stands before now, and the first of the eight is not drawn any more.
    await answer(LINES, good(lines({ lines: [long({ past: run(21, 28), now: [stop("Q29", "running")], earlier: end(20, "earlier", "Q21") })] })));
    expect(box().scrollLeft).toBe(4 * 124 + 30);
    // All it had seen is gone: it stands at the nearest that is left.
    await answer(LINES, good(lines({ lines: [long({ past: run(26, 28), earlier: null, now: [stop("Q29", "running")] })] })));
    expect(box().scrollLeft).toBe(30);
  });
  it("asks for more near an end, and nothing moves when it comes", async () => {
    await front(lines({ lines: [long()] }), { [moreOf("past", "Q20")]: good(stops(run(1, 19))) });
    fireEvent.scroll(box());
    scrollTo(3 * 124);
    expect(named(cells()[0])).toBe("Billing: 19 earlier, one moment");
    await act(settled);
    expect(cells()).toHaveLength(37);
    // Nineteen came in and the count went.
    expect(box().scrollLeft).toBe((3 + 18) * 124);
    expect(screen.getByText("19 earlier tasks added")).toBeTruthy();
  });
  it("says at the end that it could not be read, and a tap asks again", async () => {
    const { host } = await front(lines({ lines: [long()] }));
    await tap(/24 more, show more/);
    expect(screen.getByRole("button", { name: "Billing: 24 more, not read, try again" })).toBeTruthy();
    const read = vi.spyOn(host.reader, "read").mockResolvedValue(good(stops(run(37, 37, "ready"))) as never);
    await tap(/24 more/);
    expect(read).toHaveBeenCalledTimes(1);
    expect(screen.getByText("1 later task added")).toBeTruthy();
    expect(named(cells().at(-1))).toBe("Billing: Task Q37, ready");
  });
  it("goes back to now, at once where less motion is asked for", async () => {
    const { answer } = await front(lines({ lines: [long()] }));
    scrollTo(5 * 124);
    fireEvent.click(screen.getByRole("button", { name: "Now, on Billing’s line" }));
    expect(scrolled).toEqual([{ left: AT_NOW, behavior: "smooth" }]);
    fireEvent.scroll(box());
    calm = true;
    fireEvent.pointerDown(box());
    scrollTo(5 * 124);
    fireEvent.click(screen.getByRole("button", { name: "Now, on Billing’s line" }));
    expect(scrolled[1]?.behavior).toBe("auto");
    await answer(LINES, good(lines({ lines: [long({ says: "Paused" })] })));
    expect(box().scrollLeft).toBe(AT_NOW);
  });
  it("is not held halfway where it is on its way to now", async () => {
    const { answer } = await front(lines({ lines: [long()] }));
    scrollTo(3 * 124);
    fireEvent.click(screen.getByRole("button", { name: /^Now/ }));
    scrollTo(5 * 124);
    await answer(LINES, good(lines({ lines: [long({ says: "Paused" })] })));
    expect(box().scrollLeft).toBe(AT_NOW);
  });
  it("is where its reader left it when they come back to the screen", async () => {
    const recorded = { [LINES]: good(lines({ lines: [long()] })) };
    const host = aHost(recorded);
    const { unmount } = await showScreen(queues, "", { host });
    scrollTo(5 * 124 + 10);
    unmount();
    await showScreen(queues, "", { host });
    expect(box().scrollLeft).toBe(5 * 124 + 10);
  });
});

describe("a line that splits", () => {
  const split = (n: number, more: Partial<Line> = {}) =>
    long({ now: Array.from({ length: n }, (_none, at) => stop(`T${at}`, at === 1 ? "asks" : "running")), ...more });
  it("has a track for each task under way, and opens there", async () => {
    await front(lines({ lines: [split(3)] }));
    const tracks = screen.getByRole("list", { name: "3 tasks at once" });
    expect(within(tracks).getAllByRole("button").map(named)).toEqual(["Billing: Task T0, running", "Billing: Task T1, asks", "Billing: Task T2, running"]);
    expect(box().scrollLeft).toBe(8 * 124);
    // It leaves the rail and joins it again.
    expect(box().querySelectorAll("svg path")).toHaveLength(6);
  });
  it("joins nothing where nothing comes after it", async () => {
    await front(lines({ lines: [split(2, { next: [], later: null })] }));
    expect(box().querySelectorAll("svg path")).toHaveLength(2);
  });
  it("splits from nothing where nothing stands before it", async () => {
    await front(lines({ lines: [split(2, { past: [], earlier: null, next: [], later: null })] }));
    expect(box().querySelectorAll("svg path")).toHaveLength(0);
  });
  it("goes up and down by its tracks, and past them", async () => {
    await front(lines({ lines: [split(3)] }));
    const press = (key: string) => fireEvent.keyDown(document.activeElement as Element, { key });
    act(() => screen.getByRole("button", { name: /Task T0/ }).focus());
    press("ArrowDown");
    expect(named(document.activeElement)).toMatch(/Task T1/);
    press("ArrowRight");
    expect(named(document.activeElement)).toMatch(/Task Q29/);
    press("ArrowLeft");
    press("ArrowLeft");
    expect(named(document.activeElement)).toMatch(/Task Q27/);
  });
  it("gives the keyboard on when a task leaves its track", async () => {
    const { answer } = await front(lines({ lines: [split(2)] }));
    act(() => screen.getByRole("button", { name: /Task T0/ }).focus());
    await answer(LINES, good(lines({ lines: [long({ past: [...run(21, 27), stop("T0")], now: [stop("T1", "running")], earlier: end(20, "earlier", "Q21") })] })));
    expect(named(document.activeElement)).toBe("Billing: Task T0, finished");
  });
});

describe("the keyboard", () => {
  const press = (key: string, more: object = {}) => fireEvent.keyDown(document.activeElement as Element, { key, ...more });
  it("stops at a line once, at now, and goes on by the arrows", async () => {
    await front();
    expect(cells().filter((one) => one.tabIndex === 0).map(named)).toEqual(["Billing: Task Q4, running"]);
    act(() => cells()[3]?.focus());
    press("ArrowRight");
    expect(named(document.activeElement)).toBe("Billing: Task Q5, ready");
    expect(cells().filter((one) => one.tabIndex === 0)).toEqual([document.activeElement]);
    press("End");
    press("ArrowRight");
    expect(named(document.activeElement)).toBe("Billing: Task Q6, waits");
    press("Home");
    expect(named(document.activeElement)).toBe("Billing: Task Q1, finished");
    press("End", { metaKey: true });
    press("x");
    expect(named(document.activeElement)).toBe("Billing: Task Q1, finished");
  });
  it("goes on to what came in when a count was pressed", async () => {
    await front(lines({ lines: [long()] }), {
      [moreOf("past", "Q20")]: good(stops(run(5, 19), end(4, "earlier", "Q5"))),
      [moreOf("next", "Q36")]: good(stops(run(37, 40, "ready"))),
    });
    act(() => cells()[0]?.focus());
    await tap(/19 earlier/);
    expect(named(document.activeElement)).toBe("Billing: Task Q19, finished");
    act(() => cells().at(-1)?.focus());
    await tap(/24 more/);
    expect(named(document.activeElement)).toBe("Billing: Task Q37, ready");
  });
  it("stays with a stop through a new answer, and with the nearest when it is gone", async () => {
    const { answer } = await front();
    act(() => cells()[4]?.focus());
    await answer(LINES, good(lines({ lines: [line({ says: "Paused" })] })));
    expect(named(document.activeElement)).toBe("Billing: Task Q5, ready");
    await answer(LINES, good(lines({ lines: [line({ next: [stop("Q6", "ready")] })] })));
    expect(named(document.activeElement)).toBe("Billing: Task Q6, ready");
  });
  it("is left alone when it is somewhere else", async () => {
    const { answer } = await front();
    act(() => cells()[4]?.focus());
    act(() => screen.getByRole("link", { name: "Billing" }).focus());
    await answer(LINES, good(lines({ lines: [line({ next: [] })] })));
    expect(document.activeElement).toBe(screen.getByRole("link", { name: "Billing" }));
  });
});

describe("a stop's sheet", () => {
  const act1 = (id: string, words: string, more: Partial<Action> = {}): Action => ({ id, words, confirm: `do:${id}`, opens: null, note: null, ...more });
  const full = sheet({
    actions: [
      act1("first", "Make it next"),
      act1("talk", "Open the conversation", { confirm: null, opens: { kind: "today", to: "conversation", query: { key: "a b" } } }),
      act1("move_up", "Move it up"),
      act1("move_down", "Move it down"),
      act1("done", "It is done already", { note: "reason" }),
      act1("design", "Read its design", { confirm: null, opens: { kind: "screen", to: "page", query: {} } }),
    ],
    facts: [{ name: "Runs on", value: "large" }],
    technical: [{ name: "Queue entry", value: "Q5" }],
  });
  const confirm = (key: string, note?: string) => at("confirm", { key, ...(note === undefined ? {} : { note }) });
  const asked = { key: "do:first", title: "Make it next?", sentence: "It goes first.", place: "", ends: [], run: "Make it next", refused: null, nonce: "n", expires: null, technical: [] };

  it("says how it stands and what may be done, the first as the main button", async () => {
    await front(lines(), { [STOP]: good(full) });
    await tap(/Task Q5/);
    const dialog = within(screen.getByRole("dialog", { name: "Task Q5" }));
    expect(dialog.getByText("Billing")).toBeTruthy();
    expect(dialog.getByText("Next to depart.")).toBeTruthy();
    expect(dialog.getByText("Nothing holds it. It starts when its turn comes.")).toBeTruthy();
    expect(dialog.getAllByRole("button").map((one) => one.textContent)).toEqual(["", "Make it next", "Move it up", "Move it down", "It is done already"]);
    expect(dialog.getByRole("link", { name: "Open the conversation" }).getAttribute("href")).toBe("/old?open=conversation&key=a+b");
    // The two ways of moving it stand beside each other, and nothing leads to a screen that is not there.
    expect(dialog.getByRole("button", { name: "Move it up" }).parentElement).toBe(dialog.getByRole("button", { name: "Move it down" }).parentElement);
    expect(dialog.queryByText("Read its design")).toBeNull();
    expect(dialog.getByText("Runs on large")).toBeTruthy();
    expect(dialog.getByText("Technical details")).toBeTruthy();
  });
  it("gives way to the task's own screen where it has a conversation", async () => {
    const talks = lines({ lines: [line({ now: [stop("Q4", "running", { opens: "task" })] })] });
    const { host } = await front(talks, {}, {}, ["", "project", "task"]);
    await tap(/Task Q4/);
    expect(host.navigation.go).toHaveBeenCalledWith("task", { key: keyOf("Q4") });
    expect(screen.queryByRole("dialog")).toBeNull();
    await tap(/Task Q5/);
    expect(screen.getByRole("dialog", { name: "Task Q5" })).toBeTruthy();
  });
  it("is what every stop opens where the app was built without a task's screen", async () => {
    await front(lines({ lines: [line({ now: [stop("Q4", "running", { opens: "task" })] })] }), { [at("stop", { key: keyOf("Q4") })]: good(sheet({ opens: "task", actions: [act1("first", "Pause it")] })) });
    await tap(/Task Q4/);
    const dialog = within(screen.getByRole("dialog"));
    expect(dialog.getByRole("button", { name: "Pause it" })).toBeTruthy();
    expect(dialog.queryByRole("button", { name: "Open the task" })).toBeNull();
  });
  it("offers the task's screen, as its main button, once it has a conversation", async () => {
    const { host, answer } = await front(lines(), { [STOP]: good(full) }, {}, ["", "project", "task"]);
    await tap(/Task Q5/);
    const lookOf = (name: string) => screen.getByRole("button", { name }).className;
    const main = lookOf("Make it next");
    await answer(STOP, good({ ...full, opens: "task" }));
    expect(lookOf("Open the task")).toBe(main);
    expect(lookOf("Make it next")).not.toBe(main);
    await tap("Open the task");
    expect(host.navigation.go).toHaveBeenCalledWith("task", { key: keyOf("Q5") });
  });
  it("names the stop before it is read, and closes by going back", async () => {
    await front(lines(), {});
    fireEvent.click(screen.getByRole("button", { name: /Task Q5/ }));
    expect(screen.getByRole("dialog", { name: "Task Q5" })).toBeTruthy();
    expect(within(screen.getByRole("dialog")).getByRole("status").textContent).toBe("Reading it.");
    await act(settled);
    expect(within(screen.getByRole("dialog")).getByRole("status").textContent).toBe("The Mac did not answer. Trying again.");
    const back = vi.spyOn(window.history, "back");
    fireEvent.click(screen.getByRole("button", { name: "Close" }));
    expect(back).toHaveBeenCalled();
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
  });
  it("opens from an address, and closes without leaving the page", async () => {
    await front(lines({ lines: [] }), { [STOP]: good(sheet()) }, { stop: keyOf("Q5") });
    fireEvent.click(within(screen.getByRole("dialog")).getByRole("button", { name: "Close" }));
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(location.search).toBe("");
  });
  it("goes with a stop that becomes another kind, and says when it is gone", async () => {
    const { answer } = await front(lines(), { [STOP]: good(full) });
    await tap(/Task Q5/);
    await answer(STOP, good(sheet({ kind: "running", stands: "Under way.", actions: [] })));
    const dialog = within(screen.getByRole("dialog"));
    expect(dialog.getByText("Under way.")).toBeTruthy();
    expect(dialog.queryByRole("button", { name: "Make it next" })).toBeNull();
    await answer(STOP, refused("This task is not on the line any more."));
    expect(dialog.getByRole("status").textContent).toBe("This task is not on the line any more.");
    expect(dialog.queryByText("Under way.")).toBeNull();
    expect(screen.getByRole("dialog", { name: "Task Q5" })).toBeTruthy();
  });
  it("keeps what it said while the Mac does not answer", async () => {
    const { answer } = await front(lines(), { [STOP]: good(full) });
    await tap(/Task Q5/);
    await answer(STOP, { ok: false, problem: { kind: "unreached" } });
    expect(within(screen.getByRole("dialog")).getByText("Next to depart.")).toBeTruthy();
  });
  it("asks before it does anything, and looks again at once when it is done", async () => {
    const job = { id: "j", state: "done", ok: true, headline: "Done", line: "It is next now.", why: null, output: "" };
    const { host } = await front(lines(), { [STOP]: good(full), [confirm("do:first")]: good(asked), "POST /api/v1/act": good(job) });
    await tap(/Task Q5/);
    await tap("Make it next");
    expect(host.actions.state()).toMatchObject({ step: "asked" });
    const read = vi.spyOn(host.reader, "read");
    await act(() => host.actions.run());
    expect(host.sent).toEqual([{ address: "/api/v1/act", body: { key: "do:first", nonce: "n" } }]);
    expect(read.mock.calls.map(([route]) => route.path).sort()).toEqual(["/api/v1/lines", "/api/v1/stop"]);
    // The engine lets go of what it had read as an action ends, so one look is enough.
    read.mockClear();
    act(() => host.actions.dismiss());
    await act(() => host.clock.pass(2500));
    expect(read).not.toHaveBeenCalled();
  });
  it("asks for a sentence first where the engine wants one", async () => {
    const { host } = await front(lines(), { [STOP]: good(full) });
    const ask = vi.spyOn(host.actions, "ask");
    await tap(/Task Q5/);
    await tap("It is done already");
    const field = screen.getByLabelText("Why is it done?") as HTMLInputElement;
    expect(document.activeElement).toBe(field);
    expect((screen.getByRole("button", { name: "Go on" }) as HTMLButtonElement).disabled).toBe(true);
    fireEvent.change(field, { target: { value: "  " } });
    fireEvent.submit(field);
    expect(ask).not.toHaveBeenCalled();
    fireEvent.change(field, { target: { value: " It is in. " } });
    expect(host.busy.held()).toBe(true);
    fireEvent.submit(field);
    expect(ask).toHaveBeenCalledWith("do:done", "It is in.");
  });
  it("asks in general words for a sentence it has no name for", async () => {
    await front(lines(), { [STOP]: good(sheet({ actions: [act1("odd", "Do it", { note: "colour" })] })) });
    await tap(/Task Q5/);
    await tap("Do it");
    expect(screen.getByLabelText("Say why")).toBeTruthy();
  });
  it("takes the keyboard when the button that had it is gone", async () => {
    const { answer } = await front(lines(), { [STOP]: good(full) });
    await tap(/Task Q5/);
    act(() => screen.getByRole("button", { name: "Move it up" }).focus());
    await answer(STOP, good(sheet({ actions: [] })));
    expect(screen.getByRole("dialog").contains(document.activeElement)).toBe(true);
  });
});

describe("one project", () => {
  const one = async (first = project(), more: Record<string, unknown> = {}, screens = ["", "project", "settings"]) => {
    const recorded = { [PROJECT]: good(first), ...more } as never;
    const host = { ...aHost(recorded), installed: { screens, documentBlocks: [], projectSheets: [] } };
    await showScreen(queues, "project", { host, query: { project: BILLING } });
    return host;
  };
  const pause: Action = { id: "pause", words: "Pause", confirm: "do:pause", opens: null, note: null };

  it("says whose it is, how it stands and whether anything is asked", async () => {
    const host = await one(project({ parts: "5 of 7 parts done", actions: [pause] }));
    expect(screen.getByRole("heading", { level: 2, name: "Billing" })).toBeTruthy();
    expect(screen.getByText("Under way")).toBeTruthy();
    expect(screen.getByText("2 to do, 3 finished, 5 of 7 parts done")).toBeTruthy();
    expect(screen.getByText("No calls for you here.")).toBeTruthy();
    expect(screen.getByRole("link", { name: "All lines" }).getAttribute("href")).toBe("/");
    fireEvent.click(screen.getByRole("button", { name: "Settings" }));
    expect(host.navigation.go).toHaveBeenCalledWith("settings", { project: BILLING });
    const ask = vi.spyOn(host.actions, "ask");
    fireEvent.click(screen.getByRole("button", { name: "Pause" }));
    expect(ask).toHaveBeenCalledWith("do:pause");
    const buttons = screen.getAllByRole("button").map((one) => one.textContent);
    expect(buttons.slice(0, 3)).toEqual(["Add a task", "Pause", "Settings"]);
    for (const later of ["New conversation", "Parallel tracks"]) expect(screen.queryByText(later)).toBeNull();
  });
  it("has what is technical folded at its foot, and nothing where there is none", async () => {
    const technical = [{ name: "Paused by", value: "oracle" }, { name: "Paused at", value: "2026-12-28 09:14" }];
    await one(project({ technical }));
    const folded = screen.getByText("Technical details").closest("details")!;
    expect(folded.open).toBe(false);
    expect([...folded.querySelectorAll("dl > div")].map((each) => each.textContent)).toEqual(["Paused byoracle", "Paused at2026-12-28 09:14"]);
    expect(folded.nextElementSibling).toBeNull();
    expect(folded.parentElement?.contains(screen.getByRole("heading", { name: "Billing" }))).toBe(true);
    cleanup();
    await one(project());
    expect(screen.queryByText("Technical details")).toBeNull();
  });
  it("has it too where its line cannot be read, or nothing stands on it", async () => {
    const nothing = { past: [], now: [], next: [], totals: "" };
    await one(project({ line: line({ ...nothing, unread: "It cannot be read on the Mac now." }), technical: [{ name: "Why", value: "queue.yaml, line 3" }] }));
    expect(screen.getByText("queue.yaml, line 3").closest("details")?.nextElementSibling).toBeNull();
  });
  it("has no way to settings that are not there", async () => {
    await one(project(), {}, [""]);
    expect(screen.queryByRole("button", { name: "Settings" })).toBeNull();
  });
  it("begins shortly before now, and brings back what was before by a tap", async () => {
    await one(project({ line: long() }), { [moreOf("past", "Q20")]: good(stops(run(1, 19))) });
    expect(cells().map(named).slice(0, 5)).toEqual([
      "Billing: 24 earlier, show more", "Billing: Task Q25, finished", "Billing: Task Q26, finished", "Billing: Task Q27, finished", "Billing: Task Q28, running",
    ]);
    act(() => cells()[0]?.focus());
    await tap(/24 earlier/);
    expect(cells().map(named).slice(0, 2)).toEqual(["Billing: 19 earlier, show more", "Billing: Task Q20, finished"]);
    expect(named(document.activeElement)).toBe("Billing: Task Q24, finished");
    await tap(/19 earlier/);
    expect(named(cells()[0])).toBe("Billing: Task Q1, finished");
    expect(screen.getByText("19 earlier tasks added")).toBeTruthy();
    await tap(/24 more/);
    expect(screen.getByRole("button", { name: "Billing: 24 more, not read, try again" })).toBeTruthy();
  });
  it("goes up and down by the arrows, through several under way too", async () => {
    await one(project({ line: line({ now: [stop("T0", "running"), stop("T1", "running")] }) }));
    act(() => screen.getByRole("button", { name: /Task T0/ }).focus());
    fireEvent.keyDown(document.activeElement as Element, { key: "ArrowDown" });
    expect(named(document.activeElement)).toMatch(/Task T1/);
    fireEvent.keyDown(document.activeElement as Element, { key: "ArrowDown" });
    expect(named(document.activeElement)).toMatch(/Task Q5/);
  });
  it("has its calls above its line, and a stop's sheet keeps the project in the address", async () => {
    await one(project({ asked: "Billing asks you one thing.", waits: [card("b")] }), { [STOP]: good(sheet()) });
    await tap("Choose what to do");
    expect(screen.getByRole("dialog", { name: "Task Q5" })).toBeTruthy();
    expect(new URLSearchParams(location.search).get("project")).toBe(BILLING);
  });
  it("says why it cannot be read, and that nothing stands on it", async () => {
    const nothing = { past: [], now: [], next: [], totals: "" };
    await one(project({ line: line({ ...nothing, unread: "It cannot be read on the Mac now." }) }));
    expect(screen.getByText("It cannot be read on the Mac now.")).toBeTruthy();
    expect(screen.queryByText("No task stands on this line yet.")).toBeNull();
  });
  it("says that nothing stands on it", async () => {
    await one(project({ line: line({ past: [], now: [], next: [] }) }));
    expect(screen.getByText("No task stands on this line yet.")).toBeTruthy();
  });
  it("asks for nothing before the address names a project, and says when nobody has it", async () => {
    const host = aHost({ [PROJECT]: refused("This project is not registered on this Mac any more.") });
    const read = vi.spyOn(host.reader, "read");
    const { unmount } = await showScreen(queues, "project", { host });
    expect(read).not.toHaveBeenCalled();
    expect(screen.getByRole("link", { name: "All lines" })).toBeTruthy();
    unmount();
    await showScreen(queues, "project", { host, query: { project: BILLING } });
    expect(screen.getByText("This project is not registered on this Mac any more.")).toBeTruthy();
  });
  it("gives the keyboard on when what was done has changed its buttons", async () => {
    const recorded: Record<string, unknown> = { [PROJECT]: good(project({ actions: [pause], waits: [card("b", { action: { ...pause, id: "renew", words: "Try to reopen it" } })] })) };
    const host = { ...aHost(recorded as never), installed: { screens: ["", "project"], documentBlocks: [], projectSheets: [] } };
    await showScreen(queues, "project", { host, query: { project: BILLING } });
    act(() => screen.getByRole("button", { name: "Pause" }).focus());
    await act(() => host.actions.ask("do:pause"));
    recorded[PROJECT] = good(project({ actions: [{ ...pause, id: "resume", words: "Resume" }], waits: [card("b", { action: { ...pause, id: "renew", words: "Try to reopen it" } })] }));
    await act(() => host.clock.pass(5000));
    act(() => host.actions.dismiss());
    expect(document.activeElement).toBe(screen.getByRole("button", { name: "Resume" }));
    act(() => screen.getByRole("button", { name: "Try to reopen it" }).focus());
    await act(() => host.actions.ask("do:pause"));
    recorded[PROJECT] = good(project());
    await act(() => host.clock.pass(5000));
    expect(document.activeElement).toBe(document.body);
    act(() => host.actions.dismiss());
    expect(document.activeElement?.contains(screen.getByRole("link", { name: "All lines" }))).toBe(true);
    expect(document.activeElement).not.toBe(document.body);
  });
});

describe("a sheet of another feature on a project's screen", () => {
  const View = ({ project, onClose }: { project: string; onClose: () => void }) => (
    <div role="dialog" aria-label={`A sheet for ${project}`}>
      <button onClick={onClose}>Close it</button>
    </div>
  );
  const lent = [{ id: "a-sheet", words: "Open the sheet", View }];
  const show = async (first = project(), projectSheets: typeof lent = lent, query: Record<string, string> = {}) => {
    const recorded: Record<string, unknown> = { [PROJECT]: good(first) };
    const host = { ...aHost(recorded as never), installed: { screens: ["", "project", "settings"], documentBlocks: [], projectSheets } };
    await showScreen(queues, "project", { host, query: { project: BILLING, ...query } });
    return host;
  };
  const open = () => screen.queryByRole("dialog", { name: `A sheet for ${BILLING}` }) !== null;
  const words = () => screen.getAllByRole("button").map((one) => one.textContent);
  const asked = () => Object.fromEntries(new URLSearchParams(location.search));

  it("has its button right after the one that adds a task", async () => {
    await show();
    expect(words().slice(0, 3)).toEqual(["Add a task", "Open the sheet", "Settings"]);
    expect(open()).toBe(false);
  });
  it("has it too where the line cannot be read", async () => {
    await show(project({ line: line({ unread: "It cannot be read on the Mac now.", past: [], now: [], next: [] }) }));
    expect(words().slice(0, 2)).toEqual(["Open the sheet", "Settings"]);
    await tap("Open the sheet");
    expect(open()).toBe(true);
  });
  it("has none in an app without such a feature, whatever the address says", async () => {
    await show(project(), [], { sheet: "a-sheet" });
    expect(words().slice(0, 2)).toEqual(["Add a task", "Settings"]);
    expect(screen.queryByRole("dialog")).toBeNull();
  });
  it("stands in the address, and Back closes it and leaves the project", async () => {
    const host = await show();
    await tap("Open the sheet");
    expect(open()).toBe(true);
    expect(asked()).toEqual({ project: BILLING, sheet: "a-sheet" });
    const read = vi.spyOn(host.reader, "read");
    act(() => window.history.back());
    await waitFor(() => expect(open()).toBe(false));
    expect(read.mock.calls.map(([route]) => route.path)).toEqual(["/api/v1/line"]);
    expect(asked()).toEqual({ project: BILLING });
    expect(screen.getByRole("heading", { level: 2, name: "Billing" })).toBeTruthy();
  });
  it("opens from an address, and once closed the line is looked at anew", async () => {
    const host = await show(project(), lent, { sheet: "a-sheet" });
    const read = vi.spyOn(host.reader, "read");
    await tap("Close it");
    expect(open()).toBe(false);
    expect(asked()).toEqual({ project: BILLING });
    expect(read.mock.calls.map(([route]) => route.path)).toEqual(["/api/v1/line"]);
  });
});

describe("the page as it changes", () => {
  it("stays where it is read, and shows a new call to who is at its top", async () => {
    let tops = 100;
    vi.spyOn(Element.prototype, "getBoundingClientRect").mockImplementation(() => ({ top: tops, x: 0, y: 0, width: 0, height: 0 }) as DOMRect);
    const { answer } = await front();
    const by = vi.mocked(window.scrollBy);
    tops = 180;
    await answer(LINES, good(lines({ nothing: null, waits: [card("a")] })));
    expect(by).not.toHaveBeenCalled();
    vi.stubGlobal("scrollY", 400);
    fireEvent.scroll(window);
    tops = 260;
    await answer(LINES, good(lines()));
    expect(by).toHaveBeenCalledWith({ top: 80, behavior: "instant" });
  });
});
