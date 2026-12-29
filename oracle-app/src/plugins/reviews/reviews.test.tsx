import { act, fireEvent, screen, within } from "@testing-library/react";
import { describe, expect, it, vi } from "vitest";
import { aHost, remembering } from "../../../tests/a-host";
import { showScreen } from "../../../tests/a-screen";
import { settled } from "../../../tests/hand-clock";
import reviews from ".";
import { type Answer, addressOf } from "../../sdk/entities";
import { getInspections, getLanding, type Inspections, type Landing } from "./entities/contract";
import { NOTHING_SAID, saying, withoutSent } from "./entities/disagreeing";
import { ASKS, BACK, DONE, GONE, ID, LANDINGS, LISTS, PRIVATE, RULE, UNREACHED, UNREAD, good } from "./tests/a-landing";
import { createLanding } from "./use-cases/landing";

const NOTE = "It has two.";
/** The recorded noon, which the ages are counted from. */
const NOON = 1797422400000;
const SCREENS = { screens: ["", "inspections", "landing"], documentBlocks: [], projectSheets: [] };
const LIST = `GET ${addressOf(getInspections)}`;
const one = (id = ID) => `GET ${addressOf(getLanding, {}, { id })}`;
const confirmed = (note: string) => `GET ${addressOf({ path: "/api/v1/confirm" }, {}, { key: BACK ?? "", note })}`;

/** A Mac whose answers a test may change while the screen is open. */
function aMac(answers: Record<string, Answer<unknown>>) {
  const host = { ...aHost(answers), installed: SCREENS };
  return { ...host, clock: { ...host.clock, now: () => NOON + host.clock.now() - 1_000_000 } };
}
const quiet = (then: () => unknown) => act(async () => (then(), await settled()));
const pass = (host: ReturnType<typeof aMac>, seconds = 5) => act(() => host.clock.pass(seconds * 1000));
const list = (answer: Answer<Inspections>) => showScreen(reviews, "inspections", { host: aMac({ [LIST]: answer }) });

async function landing(shown: Landing, more: Record<string, Answer<unknown>> = {}) {
  const answers: Record<string, Answer<unknown>> = {
    [one()]: good(shown),
    [confirmed(NOTE)]: good(ASKS),
    "POST /api/v1/act": good(DONE),
    ...more,
  };
  return { answers, ...(await showScreen(reviews, "landing", { query: { id: ID }, host: aMac(answers) })) };
}

const part = (name: string | RegExp) => within(screen.getByRole("heading", { level: 3, name }).closest("section")!);
const texts = (items: readonly HTMLElement[]) => items.map(({ textContent }) => textContent);
/** The row of a finding, by its house rule's name. */
const row = (name: string) => screen.getByText(name, { selector: "summary *" }).closest("details")!;
const field = (of: HTMLElement) => within(of).getByRole<HTMLInputElement>("textbox", { name: "Disagree? Say why, for the agent", hidden: true });
const button = (of: HTMLElement) => within(of).getByRole<HTMLButtonElement>("button", { name: "Send it back", hidden: true });
const type = (of: HTMLElement, value: string) => quiet(() => fireEvent.change(field(of), { target: { value } }));
const JOB = "Each part has one job";

describe("the list of the landings", () => {
  it("begins with the way back, its name and whether anything is asked", async () => {
    await list(good(LISTS.many));
    expect(screen.getByRole("link", { name: "All lines" }).getAttribute("href")).toBe("/");
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Inspections");
    expect(screen.getByText(LISTS.many.says)).toBeTruthy();
  });
  it("names what is worth a look, a card each, and the whole card leads to it", async () => {
    await list(good(LISTS.many));
    const worth = part("Worth a look, 4");
    const [first] = worth.getAllByRole("listitem");
    expect(first?.textContent).toBe(
      "Billing, 2 hours agoRound the sumsLanded with 1 fail“A new test fails first” was not met. You gave “Each screen says what is asked” a one-time pass.",
    );
    expect(within(first!).getByRole("link", { name: "Round the sums" }).getAttribute("href")).toBe(`/landing?${new URLSearchParams({ id: ID }).toString()}`);
  });
  it("draws three and opens the rest in place, where the keyboard goes on", async () => {
    await list(good(LISTS.many));
    const worth = part("Worth a look, 4");
    expect(worth.getAllByRole("link")).toHaveLength(3);
    await quiet(() => fireEvent.click(worth.getByRole("button", { name: "1 more" })));
    expect(worth.getAllByRole("link")).toHaveLength(4);
    expect(worth.queryByRole("button")).toBeNull();
    expect(document.activeElement?.textContent).toContain("You let it go past a checkpoint.");
  });
  it("counts the rest by its days, and each opens to its landings", async () => {
    await list(good(LISTS.many));
    const clear = part("All clear, 4");
    const rows = [...document.querySelectorAll("details > summary")].map(({ textContent }) => textContent);
    expect(rows.slice(0, 3)).toEqual(["Today1 landing, a pass", "Yesterday2 landings, 1 with no rule to judge", "Last week1 landing, a pass"]);
    const today = clear.getByText("Today").closest("details")!;
    expect(texts(within(today).getAllByRole("listitem", { hidden: true }))).toEqual(["A menu for the shopWebsite, 6 hours ago1 pass, 1 not applicable"]);
    expect(within(today).getByRole("link", { hidden: true }).getAttribute("href")).toContain("/landing?id=");
  });
  it("ends with what the numbers leave out, and for how long landings are kept", async () => {
    await list(good(LISTS.many));
    for (const note of [...LISTS.many.notes, LISTS.many.kept!]) expect(screen.getByText(note)).toBeTruthy();
    expect(LISTS.many.notes).toHaveLength(4);
    expect(screen.getByText("Technical details").closest("details")?.textContent).toContain("Why, of Gone");
  });
  it("draws no part with nothing in it", async () => {
    await list(good(LISTS.none));
    expect(screen.queryAllByRole("heading", { level: 3 })).toEqual([]);
    expect(screen.getByText(LISTS.none.says)).toBeTruthy();
    expect(screen.getByText(LISTS.none.kept!)).toBeTruthy();
    // By what that is set, and no reason why something cannot be read.
    expect(screen.getByText("Technical details").closest("details")?.querySelectorAll("dt")).toHaveLength(1);
  });
  it("leaves out only the part with nothing in it", async () => {
    await list(good(LISTS.quiet));
    expect(texts(screen.getAllByRole("heading", { level: 3 }))).toEqual(["All clear, 1"]);
  });
  it("says once that nothing can be read, and why behind its own row", async () => {
    await list(good(LISTS.unread));
    expect(screen.getAllByText(/cannot be read now/)).toHaveLength(1);
    expect(screen.queryAllByRole("heading", { level: 3 })).toEqual([]);
    expect(screen.getByText("Technical details").closest("details")?.textContent).toContain("Why, of Billing");
  });
  it("says that it reads, that the Mac does not answer, and keeps what it read", async () => {
    const answers: Record<string, Answer<unknown>> = {};
    const { host } = await showScreen(reviews, "inspections", { host: aMac(answers) });
    expect(screen.getByRole("status").textContent).toBe("The Mac did not answer. Trying again.");
    answers[LIST] = good(LISTS.quiet);
    await pass(host, 10);
    expect(screen.queryByRole("status")).toBeNull();
    answers[LIST] = UNREACHED;
    await pass(host);
    expect(screen.getByText(LISTS.quiet.says)).toBeTruthy();
    expect(screen.queryByRole("status")).toBeNull();
  });
  it("reads before the first answer is there", async () => {
    const at = aMac({});
    const host = { ...at, reader: remembering({ read: () => new Promise<never>(() => undefined) }, at.clock) };
    await showScreen(reviews, "inspections", { host });
    expect(screen.getByRole("status").textContent).toBe("Reading…");
  });
});

describe("one landing", () => {
  it("begins with the way back, whose it is and when it landed, and that nothing is asked", async () => {
    await landing(LANDINGS.whole);
    expect(screen.getByRole("link", { name: "Inspections" }).getAttribute("href")).toBe("/inspections");
    expect(screen.getByText("Billing").closest("p")?.textContent).toBe("Billing, landed 2 hours ago");
    expect(screen.getByRole("heading", { level: 2 }).textContent).toBe("Round the sums");
    expect(screen.getByText(LANDINGS.whole.says)).toBeTruthy();
  });
  it("says how many stand how, and what let it land beside that", async () => {
    await landing(LANDINGS.whole);
    expect(texts(within(screen.getByRole("list", { name: "How it was judged" })).getAllByRole("listitem"))).toEqual(["1 fail", "5 pass", "1 not applicable"]);
    expect(screen.getByText("You gave “Each screen says what is asked” a one-time pass.")).toBeTruthy();
  });
  it("has what did not pass open, with why it cannot be sent back and nothing to tap", async () => {
    await landing(LANDINGS.whole);
    const failed = part("Did not pass, 1");
    expect(texts(failed.getAllByRole("listitem"))).toEqual([
      "A new test fails first FailFound: “The test came after the code.”An agent inspected it.A fail cannot be sent back: it already stands against the work.",
    ]);
    expect(failed.queryByRole("button")).toBeNull();
    expect(failed.queryByRole("textbox")).toBeNull();
  });
  it("has three of what passed, a row each, and the rest behind one more", async () => {
    await landing(LANDINGS.whole);
    const all = part("Passed, 5");
    const rows = () => all.getAllByRole("listitem");
    expect(rows()).toHaveLength(4);
    expect(row(JOB).querySelector("summary")?.textContent).toBe(`${JOB}Pass`);
    expect(row(JOB).open).toBe(false);
    await quiet(() => fireEvent.click(all.getByRole("button", { name: "2 more" })));
    expect(rows()).toHaveLength(5);
  });
  it("opens one with what was found and who inspected it, then the field", async () => {
    await landing(LANDINGS.whole);
    const opened = row(JOB);
    for (const said of ["Found: “Each screen has one job.”", "An agent inspected it.", LANDINGS.whole.sends]) {
      expect(within(opened).getByText(said)).toBeTruthy();
    }
    expect(field(opened).maxLength).toBe(280);
    expect(within(opened).getByText("1 to 280 letters.")).toBeTruthy();
    expect(button(opened).disabled).toBe(true);
  });
  it("says how one stood before", async () => {
    await landing(LANDINGS.whole);
    expect(within(row("No sum is a float")).getByText("It was inspected once more since: fail before.")).toBeTruthy();
  });
  it("says why a house rule does not apply, under its name", async () => {
    await landing(LANDINGS.whole);
    expect(row("A new screen is drawn first").querySelector("summary")?.textContent).toBe(
      "A new screen is drawn firstIt does not apply here: no new screen.Not applicable",
    );
    expect(button(row("A new screen is drawn first"))).toBeTruthy();
  });
  it("has the commit, the task and what is technical of each finding at its end", async () => {
    await landing(LANDINGS.whole);
    const all = screen.getByText("Technical details").closest("details")!;
    for (const name of ["Commit", "Task", `${JOB}, house rule`, `${JOB}, inspected by`]) expect(within(all).getByText(name)).toBeTruthy();
    expect(within(all).getAllByText("guideline-judge on model-x").length).toBeGreaterThan(1);
  });
  it("has no part where no house rule applied", async () => {
    await landing(LANDINGS.bare);
    expect(screen.queryAllByRole("heading", { level: 3 })).toEqual([]);
    expect(screen.queryByRole("list")).toBeNull();
    expect(screen.getByText(LANDINGS.bare.says)).toBeTruthy();
  });
  it("offers nothing where the project keeps no backlog", async () => {
    await landing(LANDINGS.no_backlog);
    expect(within(row(JOB)).getByText("Billing keeps no backlog, so nothing can be sent back from here.")).toBeTruthy();
    expect(screen.queryByRole("textbox", { hidden: true })).toBeNull();
  });
  it("says what is missing in it", async () => {
    const note = "The house rules of Billing cannot be read, so its findings go without their names.";
    await landing({ ...LANDINGS.whole, notes: [note] });
    expect(screen.getByText(note)).toBeTruthy();
  });
  it("shows nothing of one that is not kept any more, and keeps one that cannot be read now", async () => {
    const { answers, host } = await landing(LANDINGS.whole);
    answers[one()] = UNREAD;
    await pass(host);
    expect(screen.getByRole("status").textContent).toBe("What was found on it cannot be read now. Oracle asks again by itself.");
    expect(screen.getByRole("heading", { level: 2 })).toBeTruthy();
    answers[one()] = GONE;
    await pass(host, 10);
    expect(screen.getByRole("status").textContent).toBe("This landing is not kept any more. No calls for you here.");
    expect(screen.queryByRole("heading", { level: 2 })).toBeNull();
    expect(screen.getByRole("link", { name: "Inspections" })).toBeTruthy();
  });
  it("asks for one that the address does not name, and is told", async () => {
    await showScreen(reviews, "landing", { host: aMac({ [one("")]: GONE }) });
    expect(screen.getByRole("status").textContent).toContain("not kept any more");
  });
});

describe("a finding sent back", () => {
  it("is asked about on the host's sheet with the note, and nothing runs before that", async () => {
    const { host } = await landing(LANDINGS.whole);
    await type(row(JOB), "   ");
    expect(button(row(JOB)).disabled).toBe(true);
    await type(row(JOB), `  ${NOTE} `);
    await quiet(() => fireEvent.click(button(row(JOB))));
    expect(host.actions.state()).toMatchObject({ step: "asked", confirm: { title: "Send “Each part has one job” back?", run: "Send it back" } });
    expect(host.sent).toEqual([]);
  });
  it("sends nothing for an empty field, however it is asked", async () => {
    const { host } = await landing(LANDINGS.whole);
    await quiet(() => fireEvent.submit(field(row(JOB)).closest("form")!));
    expect(host.actions.state().step).toBe("none");
  });
  it("says so once it is done, and the note is gone from its field", async () => {
    const { answers, host } = await landing(LANDINGS.whole);
    await type(row(JOB), NOTE);
    await quiet(() => fireEvent.click(button(row(JOB))));
    answers[one()] = good(LANDINGS.back);
    await quiet(() => host.actions.run());
    expect(host.sent).toEqual([{ address: "/api/v1/act", body: { key: BACK, nonce: ASKS.nonce } }]);
    expect(row(JOB).querySelector("summary")?.textContent).toBe(`${JOB}Sent back`);
    expect(within(row(JOB)).getByText("You sent it back. Its follow-up is not done yet.")).toBeTruthy();
    expect(within(row(JOB)).queryByRole("textbox", { hidden: true })).toBeNull();
    expect(screen.getByText(LANDINGS.back.says)).toBeTruthy();
    // Once its follow-up has landed it can be sent back anew, and nothing is typed.
    answers[one()] = good(LANDINGS.whole);
    await pass(host);
    expect(field(row(JOB)).value).toBe("");
  });
  it("keeps the note over a refusal and over the way back, and in no store of the browser", async () => {
    const { host } = await landing(LANDINGS.whole, { [confirmed("It is private.")]: good(PRIVATE) });
    await type(row(JOB), "It is private.");
    expect(host.busy.held()).toBe(true);
    await quiet(() => fireEvent.click(button(row(JOB))));
    expect(host.actions.state()).toMatchObject({ confirm: { nonce: null, refused: "Something private is in your note. Write it without." } });
    await quiet(() => host.actions.dismiss());
    await pass(host);
    expect(field(row(JOB)).value).toBe("It is private.");
    expect(JSON.stringify({ ...localStorage, ...sessionStorage })).not.toContain("private");
    expect(window.location.search).not.toContain("private");
  });
  it("keeps the note where it did not work", async () => {
    const failed = { ...DONE, ok: false, headline: "It was not sent back" };
    const { host } = await landing(LANDINGS.whole, { "POST /api/v1/act": good(failed) });
    await type(row(JOB), NOTE);
    await quiet(() => fireEvent.click(button(row(JOB))));
    await quiet(() => host.actions.run());
    expect(host.actions.state()).toMatchObject({ step: "done", again: true });
    expect(field(row(JOB)).value).toBe(NOTE);
  });
  it("has the keyboard on the screen after the sheet, where its button is gone", async () => {
    const { answers, host } = await landing(LANDINGS.whole);
    await type(row(JOB), NOTE);
    await quiet(() => fireEvent.click(button(row(JOB))));
    answers[one()] = good(LANDINGS.back);
    await quiet(() => host.actions.run());
    await quiet(() => host.actions.dismiss());
    expect(document.activeElement?.tagName).toBe("ARTICLE");
  });
  it("begins another landing with nothing typed", async () => {
    const other = "/k/Billing|s2";
    const { host } = await landing(LANDINGS.whole, { [one(other)]: good({ ...LANDINGS.whole, landing: other }) });
    await type(row(JOB), NOTE);
    await quiet(() => host.here.push({ id: other }));
    expect(field(row(JOB)).value).toBe("");
  });
});

describe("what is typed about which finding", () => {
  it("goes with the finding that was sent back, and with no other", () => {
    const said = saying(saying(NOTHING_SAID, RULE, NOTE), "code.names", "Too short.");
    expect(withoutSent(said, LANDINGS.back)).toEqual({ "code.names": "Too short." });
    expect(withoutSent(said, LANDINGS.whole)).toBe(said);
  });
  it("is not brought back by an older answer, and a read that was under way is followed by one more", async () => {
    const waits: ((answer: Answer<Landing>) => void)[] = [];
    const read = vi.fn(() => new Promise<Answer<Landing>>((done) => waits.push(done)));
    const { clock } = aHost();
    const reading = createLanding(remembering({ read } as never, clock), clock, ID);
    reading.start();
    reading.say(RULE, NOTE);
    const again = reading.again();
    waits.shift()!(good(LANDINGS.whole));
    await settled();
    expect(reading.state()).toMatchObject({ said: { [RULE]: NOTE } });
    expect(read).toHaveBeenCalledTimes(2);
    waits.shift()!(good(LANDINGS.back));
    await again;
    expect(reading.state().said).toEqual({});
    const later = reading.again();
    waits.shift()!(good(LANDINGS.whole));
    await later;
    expect(read).toHaveBeenCalledTimes(3);
    expect(reading.state().said).toEqual({});
    reading.stop();
  });
});
