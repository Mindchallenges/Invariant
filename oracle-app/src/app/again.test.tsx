import { cleanup } from "@testing-library/react";
import { afterEach, beforeEach, describe, expect, it, vi } from "vitest";
import { router } from "../../tests/a-router";
import { SHOWS, type Screen, has, mac, main, open, rested, saying, step, tap } from "../../tests/a-whole-app";
import { KEYS } from "../../tests/a-whole-mac";
import { hrefOf } from "../entities/screens";
import type { registry } from "../plugins/registry";

vi.mock("next/navigation", async () => (await import("../../tests/a-router")).navigation);
vi.mock("next/link", async () => ({ default: (await import("../../tests/a-router")).Link }));
// The real plug-ins, and one screen that has nothing to do with any of them, to go to and come back from.
vi.mock("../plugins/registry", async (actual) => ({
  registry: { ...(await actual<{ registry: typeof registry }>()).registry, "oracle-probe": (await import("../../tests/a-probe")).default },
}));

/** What is not kept, by design (DEC_ADR_050_I4): for privacy, or since the header would not say how old it is. */
const NOT_KEPT: readonly Screen[] = ["task", "conversation", "leftovers", "page"];

/** What stands there only once the Mac has answered. */
const SAID: Readonly<Record<Screen, string>> = { ...SHOWS, signers: "2 December" };

const THERE = (Object.keys(SHOWS) as Screen[]).filter(has);
const KEPT = THERE.filter((path) => !NOT_KEPT.includes(path));
const LET_GO = THERE.filter((path) => NOT_KEPT.includes(path));

const addressOf = (path: Screen) => {
  const query = path in KEYS ? `?${new URLSearchParams(KEYS[path as keyof typeof KEYS])}` : "";
  return `${hrefOf(path)}${query}`;
};
const header = () => /(Live|Stale), updated (\d+) s ago/.exec(document.body.textContent ?? "")?.slice(1) ?? [];
const NEVER = new Promise<void>(() => undefined);

beforeEach(() => {
  // The time of day alone, so that a test can let it pass; what waits goes on by itself.
  vi.useFakeTimers({ toFake: ["Date"], now: 1_800_000_000_000 });
});
afterEach(() => vi.useRealTimers());
const pass = (seconds: number) => vi.setSystemTime(Date.now() + seconds * 1000);

/** The screen, read and left for the probe, which was open before it. */
async function left(path: Screen): Promise<void> {
  await open("/probe/?of=mine");
  window.history.pushState(null, "", addressOf(path));
  await rested();
  expect(main()).toContain(SAID[path]);
  await step("back");
  expect(main()).toContain("probe is told");
}

/** Back on it, outside of React's test mode, which does at once what a browser does after it has painted. */
async function backOnIt(path: Screen): Promise<readonly string[]> {
  const said = saying();
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", false);
  window.history.forward();
  await vi.waitFor(() => {
    expect(`${window.location.pathname}${window.location.search}`).toBe(addressOf(path));
    expect(main()).not.toContain("probe is told");
  });
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  return said.filter((text) => !text.includes("probe is told"));
}

describe.runIf(KEPT.length > 0)("a screen that was open before", () => {
  it.each(KEPT)("is there in its first drawing, as old as it says, before the Mac has answered: /%s", async (path) => {
    mac.age = 11;
    await left(path);
    pass(60);
    mac.waits = NEVER;
    const [first] = await backOnIt(path);
    expect(first).toContain(SAID[path]);
    const [word, seconds] = /(Live|Stale), updated (\d+) s ago/.exec(first ?? "")?.slice(1) ?? [];
    expect(word).toBe("Stale");
    expect(Number(seconds)).toBeGreaterThanOrEqual(71);
    await rested();
    expect(main()).toContain(SAID[path]);
  });
  it.each(KEPT)("is drawn once for that and not again when the time is known: /%s", async (path) => {
    await left(path);
    mac.waits = NEVER;
    const painted = await backOnIt(path);
    const texts = new Set(painted.map((text) => text.slice(text.indexOf("Settings"))));
    expect([...texts]).toHaveLength(1);
  });
  it.each(KEPT)("is young again with the new answer: /%s", async (path) => {
    mac.age = 11;
    await left(path);
    pass(60);
    mac.age = 2;
    // What the Mac says of itself is as old by now, and is asked for again when somebody is back.
    window.dispatchEvent(new Event("online"));
    await rested();
    await step("forward");
    expect(main()).toContain(SAID[path]);
    expect(Number(header()[1])).toBeLessThanOrEqual(3);
  });
  it.each(KEPT)("is empty until the Mac has answered where something was done since: /%s", async (path) => {
    await left(path);
    await tap(["button", "Do something"]);
    mac.waits = NEVER;
    for (const text of await backOnIt(path)) expect(text).not.toContain(SAID[path]);
  });
  it.each(KEPT)("is empty where that was more than ten minutes ago: /%s", async (path) => {
    await left(path);
    pass(601);
    mac.waits = NEVER;
    for (const text of await backOnIt(path)) expect(text).not.toContain(SAID[path]);
  });
  it.each(KEPT)("is empty where only the header was told that this device is not trusted any more: /%s", async (path) => {
    await left(path);
    mac.refusesItself = 401;
    window.dispatchEvent(new Event("online"));
    await rested();
    mac.waits = NEVER;
    for (const text of await backOnIt(path)) expect(text).not.toContain(SAID[path]);
  });
  it.each(KEPT)("is empty where a picture was refused since this device is not trusted any more: /%s", async (path) => {
    await left(path);
    mac.refuses = 401;
    await tap(["button", "Look at a picture"]);
    mac.refuses = null;
    mac.waits = NEVER;
    for (const text of await backOnIt(path)) expect(text).not.toContain(SAID[path]);
  });
  it.each(KEPT)("goes while it is open where only the header is told so, and its own read gets no answer: /%s", async (path) => {
    await left(path);
    mac.waits = NEVER;
    await step("forward");
    expect(main()).toContain(SAID[path]);
    mac.refusesItself = 401;
    window.dispatchEvent(new Event("online"));
    await rested();
    expect(main()).not.toContain(SAID[path]);
  });
  it.each(KEPT.flatMap((path) => [401, 403, 404].map((status) => [path, status] as const)))("goes where the Mac refuses it, or does not trust the device any more: /%s, %s", async (path, status) => {
    await left(path);
    mac.refuses = status;
    await step("forward");
    expect(main()).not.toContain(SAID[path]);
    // And it is not there the next time either.
    await step("back");
    mac.refuses = null;
    mac.waits = NEVER;
    for (const text of await backOnIt(path)) expect(text).not.toContain(SAID[path]);
  });
});

describe.runIf(LET_GO.length > 0)("a screen that is not kept", () => {
  it.each(LET_GO)("says nothing of what it showed until the Mac has: /%s", async (path) => {
    await left(path);
    mac.waits = NEVER;
    for (const text of await backOnIt(path)) expect(text).not.toContain(SAID[path]);
    expect(main()).not.toContain(SAID[path]);
  });
  it.each(LET_GO)("and nothing where its answer came when another screen was open: /%s", async (path) => {
    let come: () => void = () => undefined;
    await open("/probe/?of=mine");
    mac.waits = new Promise((then) => (come = then));
    window.history.pushState(null, "", addressOf(path));
    await rested();
    await step("back");
    come();
    await rested();
    mac.waits = NEVER;
    for (const text of await backOnIt(path)) expect(text).not.toContain(SAID[path]);
  });
});

describe("the page of a screen", () => {
  const told = () => [...new Set(router.prefetch.mock.calls.map(([address]) => address))];
  it.each(THERE)("is kept by the router from its first opening, by its whole address, and no other is fetched: /%s", async (path) => {
    await left(path);
    expect(told()).toEqual(["/probe/?of=mine", addressOf(path)]);
  });
  it("is kept where the app was opened at it, too, and not again for what the screen then writes into its address", async () => {
    await open("/probe/?of=mine");
    // A sheet, a word that is searched for: the page is open already.
    await tap(["button", "More"]);
    window.history.replaceState(null, "", "/probe/?of=mine&more=abcd");
    await rested();
    expect(told()).toEqual(["/probe/?of=mine"]);
  });
  it("is kept where a screen leads to itself, as from one question to the next", async () => {
    await open("/probe/?of=mine");
    await tap(["button", "To the next"]);
    await tap(["button", "More"]);
    expect(told()).toEqual(["/probe/?of=mine", "/probe/?of=next"]);
  });
});

describe("what is kept", () => {
  it.runIf(has(""))("comes in too where its screen was closed before it was there", async () => {
    let come: () => void = () => undefined;
    await open("/probe/?of=mine");
    mac.waits = new Promise((then) => (come = then));
    window.history.pushState(null, "", "/");
    await rested();
    await step("back");
    come();
    await rested();
    mac.waits = NEVER;
    const [first] = await backOnIt("");
    expect(first).toContain(SAID[""]);
  });
  it.runIf(has(""))("is a stop's sheet too, over the lines", async () => {
    await open();
    await tap(["button", /Still to come, next/]);
    const sheet = () => document.querySelector("dialog")?.textContent ?? "";
    expect(sheet()).toContain("Its sheet is read.");
    await tap(["button", "Close"]);
    expect(sheet()).toBe("");
    mac.waits = NEVER;
    const said: string[] = [];
    const watching = new MutationObserver(() => said.push(sheet()));
    watching.observe(document.body, { subtree: true, childList: true, characterData: true });
    await step("forward");
    watching.disconnect();
    expect(said.find((text) => text !== "")).toContain("Its sheet is read.");
  });
  it.runIf(KEPT.length > 0)("is in no store of the browser", async () => {
    for (const path of KEPT) {
      await left(path);
      cleanup();
      expect(`${JSON.stringify({ ...sessionStorage })} ${JSON.stringify({ ...localStorage })}`).not.toContain(SAID[path]);
    }
  });
});
