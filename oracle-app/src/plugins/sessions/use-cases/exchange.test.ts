import { describe, expect, it, onTestFinished, vi } from "vitest";
import { onDeed } from "../../../../tests/a-host";
import { createHandClock, settled as once } from "../../../../tests/hand-clock";
import type { Conversation, Sent } from "../entities/contract";
import type { Outgoing } from "../entities/mine";
import { DELIVERED, HELD, ONE_QUESTION, PERMIT, TALK, TWO_QUESTIONS, UNREACHED, aMac, aPage, answered, conversation, later, refused, sent, you } from "../tests/a-task";
import { createExchanges } from "./exchange";
import { createPresence } from "./presence";

/** What is asked here goes through one place, one after the other: that takes a few more turns. */
const settled = async () => {
  await once();
  await once();
};

const SAY: Outgoing = { kind: "message", text: "Go on.", about: null };
const STAYS = { isOver: () => false, unsure: () => {} };

function open() {
  const at = aMac();
  const clock = createHandClock();
  let count = 0;
  // Each read gives another turn, as the Mac does, and ends the one before.
  const reads = (more: Partial<Conversation> = {}, sends: readonly Sent[] = []) => (at.mac["/conversation"] = () => answered(conversation(sends, { turn: `turn-${(count += 1)}`, ...more })));
  reads();
  const page = aPage();
  const presence = createPresence({ sight: page.sight, clock });
  presence.start();
  const exchange = createExchanges({ reader: at.reader, sender: at.sender, clock, presence })(TALK);
  return { ...at, clock, exchange, reads, looked: page.looked };
}
const turnsOf = (all: readonly { body: unknown }[]) => all.map(({ body }) => (body as { turn: string }).turn);

describe("one conversation as the Mac has it", () => {
  it("is one for all of a page that ask for it", () => {
    const at = aMac();
    const clock = createHandClock();
    const of = createExchanges({ reader: at.reader, sender: at.sender, clock, presence: createPresence({ sight: aPage().sight, clock }) });
    expect(of("a")).toBe(of("a"));
    expect(of("a")).not.toBe(of("b"));
  });
  it("sends with the turn of the newest read, whoever read it, and reads first where that is spent", async () => {
    const at = open();
    await at.exchange.read({});
    await at.exchange.look();
    await at.exchange.send(SAY, STAYS);
    await at.exchange.send(SAY, STAYS);
    expect(turnsOf(at.sent)).toEqual(["turn-2", "turn-3"]);
    expect(at.looks.filter((one) => one.startsWith("/conversation"))).toHaveLength(3);
  });
  it("hands on how old the Mac's read is, also while no text may stay here", async () => {
    const at = open();
    at.mac["/conversation"] = () => answered(conversation([], { turn: "turn-1" }), 7);
    expect(await at.exchange.read({})).toMatchObject({ ok: true, age: 7 });
    at.looked(false);
    await at.clock.pass(61_000);
    expect(await at.exchange.look()).toMatchObject({ ok: true, age: 7 });
  });
  it("reads first where the turn is too old to be taken", async () => {
    const at = open();
    await at.exchange.read({});
    await at.clock.pass(61_000);
    await at.exchange.send(SAY, STAYS);
    expect(turnsOf(at.sent)).toEqual(["turn-2"]);
  });
  it("never reads while something is being sent, since that would end its turn", async () => {
    const at = open();
    await at.exchange.read({});
    const slow = later<Sent>();
    at.mac["/conversation/send"] = slow.say;
    const sending = at.exchange.send(SAY, STAYS);
    const reading = at.exchange.look();
    await settled();
    expect(at.looks).toHaveLength(1);
    slow.come(answered(HELD));
    expect(await sending).toMatchObject({ sent: HELD, body: SAY, since: "t9", place: "t9" });
    expect((await reading).ok).toBe(true);
    expect(at.looks).toHaveLength(2);
  });
  it("goes on after a read that threw", async () => {
    const at = open();
    at.mac["/conversation"] = () => { throw new Error("odd"); };
    await expect(at.exchange.look()).rejects.toThrow("odd");
    at.reads();
    expect((await at.exchange.look()).ok).toBe(true);
  });
  it("asks only for what is new where only how things stand is wanted", async () => {
    const at = open();
    await at.exchange.look();
    await at.exchange.look();
    expect(at.looks.at(-1)).toBe(`/conversation?of=${encodeURIComponent(TALK)}&after=t9&mark=m1`);
    at.exchange.forget();
    expect(at.exchange.newest()).toBeNull();
    await at.exchange.look();
    expect(at.looks.at(-1)).toBe(`/conversation?of=${encodeURIComponent(TALK)}`);
  });
  it("sends each kind to its route", async () => {
    const at = open();
    at.reads({ asks: ONE_QUESTION });
    await at.exchange.send({ kind: "interrupt" }, STAYS);
    await at.exchange.send({ kind: "question", answers: [{ choices: [1], other: null }], asks: ONE_QUESTION, words: "The short one" }, STAYS);
    await at.exchange.send({ kind: "permission", choice: 2, turn: "yes-2", words: "Yes" }, STAYS);
    expect(at.sent).toEqual([
      { to: "/conversation/stop", body: { of: TALK, turn: "turn-1" } },
      { to: "/conversation/answer", body: { of: TALK, turn: "turn-2", answers: [{ choices: [1], other: null }] } },
      { to: "POST /conversation/choice", body: { of: TALK, choice: 2, turn: "yes-2" } },
    ]);
  });
  it("sends no answer to another question than the one that was seen", async () => {
    const at = open();
    at.reads({ asks: TWO_QUESTIONS });
    const answer: Outgoing = { kind: "question", answers: [{ choices: [1], other: null }], asks: ONE_QUESTION, words: "" };
    expect(await at.exchange.send(answer, STAYS)).toEqual({ kind: "changed" });
    at.reads({ asks: PERMIT });
    await at.exchange.look();
    expect(await at.exchange.send(answer, STAYS)).toEqual({ kind: "changed" });
    expect(at.sent).toEqual([]);
  });
  it("says why nothing can be sent, and looks again with the next tap", async () => {
    const at = open();
    at.reads({ turn: null, may: { write: false, stop: false, answer: false, why_not: "It is closed.", hint: "" } });
    expect(await at.exchange.send(SAY, STAYS)).toEqual({ kind: "closed", says: "It is closed." });
    at.mac["/conversation"] = () => UNREACHED;
    expect(await at.exchange.send(SAY, STAYS)).toEqual({ kind: "unreached" });
    at.reads();
    at.mac["/conversation/send"] = () => refused("Too many messages are waiting already. Nothing was sent.");
    expect(await at.exchange.send(SAY, STAYS)).toMatchObject({ kind: "refused" });
    expect(at.sent).toHaveLength(1);
  });
});

describe("a sending nobody answered", () => {
  it("is looked for among what this device sent, and never sent again", async () => {
    const at = open();
    const old = { ...DELIVERED, id: "s0" };
    at.reads({}, [old]);
    at.mac["/conversation/send"] = () => ((at.mac["/conversation"] = () => UNREACHED), UNREACHED);
    let unsure = 0;
    const sending = at.exchange.send(SAY, { ...STAYS, unsure: () => (unsure += 1) });
    await settled();
    expect(unsure).toBe(1);
    at.reads({}, [old, sent("held", "Stopping", { id: "x", kind: "interrupt" }), HELD]);
    await at.clock.pass(5000);
    expect(await sending).toMatchObject({ sent: { id: "s1" }, text: "Go on.", body: SAY });
    expect(at.sent).toHaveLength(1);
  });
  it("is said not to have arrived where the Mac knows of none", async () => {
    const at = open();
    at.mac["/conversation/send"] = () => UNREACHED;
    expect(await at.exchange.send(SAY, STAYS)).toEqual({ kind: "not-arrived" });
  });
  it("is looked for no longer once nobody waits for it", async () => {
    const at = open();
    let isOver = false;
    at.mac["/conversation/send"] = () => ((at.mac["/conversation"] = () => UNREACHED), UNREACHED);
    const sending = at.exchange.send(SAY, { ...STAYS, isOver: () => isOver });
    await settled();
    isOver = true;
    await at.clock.pass(5000);
    expect(await sending).toEqual({ kind: "not-arrived" });
  });
  it("is taken back between two reads, so an older one does not bring it back", async () => {
    const at = open();
    const slow = later<Conversation>();
    at.mac["/conversation"] = slow.say;
    const reading = at.exchange.look();
    const undoing = at.exchange.undo("s1");
    await settled();
    expect(at.sent).toEqual([]);
    slow.come(answered(conversation([HELD])));
    await reading;
    expect((await undoing).ok).toBe(true);
    expect(at.sent).toEqual([{ to: "/conversation/undo", body: { id: "s1" } }]);
  });
  it("is still named as taken back, though the Mac lists it no more", async () => {
    const at = open();
    await at.exchange.undo("s1");
    at.reads({}, [DELIVERED, { ...DELIVERED, id: "s2" }]);
    const now = await at.exchange.look();
    expect(now.ok && now.data.sends.map(({ id, state }) => [id, state])).toEqual([["s2", "delivered"], ["s1", "cancelled"]]);
  });
});

describe("while nobody looks", () => {
  const THEIRS = "A text of the conversation.";
  const talked = { turns: [you("t9", THEIRS)] };

  it("rests the search for a sending nobody answered, keeps nothing of it, and finds it once somebody is back", async () => {
    const at = open();
    at.mac["/conversation/send"] = () => ((at.mac["/conversation"] = () => UNREACHED), UNREACHED);
    const sending = at.exchange.send(SAY, STAYS);
    await settled();
    at.looked(false);
    const before = at.looks.length;
    at.reads(talked, [HELD]);
    await at.clock.pass(120_000);
    expect([at.looks.length, at.exchange.newest()]).toEqual([before, null]);
    at.looked(true);
    const found = await sending;
    // Its line comes, and its words went with all others.
    expect(found).toMatchObject({ sent: { id: "s1", text: null }, text: null, body: null });
    expect([at.sent.length, at.exchange.newest()?.turns]).toEqual([1, []]);
  });
  it("keeps nothing of a look that was under way when all texts were let go", async () => {
    const at = open();
    const slow = later<Conversation>();
    at.mac["/conversation"] = slow.say;
    const looking = at.exchange.look();
    at.looked(false);
    await at.clock.pass(60_000);
    slow.come(answered(conversation([HELD], talked)));
    await looking;
    expect(at.exchange.newest()).toBeNull();
    at.looked(true);
    at.reads();
    await at.exchange.look();
    expect(at.looks.at(-1)).toBe(`/conversation?of=${encodeURIComponent(TALK)}`);
  });
  it("still sends what was tapped just before, with the turn it read for it", async () => {
    const at = open();
    const slow = later<Conversation>();
    at.mac["/conversation"] = slow.say;
    const sending = at.exchange.send(SAY, STAYS);
    at.looked(false);
    await at.clock.pass(60_000);
    slow.come(answered(conversation([], { ...talked, turn: "turn-9" })));
    expect(await sending).toMatchObject({ sent: { id: "s1", text: null }, text: null });
    expect([turnsOf(at.sent), at.exchange.newest()]).toEqual([["turn-9"], null]);
  });
  it("never holds the turns of an answer, looked at or not", async () => {
    const at = open();
    at.reads(talked);
    const answer = await at.exchange.look();
    expect([answer.ok && answer.data.turns[0]?.text, at.exchange.newest()?.turns]).toEqual([THEIRS, []]);
  });
});

describe("other screens may show what a sending changed", () => {
  it("so they are told when it stands otherwise than before, and not with each look", async () => {
    const at = open();
    const told = vi.fn();
    onTestFinished(onDeed(told));
    const looks = async (...sends: Sent[]) => {
      at.reads({}, sends);
      await at.exchange.look();
      return told.mock.calls.splice(0).length;
    };
    expect(await looks(HELD)).toBe(0);
    expect(await looks(HELD)).toBe(0);
    expect(await looks({ ...HELD, state: "typed" })).toBe(1);
    expect(await looks({ ...HELD, state: "typed" })).toBe(0);
    expect(await looks({ ...HELD, state: "delivered" })).toBe(1);
    // One that is new or gone changed nothing by that.
    expect(await looks({ ...HELD, id: "other" })).toBe(0);
  });
});
