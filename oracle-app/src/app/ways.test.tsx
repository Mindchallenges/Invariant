import { act, fireEvent, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, describe, expect, it, onTestFinished, vi } from "vitest";
import { told } from "../../tests/a-probe";
import { Routed, openAt, router } from "../../tests/a-router";
import { KEYS, aWholeMac } from "../../tests/a-whole-mac";
import { hrefOf, pathOf } from "../entities/screens";
import { registry } from "../plugins/registry";
import { Frame } from "./Frame";
import Page, { generateStaticParams } from "./[[...screen]]/page";
import { contributionsOf, installedOf, tabsOf } from "./pages";

vi.mock("next/navigation", async () => (await import("../../tests/a-router")).navigation);
vi.mock("next/link", async () => ({ default: (await import("../../tests/a-router")).Link }));
// The real plug-ins, and one more that notes what a screen is told.
vi.mock("../plugins/registry", async (actual) => ({
  registry: { ...(await actual<{ registry: typeof registry }>()).registry, "oracle-probe": (await import("../../tests/a-probe")).default },
}));

const PROBE = "oracle-probe";
const plugins = installedOf(registry);
const [tabs, installed] = [tabsOf(plugins), contributionsOf(plugins)];

/** The exported pages: each made once, by the route itself, and never again on a move. */
const pages: ReadonlyMap<string, ReactNode> = new Map(
  await Promise.all(
    generateStaticParams().map(async (params) => [params.screen.join("/"), await Page({ params: Promise.resolve(params) })] as const),
  ),
);

let mac: ReturnType<typeof aWholeMac>;

beforeEach(() => {
  mac = aWholeMac();
  told.length = 0;
  sessionStorage.clear();
  localStorage.clear();
  vi.stubGlobal("fetch", vi.fn(mac.fetch.bind(mac)));
  // What jsdom has none of. A phone's width, and nothing is ever near or grown.
  class Watching {
    observe() {}
    unobserve() {}
    disconnect() {}
  }
  vi.stubGlobal("innerWidth", 390);
  vi.stubGlobal("IntersectionObserver", Watching);
  vi.stubGlobal("ResizeObserver", Watching);
  vi.stubGlobal("matchMedia", () => ({ matches: false, addEventListener: vi.fn(), removeEventListener: vi.fn() }));
  vi.stubGlobal("scrollTo", vi.fn());
  vi.stubGlobal("scrollBy", vi.fn());
  vi.stubGlobal("CSS", { escape: (text: string) => text });
  document.elementFromPoint = () => null;
  Element.prototype.scrollIntoView = vi.fn();
  HTMLElement.prototype.scrollTo = vi.fn() as never;
});
afterEach(() => vi.unstubAllGlobals());

/** Lets every answer arrive, and what is drawn and asked for by it, until nothing more comes. */
const rested = () =>
  act(async () => {
    for (let turn = 0; turn < 5; turn += 1) await new Promise((then) => setTimeout(then));
  });

const app = () => <Routed pages={pages} around={(page) => <Frame tabs={tabs} installed={installed}>{page}</Frame>} />;

/** The app as a phone has it, opened at an address. */
async function open(address = "/") {
  openAt(address);
  const drawn = render(app());
  await rested();
  return drawn;
}

type Tap = readonly ["button" | "link", string | RegExp];

async function tap([role, name]: Tap): Promise<void> {
  fireEvent.click(screen.getByRole(role, { name }));
  await rested();
}

/** Back or Forward, once the browser has made the step. */
async function step(way: "back" | "forward"): Promise<void> {
  const gone = new Promise((then) => window.addEventListener("popstate", then, { once: true }));
  window.history[way]();
  await act(() => gone);
  await rested();
}

const at = () => `${window.location.pathname}${window.location.search}`;
const main = () => screen.getByRole("main").textContent ?? "";
const dialog = () => screen.queryByRole("dialog");

/** Everything the page said from now on, one entry for each time it could have been painted. */
function saying(): readonly string[] {
  const said: string[] = [];
  // It is told before the browser paints, however many drawings React made of it.
  const watching = new MutationObserver(() => said.push(document.body.textContent ?? ""));
  watching.observe(document.body, { subtree: true, childList: true, characterData: true });
  onTestFinished(() => watching.disconnect());
  return said;
}

/** What each screen shows once it was told its own query, and read by it. */
const SHOWS = {
  "": "Billing asks for your sign-off.",
  project: "Add a task",
  budget: "of what your plan gives you in a week is used.",
  documents: "One bill a month",
  page: "The first words.",
  settings: "Start the next task by itself",
  model: "What this task works with once its turn comes.",
  devices: "Ada’s iPad",
  rules: "Sums are round",
  rule: "Every sum is rounded once, where it is shown.",
  question: "How should the finished tasks be drawn?",
  signoff: "Give “Billing keeps to itself” a one-time pass?",
  signers: "Who can sign",
  task: "It asks for your permission in its conversation",
  conversation: "The agent waits for your yes or no.",
  leftovers: "“Mend the header”, a conversation in Billing",
  inspections: "Landed with 2 fails",
  landing: "The test came after the code.",
} as const satisfies Readonly<Record<string, string>>;

type Screen = keyof typeof SHOWS;

interface Way {
  readonly title: string;
  /** Where it begins. */
  readonly from: Screen;
  readonly told?: Readonly<Record<string, string>>;
  readonly taps: readonly Tap[];
  /** Where it leads, and what that screen is told there. */
  readonly to: Screen;
  readonly by?: Readonly<Record<string, string>>;
}

/** The stops of the line, as they are read out. */
const SOON: Tap = ["button", /Still to come, next/];
const LANDED: Tap = ["button", /Landed, finished/];
const AT_WORK: Tap = ["button", /Under way, at work/];

/**
 * One way to every screen at least, as a finger takes it: from a card, a stop, a count, a
 * row or a tab. A new screen needs its row here, or the first test below names it.
 */
const WAYS: readonly Way[] = [
  { title: "the first screen, from its tab", from: "settings", taps: [["link", "Lines"]], to: "" },
  { title: "a sign-off, from its card", from: "", taps: [["button", "Look at it"]], to: "signoff", by: KEYS.signoff },
  { title: "a question, from its card", from: "", taps: [["button", "Answer"]], to: "question", by: KEYS.question },
  { title: "a task, from its card", from: "", taps: [["button", "Open the task"]], to: "task", by: KEYS.task },
  { title: "a task, from its stop on the line", from: "", taps: [AT_WORK], to: "task", by: KEYS.task },
  { title: "a task, from its stop on its project's screen", from: "project", told: KEYS.project, taps: [AT_WORK], to: "task", by: KEYS.task },
  { title: "a conversation, from its task", from: "task", told: KEYS.task, taps: [["button", "Open the conversation"]], to: "conversation", by: KEYS.conversation },
  { title: "a conversation, from a stop's sheet", from: "", taps: [SOON, ["button", "Open the conversation"]], to: "conversation", by: KEYS.conversation },
  { title: "a task's model and effort, from a stop's sheet", from: "", taps: [SOON, ["button", "Change model or effort"]], to: "model", by: KEYS.model },
  { title: "a landing, from a stop's sheet", from: "", taps: [LANDED, ["button", "Look at its inspection"]], to: "landing", by: KEYS.landing },
  { title: "a landing, from its card under the inspections", from: "inspections", taps: [["link", /Round the sums/]], to: "landing", by: KEYS.landing },
  { title: "a project, from its name over its line", from: "", taps: [["link", "Billing"]], to: "project", by: KEYS.project },
  { title: "the week's budget, from its count", from: "", taps: [["link", "62 % of the week is used"]], to: "budget" },
  { title: "the inspections, from their count", from: "", taps: [["link", "5 landings were inspected"]], to: "inspections" },
  { title: "the leftovers, from their count", from: "", taps: [["link", "9 things stayed behind"]], to: "leftovers" },
  { title: "the library, from its tab", from: "", taps: [["link", "Library"]], to: "documents" },
  { title: "a document, from its row under what is new", from: "documents", taps: [["link", /One bill a month/]], to: "page", by: KEYS.page },
  { title: "the settings, from their tab", from: "", taps: [["link", "Settings"]], to: "settings" },
  { title: "the house rules, from their row in the settings", from: "settings", taps: [["link", /House rules in force/]], to: "rules", by: KEYS.settings },
  { title: "a house rule, from its row", from: "rules", taps: [["button", /Sums are round.*Your own words/]], to: "rule", by: KEYS.rule },
  { title: "the trusted devices, from their row in the settings", from: "settings", taps: [["link", /Trusted devices/]], to: "devices" },
  { title: "who can sign, from its row in the settings", from: "settings", taps: [["link", /Passkeys that can sign/]], to: "signers" },
];

/** Where a plug-in is left out, so are the ways from its screens and to them. */
const has = (screen: Screen) =>
  plugins.some(({ id, screens }) => id !== PROBE && screens.some(({ path }) => path === screen));

const isWhole = ({ from, to }: Way) => has(from) && has(to);

describe("a way leads to", () => {
  it("every screen there is", () => {
    const screens = plugins.filter(({ id }) => id !== PROBE).flatMap((plugin) => plugin.screens.map(({ path }) => path));
    const reached = new Set<string>(WAYS.map(({ to }) => to));
    expect(screens.filter((path) => !reached.has(path))).toEqual([]);
  });

  it.each(WAYS.filter(isWhole).map((way) => [way.title, way] as const))("%s", async (_title, way) => {
    const [begins, leads] = [hrefOf(way.from, way.told), hrefOf(way.to, way.by)];
    await open(begins);
    expect(main()).toContain(SHOWS[way.from]);
    for (const one of way.taps) await tap(one);
    expect(at()).toBe(leads);
    expect(main()).toContain(SHOWS[way.to]);
    expect(router.replace, "a screen sent its reader away").not.toHaveBeenCalled();
    // And back to where it began, and there again.
    while (at() !== begins) await step("back");
    expect(main()).toContain(SHOWS[way.from]);
    while (at() !== leads) await step("forward");
    expect(main()).toContain(SHOWS[way.to]);
    expect(router.replace, "a screen sent its reader away").not.toHaveBeenCalled();
    expect(mac.unknown, "read by another screen's query").toEqual([]);
  });
});

/** The screens that lead back to the lines where their address names nothing. */
const NAMED = ["signoff", "question", "task", "conversation", "model"] as const;

/** A page of the Library is read once, so it is not counted. */
const READ_ONCE: readonly string[] = ["page"];

const SHOWN = (Object.keys(SHOWS) as Screen[]).filter(has);

// An app without any plug-in shows no screen that could be old.
describe.runIf(SHOWN.length > 0)("the header says how old what is shown is", () => {
  it.each(SHOWN)("on the screen at /%s", async (path) => {
    mac.age = 11;
    const query = path in KEYS ? `?${new URLSearchParams(KEYS[path as keyof typeof KEYS])}` : "";
    await open(`${hrefOf(path)}${query}`);
    expect(main()).toContain(SHOWS[path]);
    const age = Number(/updated (\d+) s ago/.exec(document.body.textContent ?? "")?.[1]);
    expect(age >= 11).toBe(!READ_ONCE.includes(path));
  });
});

describe("a screen that shows one thing", () => {
  it.each(NAMED.filter((path) => has(path) && has("")))("leads to the lines where its address names none: %s", async (path) => {
    await open(hrefOf(path));
    expect(router.replace.mock.calls).toEqual([["/"]]);
    expect(at()).toBe("/");
    expect(main()).toContain(SHOWS[""]);
  });

  it.runIf(has("question"))("shows another one where its address names another", async () => {
    await open(hrefOf("question", KEYS.question));
    await tap(["button", "Look at the next one"]);
    expect(at()).toBe(hrefOf("question", KEYS.following));
    expect(main()).toContain("Which colour has a line that rests?");
    expect(main()).not.toContain(SHOWS.question);
    expect(router.replace).not.toHaveBeenCalled();
  });
});

describe("a screen is told", () => {
  const OTHER = { of: "probe-two" };

  it("its own query and never another's, and reads by its own alone", async () => {
    await open("/probe/?of=mine&sheet=a");
    told.length = 0;
    mac.asked.length = 0;
    await tap(["button", "To the other"]);
    expect(told.map(({ query }) => query)).toEqual([...told.slice(0, -1).map(() => null), OTHER]);
    expect(told.every((one) => one.screen === "probe-two")).toBe(true);
    expect(mac.asked).toEqual(["/api/v1/probe?screen=probe-two&of=probe-two"]);
    told.length = 0;
    await step("back");
    expect(told.map(({ query }) => query)).toEqual([...told.slice(0, -1).map(() => null), { of: "mine", sheet: "a" }]);
    expect(told.every((one) => one.screen === "probe")).toBe(true);
  });

  it("it before the browser paints, so nothing flashes on a move", async () => {
    await open("/probe/?of=mine");
    const said = saying();
    // Outside of React's own test mode, which does at once what React does after a browser has
    // painted. `fireEvent` would go back into it.
    vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", false);
    screen.getByRole("button", { name: "To the other" }).click();
    await vi.waitFor(() => expect(main()).toContain("probe-two is told"));
    vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
    expect(said.length).toBeGreaterThan(0);
    expect(said.filter((text) => text.includes("reading"))).toEqual([]);
  });

  it("what is added to it, with nothing in between", async () => {
    await open("/probe/?of=mine");
    told.length = 0;
    await tap(["button", "More"]);
    await step("back");
    expect(told.map(({ query }) => query)).toEqual([{ of: "mine", more: "1" }, { of: "mine" }]);
  });
});

describe("what lies over a screen", () => {
  const READING = /Reading the lines\.|Opening it\./;

  it.runIf(has(""))("opens and closes with its address, a stop's sheet over the lines", async () => {
    await open();
    const said = saying();
    await tap(SOON);
    expect(at()).toBe(hrefOf("", KEYS.model));
    expect(dialog()?.textContent).toContain("Its sheet is read.");
    await tap(["button", "Close"]);
    expect([at(), dialog()]).toEqual(["/", null]);
    await step("forward");
    expect(dialog()?.textContent).toContain("Its sheet is read.");
    await step("back");
    expect([at(), dialog()]).toEqual(["/", null]);
    expect(said.length).toBeGreaterThan(0);
    expect(said.filter((text) => READING.test(text))).toEqual([]);
  });

  it.runIf(has("settings"))("opens and closes with its address, a setting's sheet over the settings", async () => {
    await open(hrefOf("settings"));
    const said = saying();
    await tap(["button", /Start the next task by itself/]);
    expect(at()).toBe(hrefOf("settings", { ...KEYS.settings, key: "oracle.chain.queue" }));
    expect(dialog()?.textContent).toContain("When a task is done, the next one on the line starts without you.");
    await step("back");
    expect([pathOf(window.location.pathname), dialog()]).toEqual(["settings", null]);
    expect(main()).toContain(SHOWS.settings);
    expect(said.length).toBeGreaterThan(0);
    expect(said.filter((text) => READING.test(text) && !text.includes(SHOWS.settings))).toEqual([]);
  });
});
