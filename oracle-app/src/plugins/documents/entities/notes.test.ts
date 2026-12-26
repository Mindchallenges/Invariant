import { describe, expect, it } from "vitest";
import { block, need, node, page, paragraph, part } from "../tests/a-library";
import { PAGE, STATES, note, notes, sent, told } from "../tests/a-notebook";
import type { NodeRead } from "./contract";
import { type Draft, keepingOf, textOf } from "./keeping";
import { isStuck, pauseOf, wasLookedAt } from "./note";
import { type Section, isAt, plainOf, sentenceOf, shortened, topOf } from "./section";

const section = (place: string, more: Partial<Section> = {}): Section => ({ places: [place], need: null, heading: place, isTop: false, ...more });
const parts = (...nodes: NodeRead[]) => [part(0, nodes.map((one) => block(one)))];

describe("where a note stands", () => {
  it("is at any name of its section, and on top where that is gone", () => {
    const tokens = section("tokens", { places: ["tokens", "id1"] });
    const top = topOf(PAGE, [PAGE.shown]);
    expect([isAt(tokens, "id1"), isAt(tokens, "keys"), isAt(tokens, null)]).toEqual([true, false, false]);
    expect(top).toEqual({ places: ["doors"], need: null, heading: "One bill a month", isTop: true });
    expect(isAt(top, null)).toBe(true);
  });
  it("is the title for a need the page is about, which has no heading of its own", () => {
    const about = node("section", [node("need", [paragraph("Because. And so.")], { need: "D_1", places: "D_1" })]);
    const shown = part(0, [block(node("heading", "ADR-1: One bill", { level: "1", places: "adr one" })), block(about)], { needs: { D_1: need("D_1") } });
    const top = topOf(page({ title: "ADR-1: One bill", shown }), [shown]);
    expect(top).toMatchObject({ places: ["D_1", "adr", "one"], need: "D_1" });
    expect(sentenceOf([shown], top, 300)).toBe("Because.");
  });
  it("is known by the page's own contents while its beginning is not here", () => {
    expect(topOf(PAGE, [part(7, [block(paragraph("far down"))])]).places).toEqual(["doors"]);
    expect(topOf(page(), []).places).toEqual([]);
  });
});

describe("the sentence a note is about", () => {
  it("is the first one of the section", () => {
    expect(sentenceOf([PAGE.shown], section("tokens"), 300)).toBe("A token opens one door.");
    expect(sentenceOf([PAGE.shown], section("D_1"), 300)).toBe("A bill has one date.");
    expect(sentenceOf(parts(paragraph("No title. At all.")), section("", { places: [], isTop: true }), 300)).toBe("No title.");
  });
  it("is found inside what only holds it, past a line that stands as a title", () => {
    const list = node("list", [node("item", [paragraph("One item. More.")])]);
    expect(sentenceOf(parts(node("heading", "A", { places: "a" }), paragraph("Rule", { title: "yes" }), list), section("a"), 300)).toBe("One item.");
    expect(sentenceOf(parts(node("heading", "A", { places: "a" }), node("list", [node("item", [node("strong", "Bold"), node("text", " words.")])])), section("a"), 300)).toBe("Bold words.");
  });
  it("is none where the section begins with a drawing, a table or another heading, or is not here", () => {
    expect(sentenceOf([PAGE.shown], section("keys"), 300)).toBe("");
    for (const kind of ["diagram", "heading", "code"]) {
      expect(sentenceOf(parts(node("heading", "A", { places: "a" }), node(kind, "x"), paragraph("Late.")), section("a"), 300)).toBe("");
    }
    expect(sentenceOf(parts(node("heading", "A", { places: "a" })), section("a"), 300)).toBe("");
    expect(sentenceOf([PAGE.shown], section("elsewhere"), 300)).toBe("");
    expect(sentenceOf(parts(node("heading", "A", { places: "a" }), node("paragraph", [node("image", "a picture")])), section("a"), 300)).toBe("");
  });
  it("is at most as long as the Mac takes", () => {
    expect(shortened("one two  three", 8)).toBe("one two…");
    expect(shortened(" one\ntwo ", 8)).toBe("one two");
    expect(plainOf(node("paragraph", [node("text", "a"), node("break"), node("strong", "b")]))).toBe("a b");
  });
});

describe("how a note stands", () => {
  it("counts as not sorted where it was stopped or cannot be handed over, and not where it calls for the user", () => {
    const [held, off, sorting] = [note("a", { tone: "warn" }), note("b", { may: ["change", "try", "take_back"] }), note("c", { tone: "warn", may: [] })];
    expect([held, off, sorting, note("d")].map(isStuck)).toEqual([true, true, false, false]);
  });
  it("was looked at where no item came of it", () => {
    expect(wasLookedAt(note("a", { open: false }))).toBe(true);
    expect(wasLookedAt(note("a"))).toBe(false);
    expect(wasLookedAt(note("a", { may: ["change", "try", "take_back"] }))).toBe(false);
  });
  it("is looked at each ten seconds while one is on its way, else each minute", () => {
    expect(pauseOf(notes(), 0)).toBe(60_000);
    expect(pauseOf(notes({ notes: [note("a", { open: false })] }), 0)).toBe(60_000);
    const often = (Object.keys(STATES) as (keyof typeof STATES)[]).filter((name) => pauseOf(notes({ notes: [STATES[name]] }), 0) === 10_000);
    expect(often).toEqual([
      "kept", "held", "sorting_calls", "sorting_lost", "sorting", "sorting_reopens", "paused", "paused_by_hand", "by_hand", "line_held", "line_held_by_the_budget",
      "line_held_by_starts", "waits_for_something", "others_first", "one_first", "beside", "comes_next", "soon", "line_unread", "not_seen_yet",
    ]);
  });
  it("is looked at sooner while a message goes out", () => {
    const pause = (...all: Parameters<typeof told>[0][]) => pauseOf(notes({ told: all.map((one) => told(one)) }), 1_000_000);
    expect(pause(sent("held"))).toBe(5500);
    expect(pause(sent("held", { until: 3 }))).toBe(500);
    expect(pause(sent("held", { until: null }))).toBe(2000);
    expect(pause(sent("typed"))).toBe(2000);
    expect(pause(sent("queued"))).toBe(10_000);
    expect(pause(sent("delivered"), sent("refused"))).toBe(60_000);
  });
});

describe("what is kept of a sheet", () => {
  const draft: Draft = { once: "n1", onceTold: "n2", note: null, again: null, project: "billing", page: "bill", place: "tokens", need: null, heading: "Tokens", quote: "", words: "So" };
  it("comes back as it was", () => {
    const keeping = { drafts: [draft], open: "n1", sendings: [{ id: "m1", project: "billing", page: "bill", draft, isReplaced: false }] };
    expect(keepingOf(textOf(keeping))).toEqual(keeping);
  });
  it("is nothing where nothing is typed, or another page kept it otherwise", () => {
    const nothing = { drafts: [], open: null, sendings: [] };
    expect(textOf(nothing)).toBeNull();
    for (const text of [null, "{", "3", "{}", '{"drafts":3,"sendings":[]}']) expect(keepingOf(text)).toEqual(nothing);
    expect(keepingOf(JSON.stringify({ drafts: [{ ...draft, once: 3 }, null, draft], open: 3, sendings: [{ id: "m1" }] }))).toEqual({ ...nothing, drafts: [draft] });
  });
  it("is the last twenty", () => {
    const many = Array.from({ length: 21 }, (_, at) => ({ ...draft, once: `${at}` }));
    expect(keepingOf(textOf({ drafts: many, open: null, sendings: [] })).drafts.map(({ once }) => once)).toEqual(many.slice(1).map(({ once }) => once));
  });
});
