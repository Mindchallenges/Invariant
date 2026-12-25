import { describe, expect, it } from "vitest";
import { ONE_QUESTION, PERMIT, TWO_QUESTIONS, agent, conversation, sent, steps, you } from "../tests/a-task";
import { freshPicks, isWhole, picked, repliesOf, wordsOfReplies } from "./answers";
import type { Sent, Turn } from "./contract";
import { type Mine, followed, isUndoable, laidOut, withoutWords } from "./mine";
import { isSameAsk, joined, knownOf, nameOfAsk, withEarlier } from "./talk";

const keys = (turns: readonly Turn[]) => turns.map(({ key }) => key).join(" ");

describe("what is new, joined to what is there", () => {
  const first = joined(null, conversation([], { turns: [you("a", "Go."), steps("b", ["Read x"])], earlier: "a", mark: "m1" }));
  it("begins with all there is", () => {
    expect([keys(first.turns), first.earlier, knownOf(first)]).toEqual(["a b", "a", { after: "b", mark: "m1" }]);
    expect(knownOf(null)).toEqual({});
    expect(knownOf(joined(null, conversation([], { turns: [] })))).toEqual({});
  });
  it("puts what comes in the place of the turn it joins, and of all after it", () => {
    const grown = steps("b", ["Read x", "Ran y"]);
    const next = joined(first, conversation([], { turns: [grown, agent("c", "Done.")], joins: "b", mark: "m2", earlier: "zz", unread: "no" }));
    expect([keys(next.turns), next.turns[1], next.earlier, next.unread, knownOf(next).mark]).toEqual(["a b c", grown, "a", null, "m2"]);
  });
  it("leaves the turns as they are where nothing is new, and takes how things stand", () => {
    const next = joined(first, conversation([], { turns: [], joins: "b", says: "Another line." }));
    expect(next.turns).toBe(first.turns);
    expect(next.now.says).toBe("Another line.");
  });
  it("starts over where the place is not known any more", () => {
    const next = joined(first, conversation([], { turns: [you("x", "New.")], joins: null, earlier: "x", unread: "why" }));
    expect([keys(next.turns), next.earlier, next.unread]).toEqual(["x", "x", "why"]);
  });
  it("puts what was before in front, once", () => {
    const more = withEarlier(first, { turns: [you("y", "Hello."), you("a", "Go.")], earlier: "y", unread: null });
    expect([keys(more.turns), more.earlier]).toEqual(["y a b", "y"]);
    const end = withEarlier(more, { turns: [], earlier: null, unread: "It cannot be read." });
    expect([keys(end.turns), end.earlier, end.unread]).toEqual(["y a b", null, "It cannot be read."]);
    // What comes in later does not bring the way back again.
    expect(joined(end, conversation([], { turns: [], joins: "b", earlier: "a" })).earlier).toBeNull();
  });
  it("knows the same question again by what it asks", () => {
    expect([isSameAsk(PERMIT, { ...PERMIT }), isSameAsk(PERMIT, ONE_QUESTION), isSameAsk(null, null), isSameAsk(null, PERMIT)]).toEqual([true, false, true, false]);
    // Its name holds nothing of its text.
    expect(typeof nameOfAsk(PERMIT)).toBe("number");
    expect([nameOfAsk({ ...PERMIT }) === nameOfAsk(PERMIT), nameOfAsk(ONE_QUESTION) === nameOfAsk(TWO_QUESTIONS)]).toEqual([true, false]);
  });
});

describe("what was sent from here", () => {
  const HELD = sent("held", "Sending", { until: 9, back: "Undo" });
  const DONE = sent("delivered", "Delivered");
  const mine = (one: Sent, more: Partial<Mine> = {}): Mine => ({ sent: one, text: "Go on.", body: null, since: "a", place: "a", turn: null, isLost: false, ...more });
  const drawn = (turns: readonly Turn[], all: readonly Mine[]) =>
    laidOut(turns, all).map((one) => (one.kind === "sent" ? `[${one.mine.text ?? one.mine.sent.kind}: ${one.mine.sent.says}]` : `${one.turn.key}${one.mine === null ? "" : `: ${one.mine.sent.says}`}`));

  it("stands where the conversation was while it was on its way, and stays there", () => {
    const [on] = followed([mine(HELD)], [HELD], "b", false);
    expect([on!.place, isUndoable(on!)]).toEqual(["b", true]);
    const bad = sent("refused", "Not sent: someone is typing on the Mac.", { tone: "bad", again: true });
    const [off] = followed([on!], [bad], "c", false);
    const [still] = followed([off!], [bad], "d", false);
    expect([off!.place, still!.place, isUndoable(off!)]).toEqual(["c", "c", false]);
    expect(drawn([you("a", "x"), agent("c", "y"), agent("d", "z")], [still!])).toEqual(["a", "c", "[Go on.: Not sent: someone is typing on the Mac.]", "d"]);
  });
  it("gives its line to its turn once the agent has it, and is not there twice", () => {
    const [done] = followed([mine(HELD)], [DONE], "b", false);
    const turns = [you("a", "Go on."), you("b", "Go on.\n")];
    expect(drawn(turns, [done!])).toEqual(["a", "b: Delivered"]);
    // Its turn is not there yet.
    expect(drawn(turns.slice(0, 1), [done!])).toEqual(["a", "[Go on.: Delivered]"]);
  });
  it("gives two of the same words a turn each", () => {
    const two = [mine(DONE, { since: null }), mine({ ...DONE, id: "s2", says: "Delivered too" }, { since: null })];
    expect(drawn([you("a", "Go on."), agent("b", "ok"), you("c", "Go on.")], two)).toEqual(["a: Delivered", "b", "c: Delivered too"]);
  });
  it("keeps its line at its turn without its words, and is not drawn at the end where that turn is gone", () => {
    const [bare] = withoutWords([mine(DONE)], [you("a", "x"), you("b", "Go on.")]);
    expect(bare).toMatchObject({ text: null, body: null, turn: "b", sent: { text: null } });
    expect(drawn([you("b", "Go on."), agent("c", "ok")], [bare!])).toEqual(["b: Delivered", "c"]);
    expect(drawn([agent("c", "ok")], [bare!])).toEqual(["c"]);
    // A Stop is no turn: its line stays where it was.
    expect(drawn([you("a", "x"), agent("c", "ok")], withoutWords([mine({ ...DONE, kind: "interrupt" }, { text: null })], []))).toEqual(["a", "[interrupt: Delivered]", "c"]);
  });
  it("stands at the end where its place is not there any more", () => {
    expect(drawn([you("x", "x")], [mine(HELD, { place: "gone" }), mine({ ...HELD, id: "s2" }, { text: "Two", place: null })])).toEqual(["x", "[Go on.: Sending]", "[Two: Sending]"]);
  });
  it("is known from the Mac alone after a reload, but for what has arrived", () => {
    const queued = sent("queued", "It is sent when the agent is done", { id: "q" });
    const found = followed([], [DONE, queued], "b", false);
    expect(found).toEqual([{ sent: queued, text: null, body: null, since: null, place: "b", turn: null, isLost: false }]);
    // While one is being sent, a new one may be that one: it gets its words first.
    expect(followed([], [queued], "b", true)).toEqual([]);
  });
  it("is said to be lost where the Mac knows no more of one on its way, and stays where it was over", () => {
    const [gone, over] = followed([mine(HELD), mine({ ...DONE, id: "s2" })], [], "b", false);
    expect([gone!.isLost, over!.isLost, isUndoable(gone!)]).toEqual([true, false, false]);
    const [back] = followed([gone!], [HELD], "b", false);
    expect(back!.isLost).toBe(false);
  });
});

describe("what is picked", () => {
  const [one, two] = [ONE_QUESTION.questions, TWO_QUESTIONS.questions];
  it("is whole once every question has an answer", () => {
    let picks = freshPicks(TWO_QUESTIONS);
    expect(isWhole(two, picks)).toBe(false);
    picks = picked(picks, 0, { choices: [2] });
    expect(isWhole(two, picks)).toBe(false);
    picks = picked(picks, 1, { choices: [2, 1] });
    expect(isWhole(two, picks)).toBe(true);
    expect(repliesOf(two, picks)).toEqual([{ choices: [2], other: null }, { choices: [1, 2], other: null }]);
    expect(wordsOfReplies(two, repliesOf(two, picks))).toBe("The long one\nNumber, Amount");
  });
  it("takes one's own words in the place of one answer, and beside several", () => {
    const own = picked(freshPicks(TWO_QUESTIONS), 0, { choices: [1], isOwn: true, own: " " });
    expect(isWhole(one, own)).toBe(false);
    const said = picked(picked(own, 0, { own: " The year alone " }), 1, { choices: [1], isOwn: true, own: "Tax" });
    expect(isWhole(two, said)).toBe(true);
    expect(repliesOf(two, said)).toEqual([{ choices: [], other: "The year alone" }, { choices: [1], other: "Tax" }]);
    expect(wordsOfReplies(two, repliesOf(two, said))).toBe("The year alone\nNumber, Tax");
    // Words that are not picked are not sent, and not lost.
    const off = picked(said, 0, { choices: [1], isOwn: false });
    expect([repliesOf(two, off)[0], off[0]!.own]).toEqual([{ choices: [1], other: null }, " The year alone "]);
  });
});
