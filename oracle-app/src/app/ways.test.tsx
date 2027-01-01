import { screen } from "@testing-library/react";
import { beforeEach, describe, expect, it, vi } from "vitest";
import { told } from "../../tests/a-probe";
import { router } from "../../tests/a-router";
import { PROBE, SHOWS, type Screen, type Tap, at, dialog, has, mac, main, open, plugins, saying, step, tap } from "../../tests/a-whole-app";
import { KEYS } from "../../tests/a-whole-mac";
import { hrefOf, pathOf } from "../entities/screens";
import type { registry } from "../plugins/registry";

vi.mock("next/navigation", async () => (await import("../../tests/a-router")).navigation);
vi.mock("next/link", async () => ({ default: (await import("../../tests/a-router")).Link }));
// The real plug-ins, and one more that notes what a screen is told.
vi.mock("../plugins/registry", async (actual) => ({
  registry: { ...(await actual<{ registry: typeof registry }>()).registry, "oracle-probe": (await import("../../tests/a-probe")).default },
}));

beforeEach(() => {
  told.length = 0;
});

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
  { title: "what is suggested, from its project's row", from: "", taps: [["link", /Billing: 2 suggestions/]], to: "suggestions", by: KEYS.suggestions },
  { title: "what is suggested, from the count of those put off", from: "", taps: [["link", "1 suggestion put off, nothing is asked"]], to: "suggestions", by: KEYS.suggestions },
  { title: "what is suggested, from its row on its project's screen", from: "project", told: KEYS.project, taps: [["link", /Billing: 2 suggestions/]], to: "suggestions", by: KEYS.suggestions },
  { title: "the week's budget, from its count", from: "", taps: [["link", "62 % of the week is used"]], to: "budget" },
  { title: "the inspections, from their count", from: "", taps: [["link", "5 landings were inspected"]], to: "inspections" },
  { title: "the leftovers, from their count", from: "", taps: [["link", "9 things stayed behind"]], to: "leftovers" },
  { title: "the library, from its tab", from: "", taps: [["link", "Library"]], to: "documents" },
  { title: "a document, from its row under what is new", from: "documents", taps: [["link", /One bill a month/]], to: "page", by: KEYS.page },
  { title: "the limit of the free space, from the row that says how much there is", from: "", taps: [["link", /137 GB free on the Mac/]], to: "settings", by: { key: "storage.warn_below" } },
  { title: "the settings, from their tab", from: "", taps: [["link", "Settings"]], to: "settings" },
  { title: "the house rules, from their row in the settings", from: "settings", taps: [["link", /House rules in force/]], to: "rules", by: KEYS.settings },
  { title: "a house rule, from its row", from: "rules", taps: [["button", /Sums are round.*Your own words/]], to: "rule", by: KEYS.rule },
  { title: "the trusted devices, from their row in the settings", from: "settings", taps: [["link", /Trusted devices/]], to: "devices" },
  { title: "who can sign, from its row in the settings", from: "settings", taps: [["link", /Passkeys that can sign/]], to: "signers" },
];

/** Where a plug-in is left out, so are the ways from its screens and to them. */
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
