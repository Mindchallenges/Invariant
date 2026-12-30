import { act, fireEvent, render, screen } from "@testing-library/react";
import type { ReactNode } from "react";
import { afterEach, beforeEach, onTestFinished, vi } from "vitest";
import { Frame } from "../src/app/Frame";
import Page, { generateStaticParams } from "../src/app/[[...screen]]/page";
import { contributionsOf, installedOf, tabsOf } from "../src/app/pages";
import { registry } from "../src/plugins/registry";
import { Routed, openAt } from "./a-router";
import { aWholeMac } from "./a-whole-mac";

/**
 * The whole app as a phone has it, over a Mac that answers every screen. A test file that
 * uses it puts `a-router` in the place of Next.js's own first (`vi.mock`), and the probe
 * beside the real plug-ins.
 */

export const PROBE = "oracle-probe";
export const plugins = installedOf(registry);
const [tabs, installed] = [tabsOf(plugins), contributionsOf(plugins)];

/** The exported pages: each made once, by the route itself, and never again on a move. */
const pages: ReadonlyMap<string, ReactNode> = new Map(
  await Promise.all(
    generateStaticParams().map(async (params) => [params.screen.join("/"), await Page({ params: Promise.resolve(params) })] as const),
  ),
);

/** The Mac of the test that runs. */
export let mac: ReturnType<typeof aWholeMac>;

beforeEach(() => {
  mac = aWholeMac();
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
export const rested = () =>
  act(async () => {
    for (let turn = 0; turn < 5; turn += 1) await new Promise((then) => setTimeout(then));
  });

const app = () => <Routed pages={pages} around={(page) => <Frame tabs={tabs} installed={installed}>{page}</Frame>} />;

/** The app as a phone has it, opened at an address. */
export async function open(address = "/") {
  openAt(address);
  const drawn = render(app());
  await rested();
  return drawn;
}

export type Tap = readonly ["button" | "link", string | RegExp];

export async function tap([role, name]: Tap): Promise<void> {
  fireEvent.click(screen.getByRole(role, { name }));
  await rested();
}

/** Back or Forward, once the browser has made the step. */
export async function step(way: "back" | "forward"): Promise<void> {
  const gone = new Promise((then) => window.addEventListener("popstate", then, { once: true }));
  window.history[way]();
  await act(() => gone);
  await rested();
}

export const at = () => `${window.location.pathname}${window.location.search}`;
export const main = () => screen.getByRole("main").textContent ?? "";
export const dialog = () => screen.queryByRole("dialog");

/** Everything the page said from now on, one entry for each time it could have been painted. */
export function saying(): readonly string[] {
  const said: string[] = [];
  // It is told before the browser paints, however many drawings React made of it.
  const watching = new MutationObserver(() => said.push(document.body.textContent ?? ""));
  watching.observe(document.body, { subtree: true, childList: true, characterData: true });
  onTestFinished(() => watching.disconnect());
  return said;
}

/** What each screen shows once it was told its own query, and read by it. */
export const SHOWS = {
  "": "Billing asks for your sign-off.",
  project: "Add a task",
  suggestions: "None of them starts unless you take it",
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

export type Screen = keyof typeof SHOWS;

/** Whether a screen is there: where a plug-in is left out, its own are not. */
export const has = (screen: Screen) =>
  plugins.some(({ id, screens }) => id !== PROBE && screens.some(({ path }) => path === screen));
