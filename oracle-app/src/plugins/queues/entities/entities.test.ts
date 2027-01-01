import { describe, expect, it } from "vitest";
import { end, keyOf, line, run, stop, stops } from "../tests/a-line";
import { type FootButton, besideFoot, footOf, grouped, headOf } from "./acts";
import { isAt, nearEnds, nearestOf, opensAt } from "./geometry";
import { atEnd, joined, lately, middleOf, withMore } from "./kept";
import { LOOKS } from "./marks";
import { acrossTo, downTo } from "./moves";
import { railsOf } from "./rails";
import { tracks } from "./tracks";

const keys = (found: readonly { key: string }[]) => found.map(({ key }) => key.split(":")[1]);

describe("where a line opens", () => {
  it("shows now with one finished stop before it on a phone and three on a Mac", () => {
    expect(opensAt(9, 124, 390)).toBe(8 * 124);
    expect(opensAt(9, 148, 1280)).toBe(6 * 148);
  });
  it("begins at its beginning where there is less before now", () => {
    expect(opensAt(0, 124, 390)).toBe(0);
    expect(opensAt(2, 148, 1280)).toBe(0);
  });
  it("is at now also where the line ends before it could", () => {
    expect(isAt(992, 992, 5000)).toBe(true);
    expect(isAt(300, 992, 300.5)).toBe(true);
    expect(isAt(980, 992, 5000)).toBe(false);
  });
});

describe("the end that is near", () => {
  it("is one that is less than four stops away", () => {
    expect(nearEnds({ offset: 1000, width: 390, whole: 5000, spacing: 124 })).toEqual([]);
    expect(nearEnds({ offset: 480, width: 390, whole: 5000, spacing: 124 })).toEqual(["past"]);
    expect(nearEnds({ offset: 4200, width: 390, whole: 5000, spacing: 124 })).toEqual(["next"]);
    expect(nearEnds({ offset: 0, width: 390, whole: 400, spacing: 124 })).toEqual(["past", "next"]);
  });
});

describe("the stop a reader is held at", () => {
  it("is the one they saw, else the nearest that is still there", () => {
    const before = ["a", "b", "c", "d"];
    expect(nearestOf(before, "b", new Set(["a", "b"]))).toBe("b");
    expect(nearestOf(before, "b", new Set(["c", "a"]))).toBe("c");
    expect(nearestOf(before, "c", new Set(["a"]))).toBe("a");
    expect(nearestOf(before, "c", new Set())).toBeNull();
    expect(nearestOf(before, "x", new Set(["a"]))).toBeNull();
  });
});

describe("what was loaded around a line", () => {
  const middle = line({ past: run(20, 27), now: [stop("Q28", "running")], next: run(29, 36, "ready"), earlier: end(19, "earlier", "Q20"), later: end(9, "more", "Q36") });
  const back = withMore(middleOf(middle), "past", stops(run(1, 19)));
  const both = withMore(back, "next", stops(run(37, 40, "ready"), end(5, "more", "Q40")));

  it("stands before and after the middle", () => {
    expect(keys(back.past)).toHaveLength(27);
    expect(back.earlier).toBeNull();
    expect(keys(both.next).slice(-2)).toEqual(["Q39", "Q40"]);
    expect(atEnd(both, "next")?.count).toBe(5);
    expect(atEnd(both, "past")).toBeNull();
  });
  it("stays when a task has ended and the middle has moved on", () => {
    const now = joined(line({ past: run(21, 28), now: [stop("Q29", "running")], next: run(30, 37, "ready"), earlier: end(20, "earlier", "Q21"), later: end(8, "more", "Q37") }), both);
    expect(keys(now.past)).toEqual(keys(run(1, 28)));
    expect(keys(now.next)).toEqual(keys(run(30, 40)));
    expect(now.earlier).toBeNull();
    expect(now.later?.count).toBe(5);
  });
  it("never holds one task twice, however it was moved", () => {
    const next = [stop("Q40", "ready"), ...run(29, 36, "ready")];
    const now = joined({ ...middle, next, later: end(8, "more", "Q36") }, both);
    expect(keys(now.next)).toEqual(["Q40", ...keys(run(29, 39))]);
  });
  it("is let go where the two no longer meet", () => {
    const far = line({ past: run(90, 97), earlier: end(89, "earlier", "Q90"), next: run(110, 117, "ready"), later: end(3, "more", "Q117") });
    expect(joined(far, both)).toEqual(middleOf(far));
  });
  it("is let go where the newest answer has the whole side", () => {
    const whole = line({ next: [stop("Q29", "ready")] });
    expect(joined(whole, both)).toEqual(middleOf(whole));
    expect(joined(whole, null)).toEqual(middleOf(whole));
  });
  it("counts what is loaded and not drawn", () => {
    const few = lately(middleOf(middle), 3);
    expect(keys(few.shown.past)).toEqual(["Q25", "Q26", "Q27"]);
    expect(few.hidden).toBe(5);
    expect(lately(middleOf(line()), 3)).toEqual({ shown: middleOf(line()), hidden: 0 });
    expect(lately(middleOf(line({ past: [stop("Q1", "finished", { count: 4 }), stop("Q2")] })), 1).hidden).toBe(4);
  });
});

describe("the rail", () => {
  it("is thick behind now, thin before it, and ends with the line", () => {
    const at = (n: number) => railsOf(n, { before: 2, now: 1, after: 2 });
    expect([0, 1, 2, 3, 4].map(at)).toEqual([
      ["none", "thick"], ["thick", "thick"], ["thick", "thin"], ["thin", "thin"], ["thin", "none"],
    ]);
  });
  it("changes at the next stop where nothing is at now", () => {
    expect([0, 1, 2].map((n) => railsOf(n, { before: 1, now: 0, after: 2 }))).toEqual([["none", "thick"], ["thick", "thin"], ["thin", "none"]]);
  });
});

describe("the tracks of a line that splits", () => {
  it("leave the rail in its middle and join it there again", () => {
    const { height, width, rows } = tracks(3);
    expect(height).toBe(144);
    expect(rows).toHaveLength(3);
    expect(rows[1]?.leaves).toBe(`M0 72 C26 72 14 72 ${width} 72`);
    expect(rows[0]?.leaves).toBe(`M0 72 C26 72 14 24 ${width} 24`);
    expect(rows[2]?.joins).toBe(`M0 120 C32 120 20 72 ${width} 72`);
  });
  it("have no most", () => expect(tracks(7).height).toBe(7 * 48));
});

describe("the keys", () => {
  const split = { before: 2, now: 3, after: 2 };
  it("go left and right through a line, and past the tracks", () => {
    expect(acrossTo(1, "ArrowRight", split)).toBe(2);
    expect([2, 3, 4].map((at) => acrossTo(at, "ArrowRight", split))).toEqual([5, 5, 5]);
    expect([2, 3, 4].map((at) => acrossTo(at, "ArrowLeft", split))).toEqual([1, 1, 1]);
    expect(acrossTo(5, "ArrowLeft", split)).toBe(2);
    expect(acrossTo(6, "ArrowLeft", split)).toBe(5);
  });
  it("go up and down through the tracks alone", () => {
    expect(acrossTo(2, "ArrowDown", split)).toBe(3);
    expect(acrossTo(4, "ArrowDown", split)).toBeNull();
    expect(acrossTo(2, "ArrowUp", split)).toBeNull();
    expect(acrossTo(1, "ArrowDown", split)).toBeNull();
    expect(acrossTo(2, "ArrowDown", { before: 2, now: 1, after: 1 })).toBeNull();
  });
  it("stop at the ends, and Home and End go there", () => {
    expect(acrossTo(0, "ArrowLeft", split)).toBeNull();
    expect(acrossTo(6, "ArrowRight", split)).toBeNull();
    expect(acrossTo(0, "ArrowLeft", { before: 0, now: 2, after: 0 })).toBeNull();
    expect(acrossTo(1, "ArrowRight", { before: 0, now: 2, after: 0 })).toBeNull();
    expect([acrossTo(3, "Home", split), acrossTo(3, "End", split), acrossTo(3, "a", split)]).toEqual([0, 6, null]);
  });
  it("go up and down where the stops stand under each other", () => {
    expect([downTo(1, "ArrowDown", 3), downTo(2, "ArrowDown", 3), downTo(0, "ArrowUp", 3), downTo(1, "ArrowUp", 3)]).toEqual([2, null, null, 0]);
    expect([downTo(1, "Home", 3), downTo(1, "End", 3), downTo(1, "ArrowLeft", 3)]).toEqual([0, 2, null]);
  });
});

describe("a stop's look", () => {
  it("has a mark for every kind, and only one that is the current step", () => {
    expect(Object.values(LOOKS).filter(({ current }) => current)).toEqual([LOOKS.running]);
    expect(LOOKS.asks).toEqual({ mark: "call", strong: true, tone: "warn", current: false });
  });
  it("tells the ways a task can stand by more than a colour", () => {
    // Three share the square, since all three stand still until the user acts.
    const marks = Object.values(LOOKS).map(({ mark }) => mark);
    expect(new Set(marks).size).toBe(marks.length - 2);
  });
});

describe("a card's words", () => {
  const head = (says: string, name: string | null = "Billing") => headOf({ kind: "never", name, says });
  it("begin with whose they are", () => {
    expect(head("Billing asks: which one?")).toEqual(["Billing asks:", " which one?"]);
    expect(head("7 tasks are cut off.")).toEqual(["Billing:", " 7 tasks are cut off."]);
    expect(head("Billing cannot be read on the Mac.")).toEqual(["Billing", " cannot be read on the Mac."]);
    expect(head("Billings are cut off.")).toEqual(["Billing:", " Billings are cut off."]);
    expect(head("Billing cannot be read. Look at this: that.")).toEqual(["Billing", " cannot be read. Look at this: that."]);
    expect(head("This week's budget cannot be read.", null)).toEqual([null, "This week's budget cannot be read."]);
  });
  it("are its whole first sentence where that says how much is free", () => {
    const says = "Only 44 GB are free on the Mac.";
    expect(headOf({ kind: "space", name: null, says })).toEqual([says, ""]);
  });
});

describe("the actions of a sheet", () => {
  const act = (id: string) => ({ id, words: id, confirm: id, opens: null, note: null });
  it("stand one under the other, and moving up and down beside each other", () => {
    const rows = grouped(["first", "move_up", "move_down", "remove"].map(act));
    expect(rows.map((row) => row.map(({ id }) => id))).toEqual([["first"], ["move_up", "move_down"], ["remove"]]);
    expect(grouped([act("move_down")])).toHaveLength(1);
    expect(keyOf("Q1")).toContain("stop:");
  });
});

describe("the foot of a suggestion", () => {
  const does = (id: string) => ({ id, words: id, confirm: id, opens: null, note: null });
  const said = (rows: readonly (readonly FootButton[])[]) => rows.map((row) => row.map((one) => (typeof one === "string" ? one : one.id)));

  it("has taking it, then starting it and putting it off, then dismissing it", () => {
    const all = ["design", "accept", "start", "dismiss"].map(does);
    expect(said(footOf(all, new Set(["later"])))).toEqual([["accept"], ["start", "later"], ["dismiss"]]);
    expect(besideFoot(all).map(({ id }) => id)).toEqual(["design"]);
  });
  it("asks in the button's place, and has no row there is nothing for", () => {
    expect(said(footOf([does("start_item"), does("bring_back")], new Set(["dismissing"])))).toEqual([["start_item", "bring_back"], ["dismissing"]]);
    expect(footOf([], new Set())).toEqual([]);
  });
});
