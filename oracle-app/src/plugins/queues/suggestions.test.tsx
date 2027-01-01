import { act, cleanup, fireEvent, screen, waitFor, within } from "@testing-library/react";
import { describe, expect, it } from "vitest";
import { aHost } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import queues from ".";
import type { Action } from "./entities/contract";
import { BILLING, at, good, keyOf, lines, project, refused, sheet, suggested, suggestion, suggestions } from "./tests/a-line";

const LIST = at("suggestions", { project: BILLING });
const STOP = at("stop", { key: keyOf("Q5") });
const does = (id: string, words: string): Action => ({ id, words, confirm: id, opens: null, note: null });
const TAKE = does("accept", "Put it on the line");
const START = does("start", "Start it now");
const DISMISS = does("dismiss", "Dismiss");
const offer = (more: Parameters<typeof sheet>[0] = {}) =>
  sheet({
    kind: "offer",
    title: "Send one reminder for each customer",
    stands: "A suggestion: your yes starts it.",
    means: [],
    actions: [TAKE, START, DISMISS],
    suggestion: suggestion(),
    ...more,
  });

/** What the Mac says of an action that is asked about, and how it ends. */
const answers = (key: string, ok = true) => ({
  [at("confirm", { key })]: good({ key, title: "Do it?", sentence: "It is done.", place: "", ends: [], run: "Yes", refused: null, nonce: "n1", expires: null, technical: [] }),
  "POST /api/v1/act": good({ id: "j1", state: "done", ok, headline: ok ? "Done in 1 s" : "It did not work", line: "It is so now.", why: null, output: "", over: null }),
});

const tap = async (name: string | RegExp, within_: HTMLElement = document.body) => {
  fireEvent.click(within(within_).getByRole("button", { name }));
  await act(settled);
};
/** The sheet on top. */
const top = () => screen.getAllByRole("dialog").at(-1) as HTMLElement;
const buttons = (box: HTMLElement) => within(box).getAllByRole("button").map((one) => one.textContent).filter((said) => said !== "");

/** The app as it is built: the list is there wherever the row that leads to it is. */
const installed = { screens: ["", "project", "suggestions"], documentBlocks: [], projectSheets: [] };

async function list(first: unknown = good(suggestions()), more: Record<string, unknown> = {}, query: Record<string, string> = { project: BILLING }) {
  const recorded: Record<string, never> = { [LIST]: first, [STOP]: good(offer()), ...more } as never;
  const host = { ...aHost(recorded), installed };
  await showScreen(queues, "suggestions", { host, query });
  return { host, recorded };
}

describe("the row that counts what is suggested", () => {
  const LINES = at("lines");
  const of = (query: Record<string, string>) => `/suggestions?${new URLSearchParams(query).toString()}`;

  it("stands between the calls and the lines, one for each project, and leads to the list", async () => {
    const both = [suggested(), suggested({ project: "/w", name: "Website", tint: 1, says: "1 suggestion", under: "It never starts unless you take it.", opens: { kind: "screen", to: "suggestions", query: { project: "/w" } } })];
    await showScreen(queues, "", { host: { ...aHost({ [LINES]: good(lines({ suggested: both })) } as never), installed } });
    const rows = screen.getAllByRole("link", { name: /suggestion/ });
    expect(rows.map((one) => [one.textContent, one.getAttribute("href")])).toEqual([
      ["Billing: 2 suggestions None starts unless you take it. The oldest is from 5 December.", of({ project: BILLING })],
      ["Website: 1 suggestion It never starts unless you take it.", of({ project: "/w" })],
    ]);
    // It is no call: the screen says so beside it, and the tab does not count it.
    expect(screen.getByText("No calls for you.")).toBeTruthy();
    expect(document.title).not.toContain("(");
    const line = screen.getByRole("region", { name: "Billing" });
    expect(rows[1]?.compareDocumentPosition(line)).toBe(Node.DOCUMENT_POSITION_FOLLOWING);
  });

  it("stands on the project's own screen too, and nowhere without any", async () => {
    const LINE = at("line", { project: BILLING });
    const host = { ...aHost({ [LINE]: good(project({ suggested: suggested() })) } as never), installed };
    await showScreen(queues, "project", { host, query: { project: BILLING } });
    expect(screen.getByRole("link", { name: /2 suggestions/ })).toBeTruthy();
    cleanup();
    await showScreen(queues, "project", { host: aHost({ [LINE]: good(project()) } as never), query: { project: BILLING } });
    expect(screen.queryByRole("link", { name: /suggestion/ })).toBeNull();
  });
});

describe("the list", () => {
  it("says whose they are, how many, that nothing is asked, and has a row for each", async () => {
    await list();
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("2 suggestions");
    expect(screen.getByText("Billing")).toBeTruthy();
    expect(screen.getByText(/^Nothing is asked of you/)).toBeTruthy();
    expect(within(screen.getByRole("list")).getAllByRole("button").map((one) => one.textContent)).toEqual([
      "Send one reminder for each customer Suggested by the backlog, 5 December. 2 others wait for it.",
      "Warn before a rate changes Suggested by “Round the totals”, 9 December.",
    ]);
    expect(screen.getByRole("link", { name: "All lines" }).getAttribute("href")).toBe("/");
    expect(screen.queryByRole("button", { name: /put off/ })).toBeNull();
  });

  it("folds what is put off at its end, and opens it there", async () => {
    const off = [{ key: keyOf("Q7"), title: "Take the old export out", under: "Comes back on 6 January." }];
    await list(good(suggestions({ title: "No suggestions", rows: [], away: "1 put off", put_off: off })));
    expect(screen.queryByText("Take the old export out")).toBeNull();
    expect(screen.getByRole("button", { name: "1 put off" }).getAttribute("aria-expanded")).toBe("false");
    await tap("1 put off");
    expect(screen.getByRole("button", { name: /Take the old export out Comes back on 6 January\./ })).toBeTruthy();
    await tap("1 put off");
    expect(screen.queryByText("Take the old export out")).toBeNull();
  });

  it("says why there is none, and shows the way back where its address names no project", async () => {
    await list(refused("This project is not registered on this Mac any more."));
    expect(screen.getByRole("status").textContent).toContain("not registered");
    cleanup();
    const { host } = await list(good(suggestions()), {}, {});
    expect(screen.getByRole("link", { name: "All lines" })).toBeTruthy();
    expect(screen.queryByRole("heading")).toBeNull();
    expect(host.navigation.instead).not.toHaveBeenCalled();
  });

  it("is read again and again: one that was put off comes back by itself", async () => {
    const { host, recorded } = await list(good(suggestions({ title: "No suggestions", rows: [] })));
    recorded[LIST] = good(suggestions()) as never;
    await act(() => host.clock.pass(5000));
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("2 suggestions");
  });
});

describe("a suggestion, opened", () => {
  const open = async (more: Parameters<typeof offer>[0] = {}, answers: Record<string, unknown> = {}) => {
    const shown = await list(good(suggestions()), { [STOP]: good(offer(more)), ...answers });
    await tap(/^Send one reminder/);
    return shown;
  };

  it("is read whole, with its buttons at the foot in their order", async () => {
    await open();
    expect(window.location.search).toContain("stop=");
    const box = top();
    expect(within(box).getByRole("heading", { level: 2 }).textContent).toBe("Send one reminder for each customer");
    expect(box.textContent).toContain("A suggestion: your yes starts it.");
    expect(within(box).getByText("Put the open invoices into one letter.")).toBeTruthy();
    expect(within(box).getByText("Done when a customer gets one.")).toBeTruthy();
    expect(within(box).getByText("Suggested by the backlog on 5 December.")).toBeTruthy();
    expect(buttons(box)).toEqual(["Put it on the line", "Start it now", "Put it off", "Dismiss"]);
  });

  it("names those that wait for it, and says what else is so", async () => {
    await open({
      means: ["It waits for “Tax table”.", "On the line it starts after that."],
      suggestion: suggestion({ waiting: "2 other suggestions wait for it:", names: ["Show last year’s tax", "Show last year’s tax"] }),
      actions: [TAKE, { id: "design", words: "Read its design", confirm: null, opens: { kind: "screen", to: "project", query: {} }, note: null }],
    });
    const box = top();
    expect(within(box).getByText("2 other suggestions wait for it:")).toBeTruthy();
    expect(within(box).getAllByRole("listitem")).toHaveLength(2);
    expect(within(box).getByText("It waits for “Tax table”. On the line it starts after that.")).toBeTruthy();
    // What only shows something stands with the text.
    expect(buttons(box)).toEqual(["Read its design", "Put it on the line", "Put it off"]);
  });

  it("has the first that is there as its main button", async () => {
    await open({ actions: [does("bring_back", "Bring it back")], suggestion: suggestion({ later: [] }) });
    expect(buttons(top())).toEqual(["Bring it back"]);
    expect(within(top()).getByRole("button", { name: "Bring it back" }).className).toContain("main");
  });

  it("asks until when before it is put off, and then asks the Mac", async () => {
    const { host } = await open({}, answers("put_off_tomorrow"));
    await tap("Put it off");
    expect(within(top()).getByRole("heading", { level: 2 }).textContent).toBe("Put it off until when?");
    expect(buttons(top())).toEqual(["Tomorrow, 1 January", "Until I look for it"]);
    expect(top().textContent).toContain("It stands in the list under “put off”");
    await tap("Close", top());
    expect(within(top()).getByRole("heading", { level: 2 }).textContent).toBe("Send one reminder for each customer");
    await tap("Put it off");
    await tap("Tomorrow, 1 January");
    expect(host.actions.state()).toMatchObject({ step: "asked", confirm: { key: "put_off_tomorrow" } });
  });

  it("asks what becomes of those that wait for it before it is dismissed", async () => {
    const dismissing = {
      says: "“Tax table” is dismissed. 2 other suggestions wait for it:", names: ["Show last year’s tax", "Warn a week before"],
      all: does("dismiss_all", "Dismiss all 3"), one: does("dismiss", "Dismiss only this one"), then: "If you dismiss only this one, the others stay.",
    };
    await open({ actions: [TAKE, START], suggestion: suggestion({ dismissing }) });
    expect(buttons(top())).toEqual(["Put it on the line", "Start it now", "Put it off", "Dismiss"]);
    await tap("Dismiss");
    const box = top();
    expect(within(box).getByRole("heading", { level: 2 }).textContent).toBe("What becomes of those that wait for it?");
    expect(within(box).getAllByRole("listitem").map((one) => one.textContent)).toEqual(dismissing.names);
    expect(buttons(box)).toEqual(["Dismiss all 3", "Dismiss only this one"]);
    expect(within(box).getByText(dismissing.then)).toBeTruthy();
    await tap("Close", box);
    expect(within(top()).getByText("A suggestion: your yes starts it.")).toBeTruthy();
  });
});

describe("once something was asked of the Mac", () => {
  /** Opens it, asks for a time, and gives the yes. */
  async function putOff(ok: boolean) {
    const shown = await list(good(suggestions()), answers("put_off_tomorrow", ok));
    await tap(/^Send one reminder/);
    await tap("Put it off");
    await tap("Tomorrow, 1 January");
    await act(async () => {
      await shown.host.actions.run();
      await settled();
    });
    return shown;
  }

  it("the list stands there again without its sheet, and is read anew", async () => {
    const { host, recorded } = await putOff(true);
    await waitFor(() => expect(screen.queryByRole("dialog")).toBeNull());
    expect(window.location.search).toBe(`?${new URLSearchParams({ project: BILLING }).toString()}`);
    recorded[LIST] = good(suggestions({ title: "1 suggestion", away: "1 put off" })) as never;
    act(() => host.actions.dismiss());
    await act(() => host.clock.pass(5000));
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("1 suggestion");
  });

  it("the suggestion stays open where it failed, and what was asked over it is put away", async () => {
    await putOff(false);
    expect(screen.getAllByRole("dialog")).toHaveLength(1);
    expect(within(top()).getByRole("heading", { level: 2 }).textContent).toBe("Send one reminder for each customer");
  });
});
