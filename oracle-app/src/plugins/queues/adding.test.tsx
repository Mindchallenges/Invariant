import { act, fireEvent, screen, within } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import queues from ".";
import type { Added, Adding, AddingPlan, NewTask } from "./entities/contract";
import { at, good, line, project, refused } from "./tests/a-line";
import recorded from "./tests/adding.json";

/** What the engine really answers, written by `python -m adding_recorded`. */
const CAN = recorded.adding as unknown as Readonly<Record<keyof typeof recorded.adding, Adding>>;
const PLANS = recorded.plans as unknown as Readonly<Record<keyof typeof recorded.plans, AddingPlan>>;
const CAME = recorded.added as unknown as Readonly<Record<keyof typeof recorded.added, Added>>;
const no = (name: keyof typeof recorded.refused) => refused(recorded.refused[name].sentence, recorded.refused[name].status);

const [BILLING, WEBSITE] = CAN.usual.projects.map(({ key }) => key) as [string, string];
const PROJECT = at("line", { project: BILLING });
const ADDING = at("adding", { project: BILLING });
const THERE = at("adding", { project: WEBSITE });
const send = (path: string) => `POST /api/v1/adding/${path}`;
const [PLAN, APPLY, SIGN, DECLINE] = [send("plan"), send("apply"), send("sign"), send("decline")];
/** Where the change of a plan is looked for. */
const ofPlan = ({ turn }: AddingPlan) => at("adding/added", { turn: turn ?? "" });

const FREE = PLANS.free;
const LOCKED = PLANS.fewer_and_bigger;
const [ADDED, SIGNED] = [ofPlan(FREE), ofPlan(LOCKED)];
const DONE = CAME.at_the_end;
const OFF = DONE.off as NonNullable<Added["off"]>;
const FIRST = CAN.usual.says;
const STARTS = CAN.usual.then as string;
const CAREFUL = LOCKED.warning as string;
const UNREACHED = { ok: false, problem: { kind: "unreached" } } as const;

const WORDS = "Send the invoice again.\nIt was lost.";

interface Opened {
  readonly passkeys?: boolean;
  readonly screens?: readonly string[];
  readonly query?: Readonly<Record<string, string>>;
}

/** One project's screen over a Mac whose answers a test can change, and the sheet tapped open on it. */
async function opened(answers: Record<string, unknown> = {}, { passkeys = false, screens = ["", "project", "settings"], query = { project: BILLING } }: Opened = {}) {
  const mac: Record<string, unknown> = { [PROJECT]: good(project({ line: line({ project: BILLING }) })), [ADDING]: good(CAN.usual), [THERE]: good(CAN.another), [PLAN]: good(FREE), ...answers };
  const host = { ...aHost(mac as never), installed: { screens, documentBlocks: [], projectSheets: [] } };
  host.passkey.can = () => passkeys;
  host.passkey.assert.mockResolvedValue({ key_id: "aw", authenticator_data: "YQ", client_data_json: "Yg", signature: "cw" });
  const drawn = await showScreen(queues, "project", { host, query });
  if (query["add"] === undefined) {
    act(() => button("Add a task").focus());
    await tap("Add a task");
  }
  return { ...drawn, host, mac, pass: (milliseconds: number) => act(() => host.clock.pass(milliseconds)) };
}

const button = (name: string | RegExp) => screen.getByRole("button", { name });
const has = (name: string | RegExp) => screen.queryByRole("button", { name }) !== null;
const tap = async (name: string | RegExp) => {
  await act(async () => {
    fireEvent.click(button(name));
    await settled();
  });
};
const take = async (name: string | RegExp) => {
  fireEvent.click(screen.getByRole("radio", { name }));
  await act(settled);
};
const field = () => screen.getByRole<HTMLTextAreaElement>("textbox", { name: "What should be done?" });
const type = (words: string) => fireEvent.change(field(), { target: { value: words } });
const text = () => screen.getByRole("dialog").textContent?.replace(/\s+/g, " ") ?? "";
const sentence = () => /In .*?(?= ?Tap a word)/.exec(text())?.[0];
const plans = (host: ReturnType<typeof aHost>) => host.sent.filter(({ address }) => address === "/api/v1/adding/plan").map(({ body }) => body as NewTask);
const sentTo = (host: ReturnType<typeof aHost>, path: string) => host.sent.filter(({ address }) => address === `/api/v1/adding/${path}`);
const kept = () => sessionStorage.getItem("oracle.adding");
/** The browser tells of a step back a moment later. */
const stepped = () => act(async () => void (await new Promise((later) => setTimeout(later, 20))));
const isDisabled = (name: string) => button(name).matches(":disabled");

/** Typed, and looked at by the Mac. */
async function typed(answers: Record<string, unknown> = {}, more: Opened = {}) {
  const at = await opened(answers, more);
  type(WORDS);
  await at.pass(600);
  return at;
}

beforeEach(() => sessionStorage.clear());
afterEach(() => vi.restoreAllMocks());

describe("the way to it", () => {
  it("is the first button on a project's screen, and closing the sheet gives it back", async () => {
    await opened();
    await tap("Close");
    await stepped();
    expect(screen.queryByRole("dialog")).toBeNull();
    expect(new URLSearchParams(location.search).get("add")).toBeNull();
    const all = screen.getAllByRole("button").map((one) => one.textContent);
    expect(all.indexOf("Add a task")).toBeLessThan(all.indexOf("Settings"));
  });
  it("is not there while the project cannot be read", async () => {
    const host = aHost({ [PROJECT]: good(project({ line: line({ unread: "It cannot be read on the Mac now.", past: [], now: [], next: [] }) })) });
    await showScreen(queues, "project", { host, query: { project: BILLING } });
    expect(screen.queryByRole("button", { name: "Add a task" })).toBeNull();
  });
});

describe("words first", () => {
  it("has the field, one sentence of the rest, the button and what comes of it, in this order", async () => {
    const { container } = await opened();
    expect(screen.getByRole("heading", { name: "Add a task" })).toBeTruthy();
    expect(sentence()).toBe("In Billing, at the end of the line, as a new feature, with Opus at high effort.");
    const said = ["New task", "Add a task", FIRST, "What should be done?", "In Billing", "Tap a word to change it.", "Put it on the line", STARTS];
    const places = said.map((one) => text().indexOf(one));
    expect(places).toEqual([...places].sort((a, b) => a - b));
    for (const one of said) expect(text().split(one)).toHaveLength(2);
    expect(isDisabled("Put it on the line")).toBe(true);
    expect(container.querySelector("[style]")).toBeNull();
  });
  it("asks nothing before a word is typed, and once 600 ms after the last letter", async () => {
    const { host, pass } = await opened();
    type("Send");
    await pass(599);
    type(WORDS);
    await pass(599);
    expect(plans(host)).toEqual([]);
    expect(isDisabled("One moment")).toBe(true);
    await pass(1);
    expect(plans(host)).toEqual([{ project: BILLING, words: WORDS, place: "end", after: null, route: null, model: null, effort: null }]);
    expect(isDisabled("Put it on the line")).toBe(false);
    type(" \n");
    await pass(600);
    expect(plans(host)).toHaveLength(1);
    expect(isDisabled("Put it on the line")).toBe(true);
  });
  it("says how much room is left near the end", async () => {
    await opened();
    type("a".repeat(1990));
    expect(text()).toContain("10 letters left");
  });
  it("says that it reads, and keeps trying where the Mac does not answer", async () => {
    const { mac, pass } = await opened({ [ADDING]: UNREACHED });
    expect(screen.getAllByRole("status").some((one) => one.textContent === "The Mac did not answer. Trying again.")).toBe(true);
    mac[ADDING] = good(CAN.usual);
    await pass(10_000);
    expect(text()).toContain(FIRST);
    mac[ADDING] = UNREACHED;
    await pass(5000);
    expect(text()).toContain(FIRST);
    expect(text()).toContain("The Mac did not answer. Trying again.");
  });
});

describe("what comes of it", () => {
  it.each(["paused", "by_hand", "by_hand_and_paused", "budget_unread", "budget_used_up", "loosened", "starts_failed", "a_circle"] as const)("stands under the button from the first moment: %s", async (name) => {
    await opened({ [ADDING]: good(CAN[name]) });
    expect(text().indexOf(CAN[name].then as string)).toBeGreaterThan(text().indexOf("Put it on the line"));
    expect(text()).not.toContain(STARTS);
  });
});

describe("a tapped word", () => {
  it.each([
    ["at the end", "Where on the line?", CAN.usual.ahead, "Next, after the task under way", "Take this place", "next", " on the line,", { place: "next" }],
    ["a new feature", "Which route?", CAN.usual.route.says, "A fix", "Take it", "a fix", ",", { route: "bugfix" }],
    ["Opus", "Which model?", CAN.usual.model.says, "Sonnet", "Take it", "Sonnet", " at", { model: "sonnet" }],
    ["high effort", "Which effort?", CAN.usual.effort.says, "Low", "Take it", "low effort", ".", { effort: "low" }],
  ])("%s: opens its choices, and leaves the sheet as it was with the keyboard on the word", async (word, title, says, choice, take_it, now, joint, sent) => {
    const { host } = await typed();
    await tap(word);
    expect(screen.getByRole("heading", { name: title })).toBeTruthy();
    expect(screen.getByRole("group", { name: says })).toBeTruthy();
    expect(screen.queryByRole("textbox")).toBeNull();
    await take(new RegExp(`^${choice}`));
    await tap("Go back");
    expect(document.activeElement).toBe(button(word));
    expect(field().value).toBe(WORDS);
    expect(plans(host)).toHaveLength(1);
    await tap(word);
    await take(new RegExp(`^${choice}`));
    await tap(take_it);
    expect(document.activeElement).toBe(button(now));
    expect(sentence()).toContain(`${now}${joint}`);
    expect(field().value).toBe(WORDS);
    // A pick is asked about at once, with no letter to wait for.
    expect(plans(host)).toHaveLength(2);
    expect(plans(host)[1]).toMatchObject({ words: WORDS, ...sent });
    await tap(now);
    expect(screen.getByRole<HTMLInputElement>("radio", { name: new RegExp(`^${choice}`) }).checked).toBe(true);
  });
  it("after one it also waits, and the tasks open that it may stand behind", async () => {
    const { host } = await typed();
    await tap("at the end");
    expect(screen.queryByRole("radio", { name: "Print the letters" })).toBeNull();
    const after = screen.getByRole("radio", { name: "After one I choose" });
    expect(document.getElementById(after.getAttribute("aria-describedby") ?? "")?.textContent).toBe("Then it also waits until that one has landed.");
    await take("After one I choose");
    expect(isDisabled("Take this place")).toBe(true);
    await take("Print the letters");
    await tap("Take this place");
    expect(sentence()).toContain("In Billing, after “Print the letters” on the line, as a new feature");
    expect(plans(host).at(-1)).toMatchObject({ place: "after", after: CAN.usual.after[2]?.key });
    await tap("after “Print the letters”");
    expect(screen.getByRole<HTMLInputElement>("radio", { name: "Print the letters" }).checked).toBe(true);
  });
  it("after one is not drawn where there is none to stand behind", async () => {
    await opened({ [ADDING]: good(CAN.nothing_there) });
    await tap("at the end");
    expect(screen.queryByText("After one I choose")).toBeNull();
    expect(screen.getByRole("group", { name: "No task is ahead of it." })).toBeTruthy();
  });
  it("shows the lock on what asks for the passkey, and at a pick what can go wrong above the button", async () => {
    await opened();
    await tap("a new feature");
    const locked = screen.getByRole("radio", { name: /^No steps at all/ });
    expect(locked.closest("label")?.textContent).toContain("Asks for your passkey.");
    expect(screen.queryByText(CAREFUL, { exact: false })).toBeNull();
    await take(/^No steps at all/);
    expect(text().indexOf(CAREFUL)).toBeGreaterThan(0);
    expect(text().indexOf(CAREFUL)).toBeLessThan(text().indexOf("Take it"));
    expect(text()).toContain("This one asks for your passkey when you put the task on the line.");
    const described = button("Take it").getAttribute("aria-describedby")?.split(" ").map((id) => document.getElementById(id)?.textContent).join(" ");
    expect(described).toContain(CAREFUL);
    await tap("Take it");
    expect(sentence()).toContain(", as a task of the route “No steps at all”, with");
  });
  it("tells what a model means under its name", async () => {
    await opened();
    await tap("Opus");
    const about = screen.getByRole("radio", { name: "Sonnet" }).getAttribute("aria-describedby") ?? "";
    expect(document.getElementById(about)?.textContent).toBe("Smaller and faster.");
  });
  it("still names what was picked where it cannot be picked any more", async () => {
    const { mac, pass } = await typed();
    await tap("a new feature");
    await take(/^A fix/);
    await tap("Take it");
    mac[ADDING] = good({ ...CAN.usual, route: { ...CAN.usual.route, picks: CAN.usual.route.picks.slice(0, 1) } });
    mac[PLAN] = good(PLANS.choice_gone);
    await pass(5000);
    type("Send it.");
    await pass(600);
    expect(sentence()).toContain(", as a fix, with");
    expect(text()).toContain("What was picked cannot be picked any more. Look at the choices again.");
    await tap("a fix");
    expect(isDisabled("Take it")).toBe(true);
  });
});

describe("another project", () => {
  it("has what was picked anew, the place at the end, and the words as they were", async () => {
    const { host } = await typed();
    await tap("Opus");
    await take("Sonnet");
    await tap("Take it");
    await tap("at the end");
    await take("Next, after the task under way");
    await tap("Take this place");
    await tap("Billing");
    expect(screen.getByRole("heading", { name: "Which project?" })).toBeTruthy();
    await take("Website");
    await tap("Take it");
    expect(sentence()).toBe("In Website, at the end of the line, as a small chore, with Sonnet at low effort.");
    expect(text()).toContain("filled in as Website usually has it");
    expect(document.activeElement).toBe(button("Website"));
    expect(field().value).toBe(WORDS);
    expect(plans(host).at(-1)).toEqual({ project: WEBSITE, words: WORDS, place: "end", after: null, route: null, model: null, effort: null });
  });
  it("says nothing of the one before it while it is read", async () => {
    let answer = (_: unknown) => undefined as void;
    const { host, pass } = await typed({ [THERE]: new Promise((later) => (answer = later)) });
    await tap("Billing");
    await take("Website");
    await tap("Take it");
    expect(text()).not.toContain("Billing");
    expect(text()).not.toContain(STARTS);
    expect(text()).toContain("Reading it.");
    expect(isDisabled("One moment")).toBe(true);
    expect(plans(host)).toHaveLength(1);
    await act(async () => (answer(good(CAN.another)), await settled()));
    await pass(0);
    expect(plans(host)).toHaveLength(2);
    expect(isDisabled("Put it on the line")).toBe(false);
  });
});

describe("a line nothing can be put on", () => {
  it("keeps the field and the project's word, and has no button", async () => {
    const { host, mac, pass } = await opened({ [ADDING]: good(CAN.line_unread) });
    expect(text().split(CAN.line_unread.says)).toHaveLength(2);
    expect(sentence()).toBe("In Billing.");
    type(WORDS);
    await pass(600);
    expect(plans(host)).toEqual([]);
    expect(has("Put it on the line") || has("One moment")).toBe(false);
    // It is looked at by itself once it can be read again.
    mac[ADDING] = good(CAN.usual);
    await pass(5000);
    expect(field().value).toBe(WORDS);
    expect(plans(host)).toHaveLength(1);
    await tap("Put it on the line");
    expect(sentTo(host, "apply")).toHaveLength(1);
  });
  it.each([CAN.line_unread, CAN.works_unread])("says why in the list of projects too, and leads to another", async (torn) => {
    await opened({ [ADDING]: good(torn) });
    await tap("Billing");
    expect(screen.queryByRole("radio", { name: /Billing/ })).toBeNull();
    expect(text()).toContain(`Billing ${torn.unread}`);
    expect(isDisabled("Take it")).toBe(true);
    await take("Website");
    await tap("Take it");
    expect(text()).toContain(CAN.another.says);
  });
  it("offers no other where none can be read", async () => {
    await opened({ [ADDING]: good(CAN.none_can_be_read) });
    expect(text()).toContain(CAN.none_can_be_read.says);
    expect(has("Billing")).toBe(false);
    expect(text()).not.toContain("Tap a word");
  });
  it("says that the project is gone, first or later", async () => {
    const GONE = recorded.refused.project_gone.sentence;
    const { unmount } = await opened({ [ADDING]: no("project_gone") });
    expect(text()).toContain(GONE);
    expect(screen.queryByRole("textbox")).toBeNull();
    unmount();
    const later = await opened();
    later.mac[ADDING] = no("project_gone");
    await later.pass(5000);
    expect(text().split(GONE)).toHaveLength(2);
    expect(text()).not.toContain(FIRST);
    expect(has("Put it on the line")).toBe(false);
  });
  it("says that there is no line where no project is registered", async () => {
    await opened({ [ADDING]: good(CAN.no_project) });
    expect(text().split(CAN.no_project.says)).toHaveLength(2);
    expect(screen.queryByRole("textbox")).toBeNull();
  });
});

describe("why it cannot go on the line", () => {
  const PRIVATE = PLANS.private.refused as string;

  it("marks what is private in the field, and keeps none of it in this tab", async () => {
    const { mac, pass } = await typed();
    expect(kept()).toContain("Send the invoice again.");
    mac[PLAN] = good(PLANS.private);
    type("Send it to somebody@example.com.");
    expect(kept()).not.toContain("somebody");
    await pass(600);
    expect(text()).toContain(PRIVATE);
    expect(document.querySelector("mark")?.textContent).toBe("somebody@example.com");
    expect(field().value).toBe("Send it to somebody@example.com.");
    expect(kept()).not.toContain("somebody");
    expect(isDisabled("Put it on the line")).toBe(true);
    // The mark stays while the next words are looked at.
    type("Please send it to somebody@example.com.");
    expect(document.querySelector("mark")).toBeTruthy();
    mac[PLAN] = good(FREE);
    type("Send it.");
    await pass(600);
    expect(text()).not.toContain(PRIVATE);
    expect(document.querySelector("mark")).toBeNull();
    expect(kept()).toContain("Send it.");
  });
  const LONG = PLANS.too_long.refused as string;

  it("forgets what it kept once another project finds something private in it", async () => {
    const { mac, pass } = await typed();
    expect(kept()).toContain("invoice");
    mac[PLAN] = good({ ...PLANS.private, marks: ["invoice"] });
    type(`${WORDS} Today.`);
    await pass(600);
    expect(document.querySelector("mark")?.textContent).toBe("invoice");
    expect(kept() ?? "").not.toContain("invoice");
  });
  it("keeps all of a long paste, says that it is too long, and asks the Mac nothing about it", async () => {
    const { host, pass } = await typed();
    const pasted = "a".repeat(2012);
    expect(field().hasAttribute("maxlength")).toBe(false);
    type(pasted);
    expect(field().value).toBe(pasted);
    expect(text()).toContain("12 letters too many");
    // At once, and in the Mac's own words: there is no answer to wait for.
    expect(text().split(LONG)).toHaveLength(2);
    expect(isDisabled("Put it on the line")).toBe(true);
    await pass(10_000);
    expect(plans(host)).toHaveLength(1);
    expect(kept()).not.toContain("aaaa");
    // A pick asks about nothing either.
    await tap("Opus");
    await take("Sonnet");
    await tap("Take it");
    expect(plans(host)).toHaveLength(1);
    type("a".repeat(2000));
    expect(text()).not.toContain(LONG);
    await pass(600);
    expect(plans(host)).toHaveLength(2);
    expect(isDisabled("Put it on the line")).toBe(false);
  });
  it("gives up what is being asked once the words are too long", async () => {
    let answer = (_: unknown) => undefined as void;
    await typed({ [PLAN]: new Promise((later) => (answer = later)) });
    type("a".repeat(2001));
    await act(async () => (answer(good(FREE)), await settled()));
    expect(text().split(LONG)).toHaveLength(2);
    expect(isDisabled("Put it on the line")).toBe(true);
    expect(kept()).toBeNull();
  });
  it("takes the most from the Mac, also where that changes, and says it of a line that is read alone", async () => {
    const { mac, pass, host } = await typed();
    mac[ADDING] = good({ ...CAN.usual, most: 20 });
    await pass(5000);
    expect(text()).toContain("These words are too long: 20 letters is the most. Shorten them.");
    expect(isDisabled("Put it on the line")).toBe(true);
    mac[ADDING] = good({ ...CAN.line_unread, most: 20 });
    await pass(5000);
    expect(text()).not.toContain("These words are too long");
    mac[ADDING] = good(CAN.usual);
    await pass(5000);
    expect(plans(host)).toHaveLength(2);
    expect(isDisabled("Put it on the line")).toBe(false);
  });
  it.each(["too_long", "there", "after_gone", "choice_gone"] as const)("says it once, and keeps the words over a reload: %s", async (name) => {
    const why = PLANS[name].refused as string;
    const { unmount } = await typed({ [PLAN]: good(PLANS[name]) });
    expect(text().split(why)).toHaveLength(2);
    expect(isDisabled("Put it on the line")).toBe(true);
    const was = kept();
    unmount();
    sessionStorage.setItem("oracle.adding", was ?? "");
    await opened({}, { query: { project: BILLING, add: "1" } });
    expect(field().value).toBe(WORDS);
  });
  it.each(["plan_works_unread", "plan_line_unread", "plan_project_gone"] as const)("looks anew where the Mac cannot say it now: %s", async (name) => {
    const { mac, pass, host } = await typed({ [PLAN]: no(name) });
    expect(text().split(recorded.refused[name].sentence)).toHaveLength(2);
    expect(field().value).toBe(WORDS);
    mac[PLAN] = good(FREE);
    await pass(5000);
    expect(plans(host).length).toBeGreaterThan(1);
    expect(isDisabled("Put it on the line")).toBe(false);
  });
  it("asks again by itself where the Mac does not answer, with all that is typed", async () => {
    const { mac, pass, host } = await typed({ [PLAN]: UNREACHED });
    expect(text()).toContain("The Mac did not answer. Trying again.");
    expect(field().value).toBe(WORDS);
    expect(isDisabled("One moment")).toBe(true);
    expect(kept()).toBeNull();
    mac[PLAN] = good(FREE);
    await pass(5000);
    expect(plans(host)).toHaveLength(2);
    expect(isDisabled("Put it on the line")).toBe(false);
  });
});

describe("the passkey", () => {
  it("says why at the lock with the warning, and is asked for on a step of its own", async () => {
    const { host } = await typed({ [PLAN]: good(LOCKED), [APPLY]: good(CAME.asks), [SIGNED]: good(CAME.asks), [SIGN]: good(CAME.signed) }, { passkeys: true });
    expect(text().split(LOCKED.says as string)).toHaveLength(2);
    expect(text().indexOf(CAREFUL)).toBeLessThan(text().indexOf("Put it on the line"));
    await tap("Put it on the line");
    expect(screen.getByRole("heading", { name: "Your signature" })).toBeTruthy();
    for (const said of ["In Billing", LOCKED.was, LOCKED.becomes as string, CAREFUL, "It is for this task alone: “Send the invoice again”. Without it, the task does not go on the line."]) {
      expect(text().split(said)).toHaveLength(2);
    }
    await tap("Use my passkey");
    await act(settled);
    expect(host.passkey.assert).toHaveBeenCalledWith(CAME.asks.change.ask);
    expect(sentTo(host, "sign")[0]?.body).toMatchObject({ request: CAME.asks.change.ask?.request, key_id: "aw" });
    expect(screen.getByRole("heading", { name: "It is on the line" })).toBeTruthy();
  });
  it("waits while the Mac gets it ready, and has no way back once it is signed", async () => {
    const { mac, pass } = await typed({ [PLAN]: good(LOCKED), [APPLY]: good(CAME.preparing), [SIGNED]: good(CAME.preparing) }, { passkeys: true });
    await tap("Put it on the line");
    expect(text()).toContain("Getting it ready to sign.");
    expect(isDisabled("One moment")).toBe(true);
    mac[SIGNED] = good(CAME.asks);
    await pass(1000);
    mac[SIGN] = good(CAME.writing);
    await tap("Use my passkey");
    await act(settled);
    expect(text()).toContain("Writing it down.");
    expect(has("Go back")).toBe(false);
    expect(isDisabled("One moment")).toBe(true);
    mac[SIGNED] = good(CAME.signed);
    await pass(1000);
    expect(text()).toContain(DONE.change.says);
  });
  it("gone back from says so, with all that was typed", async () => {
    const { host } = await typed({
      [PLAN]: good(LOCKED), [APPLY]: good(CAME.asks), [DECLINE]: good(CAME.went_back),
    }, { passkeys: true });
    await tap("Put it on the line");
    await tap("Go back");
    expect(sentTo(host, "decline")).toEqual([{ address: "/api/v1/adding/decline", body: { turn: LOCKED.turn } }]);
    expect(text().split("You went back. Nothing was changed.")).toHaveLength(2);
    expect(field().value).toBe(WORDS);
    expect(isDisabled("Put it on the line")).toBe(false);
    type("Send it.");
    expect(text()).not.toContain("You went back.");
  });
  it("nobody gave in time says so, on the sheet as it was", async () => {
    const { mac, pass } = await typed({ [PLAN]: good(LOCKED), [APPLY]: good(CAME.asks) }, { passkeys: true });
    await tap("Put it on the line");
    mac[SIGNED] = good(CAME.too_late);
    await pass(1000);
    expect(text().split("Nobody signed in time. Nothing was changed.")).toHaveLength(2);
    expect(field().value).toBe(WORDS);
  });
  it("is declined where the sheet is closed over it, and the words stay", async () => {
    const { host } = await typed({ [PLAN]: good(LOCKED), [APPLY]: good(CAME.asks) }, { passkeys: true });
    await tap("Put it on the line");
    await tap("Close");
    await stepped();
    expect(sentTo(host, "decline")).toHaveLength(1);
    await tap("Add a task");
    expect(field().value).toBe(WORDS);
  });
  it.each([
    [true, PLANS.no_passkey, PLANS.no_passkey.signing?.why_not],
    [true, PLANS.not_secure, PLANS.not_secure.signing?.why_not],
    [false, LOCKED, "This browser cannot ask for a passkey."],
  ])("that cannot be asked for here has the line for the Mac in the button's place", async (passkeys, plan, why) => {
    const write = vi.fn(() => Promise.resolve());
    vi.stubGlobal("navigator", { ...navigator, clipboard: { writeText: write } });
    await typed({ [PLAN]: good(plan) }, { passkeys });
    expect(text().split(plan.says as string)).toHaveLength(2);
    expect(text()).toContain(`${why}Run this line at the Mac:`);
    expect(has("Put it on the line")).toBe(false);
    await tap("Copy");
    expect(write).toHaveBeenCalledWith(plan.signing?.line);
    vi.unstubAllGlobals();
  });
});

describe("the yes", () => {
  it("is sent once, however often it is tapped, and nothing else is heard meanwhile", async () => {
    const { host, mac, pass } = await typed({ [APPLY]: good(CAME.writing), [ADDED]: good(CAME.writing) });
    act(() => button("Put it on the line").focus());
    await act(async () => {
      const main = button("Put it on the line");
      fireEvent.click(main);
      fireEvent.click(main);
      await settled();
    });
    expect(sentTo(host, "apply")).toEqual([{ address: "/api/v1/adding/apply", body: { turn: FREE.turn } }]);
    expect(text()).toContain("Writing it down.");
    expect(isDisabled("One moment")).toBe(true);
    type("Something else.");
    expect(field().value).toBe(WORDS);
    expect(isDisabled("Opus")).toBe(true);
    mac[ADDED] = good(DONE);
    await pass(1000);
    expect(screen.getByRole("heading", { name: "It is on the line" })).toBeTruthy();
    expect(kept()).toBeNull();
  });
  it.each(["busy", "moved", "never_begun"] as const)("refused says why, looks anew and can be given again: %s", async (name) => {
    const why = recorded.refused[name].sentence;
    const { host } = await typed({ [APPLY]: no(name) });
    await tap("Put it on the line");
    expect(text().split(why)).toHaveLength(2);
    expect(field().value).toBe(WORDS);
    expect(plans(host)).toHaveLength(2);
    expect(isDisabled("Put it on the line")).toBe(false);
  });
  it("that came to nothing says what is so now once, though the new look says it too", async () => {
    const THERE_ALREADY = PLANS.there.refused as string;
    const { mac } = await typed({ [APPLY]: good({ ...CAME.not_written, change: { ...CAME.not_written.change, says: THERE_ALREADY } }) });
    mac[PLAN] = good(PLANS.there);
    await tap("Put it on the line");
    expect(text().split(THERE_ALREADY)).toHaveLength(2);
  });
  it("nobody answered is looked for, and never sent again", async () => {
    const { host, mac, pass } = await typed({ [APPLY]: UNREACHED });
    await tap("Put it on the line");
    expect(text().split("The Mac did not answer. Looking whether the change arrived there.")).toHaveLength(2);
    mac[ADDED] = good(DONE);
    await pass(5000);
    expect(text()).toContain(DONE.change.says);
    expect(sentTo(host, "apply")).toHaveLength(1);
  });
  it("that never arrived asks to look on the line first", async () => {
    await typed({ [APPLY]: UNREACHED, [ADDED]: no("not_known") });
    await tap("Put it on the line");
    expect(text()).toContain("The Mac did not answer and knows of no new task. Look on the line before you add it again.");
    expect(field().value).toBe(WORDS);
  });
});

describe("on the line", () => {
  const onTheLine = async (answers: Record<string, unknown> = {}) => {
    const at = await typed({ [APPLY]: good(DONE), [ADDED]: good(DONE), ...answers });
    await tap("Put it on the line");
    return at;
  };

  it("says whose, where it stands and what comes of it, each once, and looks at the line anew", async () => {
    const { host } = await typed({ [APPLY]: good(DONE) });
    const read = vi.spyOn(host.reader, "read");
    await tap("Put it on the line");
    for (const said of ["Billing", "It is on the line", DONE.change.says, "It starts by itself when its turn comes."]) expect(text().split(said)).toHaveLength(2);
    expect(read.mock.calls.map(([route]) => route.path)).toContain("/api/v1/line");
    expect(within(screen.getByRole("dialog")).getAllByRole("button").map((one) => one.textContent)).toEqual(["", "Done", "Show it on the line", "Take it off again"]);
    await tap("Done");
    await stepped();
    expect(screen.queryByRole("dialog")).toBeNull();
    await tap("Add a task");
    expect(field().value).toBe("");
  });
  it.each(["alone", "next", "after", "paused", "by_hand"] as const)("says each place and what comes of it: %s", async (name) => {
    const came = { ...CAME[name], change: { ...CAME[name].change, turn: FREE.turn } };
    await onTheLine({ [APPLY]: good(came), [ADDED]: good(came) });
    expect(text()).toContain(came.change.says);
    expect(text()).toContain(came.change.holds as string);
  });
  it("shows it on its line, with no way back into the sheet", async () => {
    const { host } = await onTheLine();
    await tap("Show it on the line");
    expect(host.navigation.instead).toHaveBeenCalledWith("project", { project: BILLING, stop: DONE.stop });
  });
  it.each([
    [true, false],
    [false, true],
  ])("takes it off again over the host's sheet, and closes once that is done: %s", async (ok, stays) => {
    const job = { id: "j1", state: "done", ok, headline: "Taken off", line: "It is off.", over: null, why: null, output: "" };
    const asked = { key: OFF.confirm, title: "Take it off?", sentence: "It goes.", place: "Billing", ends: [], run: "Take it off", refused: null, nonce: "n", expires: null, technical: [] };
    const { host } = await onTheLine({ [at("confirm", { key: String(OFF.confirm) })]: good(asked), "POST /api/v1/act": good(job) });
    await tap("Take it off again");
    expect(host.actions.state().step).toBe("asked");
    await act(() => host.actions.run());
    await stepped();
    expect(screen.queryByRole("heading", { name: "It is on the line" }) !== null).toBe(stays);
  });
  it("has no way to take it off once it has started, as soon as the Mac says so", async () => {
    const { mac, pass } = await onTheLine();
    expect(has("Take it off again")).toBe(true);
    mac[ADDED] = good(CAME.under_way);
    await pass(5000);
    expect(has("Take it off again")).toBe(false);
    expect(has("Show it on the line")).toBe(true);
    expect(text()).toContain(CAME.under_way.change.says);
    // What the Mac says no more is no news: what was said stays.
    mac[ADDED] = no("not_known");
    await pass(5000);
    expect(text()).toContain(CAME.under_way.change.says);
    expect(text()).not.toContain("not known here");
  });
});

describe("what is typed", () => {
  it("is being written though the sheet is closed over it, and is followed when it is opened again", async () => {
    const { mac, host } = await typed({ [APPLY]: good(CAME.writing), [ADDED]: good(CAME.writing) });
    await tap("Put it on the line");
    await tap("Close");
    await stepped();
    expect(sentTo(host, "decline")).toEqual([]);
    mac[ADDED] = good(DONE);
    await tap("Add a task");
    await act(settled);
    expect(text()).toContain(DONE.change.says);
    expect(sentTo(host, "apply")).toHaveLength(1);
    await tap("Done");
    await stepped();
    await tap("Add a task");
    expect(field().value).toBe("");
  });
  it("is still there when the sheet is closed and opened again", async () => {
    await typed();
    await tap("Close");
    await stepped();
    await tap("Add a task");
    expect(field().value).toBe(WORDS);
  });
  it("comes along to another project's sheet, and what was picked does not", async () => {
    sessionStorage.setItem("oracle.adding", JSON.stringify({ run: null, wanted: { words: WORDS, project: WEBSITE, place: "next", after: null, route: null, model: { value: "sonnet", short: "Sonnet" }, effort: null } }));
    await opened();
    expect(field().value).toBe(WORDS);
    expect(sentence()).toBe("In Billing, at the end of the line, as a new feature, with Opus at high effort.");
  });
  it("is found again with its change after a reload in the middle of it", async () => {
    sessionStorage.setItem("oracle.adding", JSON.stringify({ run: FREE, wanted: { words: WORDS, project: BILLING, place: "end", after: null, route: null, model: null, effort: null } }));
    const { pass, mac } = await opened({ [ADDED]: good(CAME.writing) }, { query: { project: BILLING, add: "1" } });
    expect(text()).toContain("Writing it down.");
    expect(field().value).toBe(WORDS);
    mac[ADDED] = good(DONE);
    await pass(1000);
    expect(text()).toContain(DONE.change.says);
    expect(kept()).toBeNull();
  });
  it("is gone with the last letter, and what is no kept text is left alone", async () => {
    sessionStorage.setItem("oracle.adding", "{");
    const { pass } = await opened();
    expect(field().value).toBe("");
    type(WORDS);
    await pass(600);
    expect(kept()).not.toBeNull();
    type("");
    expect(kept()).toBeNull();
  });
});

describe("the sheet that was open before", () => {
  const close = (host: ReturnType<typeof aHost>) => act(() => host.here.replace({ project: BILLING }));

  it("stands there at once, and asks about words that were left in it", async () => {
    const { host, mac, pass } = await opened();
    type(WORDS);
    await pass(600);
    close(host);
    expect(screen.queryByRole("dialog")).toBeNull();
    mac[ADDING] = new Promise(() => undefined);
    const before = plans(host).length;
    fireEvent.click(button("Add a task"));
    expect(text()).toContain(FIRST);
    expect(field().value).toBe(WORDS);
    await act(settled);
    expect(plans(host).length).toBe(before + 1);
  });
  it("is empty of what the Mac refuses to say again", async () => {
    const { host, mac } = await opened();
    close(host);
    mac[ADDING] = refused("This project is not registered on this Mac any more.");
    await tap("Add a task");
    expect(text()).not.toContain(FIRST);
    expect(text()).toContain("not registered");
  });
});
