import { describe, expect, it } from "vitest";
import { createHandClock, settled as once } from "../../../../tests/hand-clock";
import type { Conversation, Earlier, Sent } from "../entities/contract";
import { type Mine, laidOut } from "../entities/mine";
import {
  ALWAYS, ASKS_PERMISSION, ASKS_QUESTION, BUSY, DELIVERED, HELD, NOW, ONE_QUESTION, PERMIT, QUESTION, QUEUED, REFUSED, TAKEN_BACK, TALK, TWO_QUESTIONS, UNREACHED,
  aPage, agent, aMac, answered, conversation, later, posted, refused, sent, steps, you,
} from "../tests/a-task";
import { createAllowing } from "./allowing";
import { createExchanges } from "./exchange";
import { createHanding } from "./handing";
import { createPresence } from "./presence";
import { createTalking, isHeld } from "./talking";

/** What is asked here goes through one place, one after the other: that takes a few more turns. */
const settled = async () => {
  await once();
  await once();
};

const FIRST = [you("t1", "Use the short date."), agent("t2", "Done.")];

async function open(first: Partial<Conversation> = {}, sends: readonly Sent[] = [], handing = createHanding()) {
  const at = aMac();
  const clock = createHandClock();
  const says = (more: Partial<Conversation> = {}, all: readonly Sent[] = []) => (at.mac["/conversation"] = () => answered(conversation(all, { turns: FIRST, ...more })));
  says(first, sends);
  let gone = 0;
  const page = aPage();
  const presence = createPresence({ sight: page.sight, clock });
  presence.start();
  const exchange = createExchanges({ reader: at.reader, sender: at.sender, clock, presence })(TALK);
  const talking = createTalking({ of: TALK, exchange, reader: at.reader, clock, presence, handing, onLetGo: () => (gone += 1) });
  talking.start();
  await settled();
  return { ...at, clock, says, exchange, talking, state: talking.state, looked: page.looked, gone: () => gone };
}
const talks = (looks: readonly string[]) => looks.filter((one) => one.startsWith("/conversation?"));
const mineOf = (at: { state: () => { mine: readonly Mine[] } }) => at.state().mine.map(({ text, sent: { says } }) => [text, says]);
/** Nothing new, and what became of what was sent. */
const quiet = { turns: [], joins: "t2" } as const;

describe("reading", () => {
  it("asks every two seconds for what is new, and draws it where it belongs", async () => {
    const at = await open();
    expect(at.state().talk?.turns).toEqual(FIRST);
    at.says({ turns: [FIRST[1]!, steps("t3", ["Ran the tests"])], joins: "t2", mark: "m2" });
    await at.clock.pass(2000);
    expect(talks(at.looks).at(-1)).toContain("after=t2&mark=m1");
    expect(at.state().talk?.turns.map(({ key }) => key)).toEqual(["t1", "t2", "t3"]);
    await at.clock.pass(2000);
    expect(talks(at.looks).at(-1)).toContain("after=t3&mark=m2");
  });
  it("keeps what is there while the Mac does not answer, and asks less often", async () => {
    const at = await open();
    at.mac["/conversation"] = () => UNREACHED;
    await at.clock.pass(2000);
    expect(at.state()).toMatchObject({ problem: { kind: "unreached" }, failures: 1 });
    expect(at.state().talk?.turns).toEqual(FIRST);
    const before = talks(at.looks).length;
    await at.clock.pass(9000);
    expect(talks(at.looks)).toHaveLength(before);
    at.says();
    await at.talking.wake();
    expect(at.state()).toMatchObject({ problem: null, failures: 0 });
  });
  it("brings what was before once, however often it is asked for", async () => {
    const at = await open({ earlier: "t1" });
    const slow = later<Earlier>();
    at.mac["/conversation/earlier"] = slow.say;
    const going = at.talking.further();
    await at.talking.further();
    expect(at.state().further.isReading).toBe(true);
    slow.come(answered({ turns: [you("t0", "Hello.")], earlier: null, unread: null }));
    await going;
    expect(at.looks.filter((one) => one.includes("earlier"))).toEqual([`/conversation/earlier?of=${encodeURIComponent(TALK)}&before=t1`]);
    expect(at.state().talk?.turns.map(({ key }) => key)).toEqual(["t0", "t1", "t2"]);
    await at.talking.further();
    expect(at.looks.filter((one) => one.includes("earlier"))).toHaveLength(1);
  });
  it("says why what was before does not come, tries again at a tap, and starts over where it has moved", async () => {
    const at = await open({ earlier: "t1" });
    await at.talking.further();
    expect(at.state().further).toEqual({ isReading: false, problem: { kind: "unreached" } });
    // Scrolling does not ask again and again: a tap does.
    await at.talking.further();
    expect(at.looks.filter((one) => one.includes("earlier"))).toHaveLength(1);
    at.mac["/conversation/earlier"] = () => refused("This conversation has changed since you looked. Look again first.");
    await at.talking.furtherAgain();
    expect(at.state().further.problem).toMatchObject({ kind: "refused" });
    at.says({ turns: [agent("n1", "New.")], earlier: "n1" });
    await at.talking.furtherAgain();
    expect(talks(at.looks).at(-1)).toBe(`/conversation?of=${encodeURIComponent(TALK)}`);
    expect(at.state().talk?.turns.map(({ key }) => key)).toEqual(["n1"]);
    expect(at.state().further.problem).toBeNull();
  });
  it("asks nothing while nobody looks, and lets go of what was said after a minute", async () => {
    const at = await open({}, []);
    at.talking.write("half a thou");
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Kept."));
    at.talking.write("Kept.");
    await at.talking.send();
    at.talking.write("half a thou");
    at.looked(false);
    const before = talks(at.looks).length;
    await at.clock.pass(59_000);
    expect(at.state().talk).not.toBeNull();
    await at.clock.pass(1000);
    expect([at.state().talk, at.exchange.newest(), at.state().draft]).toEqual([null, null, "half a thou"]);
    // Also of what has not arrived only its line stays (DEC_ADR_029_D30).
    expect(at.state().mine).toMatchObject([{ text: null, body: null, sent: { says: "Sending", text: null } }]);
    expect(talks(at.looks)).toHaveLength(before);
    at.says({}, [HELD]);
    at.looked(true);
    await settled();
    expect(talks(at.looks).at(-1)).toBe(`/conversation?of=${encodeURIComponent(TALK)}`);
    expect(at.state().talk?.turns).toEqual(FIRST);
  });
  it("keeps no word of one that is answered while nobody has looked for a minute", async () => {
    const at = await open();
    at.talking.write("Go on.");
    const slow = later<Sent>();
    at.mac["/conversation/send"] = slow.say;
    const sending = at.talking.send();
    at.looked(false);
    await at.clock.pass(60_000);
    slow.come(answered(posted(REFUSED, "Go on.")));
    await sending;
    expect([at.state().mine[0]?.text, at.state().mine[0]?.body, at.state().mine[0]?.sent.text, at.gone()]).toEqual([null, null, null, 1]);
    await at.talking.again("s1");
    expect(at.sent).toHaveLength(1);
  });
  it("still has the line of one that arrived at its own turn, and what is picked for the same question", async () => {
    const at = await open(ASKS_QUESTION);
    at.talking.pick(0, { isOwn: true, own: "The year" });
    at.talking.write("Go on.");
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Go on."));
    await at.talking.send();
    const turns = [...FIRST, you("t3", "Go on."), you("t4", "Go on.")];
    at.says({ ...ASKS_QUESTION, turns }, [DELIVERED]);
    await at.clock.pass(1000);
    at.looked(false);
    await at.clock.pass(60_000);
    expect(at.state().mine).toMatchObject([{ text: null, turn: "t3" }]);
    at.looked(true);
    await settled();
    expect(laidOut(at.state().talk!.turns, at.state().mine).map((one) => (one.kind === "turn" ? [one.turn.key, one.mine?.sent.says] : one.kind))).toEqual([["t1", undefined], ["t2", undefined], ["t3", "Delivered"], ["t4", undefined]]);
    expect(at.state().picks[0]?.own).toBe("The year");
  });
  it("rests the search for one nobody answered, holds nothing then, and has its line once somebody is back", async () => {
    const at = await open({ earlier: "t1" });
    at.talking.write("Go on.");
    at.mac["/conversation/send"] = () => ((at.mac["/conversation"] = () => UNREACHED), UNREACHED);
    const sending = at.talking.send();
    await settled();
    at.looked(false);
    await at.clock.pass(60_000);
    at.says({}, [HELD]);
    const before = at.looks.length;
    await at.clock.pass(600_000);
    expect([at.looks.length, at.state().talk, at.exchange.newest(), at.state().doing]).toEqual([before, null, null, "message"]);
    at.looked(true);
    await sending;
    expect([mineOf(at), at.state().talk?.turns, at.sent.length]).toEqual([[[null, "Sending"]], FIRST, 1]);
  });
  it("puts no words back into the field with an Undo the Mac answers after they were let go", async () => {
    const at = await open();
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Go on."));
    at.talking.write("Go on.");
    await at.talking.send();
    const slow = later<Sent>();
    at.mac["/conversation/undo"] = slow.say;
    const undoing = at.talking.undo("s1");
    at.looked(false);
    await at.clock.pass(60_000);
    slow.come(answered(TAKEN_BACK));
    await undoing;
    expect([at.state().draft, mineOf(at)]).toEqual(["", [[null, TAKEN_BACK.says]]]);
  });
  it("brings nothing in from further back that comes after a minute", async () => {
    const at = await open({ earlier: "t1", answer: QUESTION });
    const slow = later<Earlier>();
    at.mac["/conversation/earlier"] = slow.say;
    const going = at.talking.further();
    at.looked(false);
    await at.clock.pass(60_000);
    slow.come(answered({ turns: [you("t0", "Hello.")], earlier: null, unread: null }));
    await going;
    expect([at.state().talk, at.state().now?.answer, at.state().now?.turns]).toEqual([null, null, []]);
  });
  it("lets go of it too where the browser stood still meanwhile, and keeps it for less than a minute", async () => {
    const at = await open();
    const { now } = at.clock;
    at.looked(false);
    at.clock.now = () => now() + 61_000;
    at.mac["/conversation"] = () => UNREACHED;
    at.looked(true);
    await settled();
    expect(at.state().talk).toBeNull();
    at.clock.now = now;
    at.says();
    await at.clock.pass(10_000);
    at.looked(false);
    at.looked(true);
    await settled();
    expect(at.state().talk?.turns).toEqual(FIRST);
  });
  it("does not bring back what it let go of with an answer that was on its way", async () => {
    const at = await open();
    const slow = later<Conversation>();
    at.mac["/conversation"] = slow.say;
    await at.clock.pass(2000);
    at.looked(false);
    await at.clock.pass(60_000);
    slow.come(answered(conversation([], { turns: [], joins: "t2" })));
    await settled();
    expect(at.state().talk).toBeNull();
    at.says();
    at.looked(true);
    await settled();
    expect(at.state().talk?.turns).toEqual(FIRST);
  });
});

describe("writing", () => {
  it("sends what is typed once, and leaves the field empty for the next", async () => {
    const at = await open();
    at.talking.write("  Go on.  ");
    const slow = later<Sent>();
    at.mac["/conversation/send"] = slow.say;
    const sending = at.talking.send();
    await at.talking.send();
    await at.talking.halt();
    expect(at.state()).toMatchObject({ doing: "message", draft: "  Go on.  " });
    slow.come(answered(posted(HELD, "Go on.")));
    await sending;
    expect(at.sent).toEqual([{ to: "/conversation/send", body: { of: TALK, turn: "turn-1", text: "Go on.", about: null } }]);
    expect([at.state().doing, at.state().draft, mineOf(at), isHeld(at.state())]).toEqual([null, "", [["Go on.", "Sending"]], true]);
  });
  it("sends nothing where nothing is written", async () => {
    const at = await open();
    at.talking.write(" \n ");
    await at.talking.send();
    expect(at.sent).toEqual([]);
  });
  it("follows each every second until it has arrived, and gives it to its turn", async () => {
    const at = await open();
    at.talking.write("Go on.");
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Go on."));
    await at.talking.send();
    at.says(quiet, [sent("typed", "Sent, checking that it arrived")]);
    await at.clock.pass(1000);
    expect(mineOf(at)).toEqual([["Go on.", "Sent, checking that it arrived"]]);
    expect(isHeld(at.state())).toBe(false);
    at.says({ turns: [FIRST[1]!, you("t3", "Go on.")], joins: "t2", mark: "m2" }, [DELIVERED]);
    await at.clock.pass(1000);
    expect(mineOf(at)).toEqual([["Go on.", "Delivered"]]);
    const before = talks(at.looks).length;
    await at.clock.pass(1000);
    expect(talks(at.looks)).toHaveLength(before);
  });
  it("keeps what is typed through every answer and every refusal", async () => {
    const at = await open();
    at.talking.write("/model");
    at.says({ turns: [FIRST[1]!, agent("t3", "More.")], joins: "t2" });
    await at.clock.pass(2000);
    expect(at.state().draft).toBe("/model");
    at.mac["/conversation/send"] = () => refused("Not sent: this command opens a menu. Use it on the Mac.");
    await at.talking.send();
    expect(at.state()).toMatchObject({ draft: "/model", doing: null, fault: { kind: "message", why: { kind: "refused" } } });
    at.talking.write("/model x");
    // What was refused is another text by now.
    expect(at.state().fault).toBeNull();
  });
  it("looks for one nobody answered, and says so where there is none", async () => {
    const at = await open();
    at.talking.write("Go on.");
    at.mac["/conversation/send"] = () => ((at.mac["/conversation"] = () => UNREACHED), UNREACHED);
    const sending = at.talking.send();
    await settled();
    expect(at.state()).toMatchObject({ unsure: true, doing: "message", draft: "Go on." });
    at.says({}, []);
    await at.clock.pass(5000);
    await sending;
    expect(at.state()).toMatchObject({ unsure: false, doing: null, draft: "Go on.", fault: { why: { kind: "not-arrived" } } });
    expect(at.sent).toHaveLength(1);
  });
  it("puts the words back into an empty field with an Undo, and nowhere else", async () => {
    const at = await open();
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Go on."));
    at.talking.write("Go on.");
    await at.talking.send();
    await at.talking.undo("s1");
    expect([at.state().draft, at.state().mine, at.state().undoing]).toEqual(["Go on.", [], null]);
    await at.talking.send();
    at.talking.write("Something else.");
    await at.talking.undo("s1");
    expect([at.state().draft, mineOf(at)]).toEqual(["Something else.", [["Go on.", TAKEN_BACK.says]]]);
    // The Mac lists it no more, and that is no news.
    at.says(quiet);
    await at.clock.pass(2000);
    expect(at.state().mine[0]?.isLost).toBe(false);
  });
  it("looks how it stands where it was too late for an Undo", async () => {
    const at = await open();
    at.talking.write("Go on.");
    await at.talking.send();
    at.mac["/conversation/undo"] = () => refused("It is on its way already and cannot be taken back.");
    at.says(quiet, [sent("due", "Sending")]);
    await at.talking.undo("s1");
    await settled();
    expect(at.state()).toMatchObject({ undoing: null, mine: [{ sent: { state: "due" } }] });
  });
  it("sends one again at a tap alone, in the place of the one that was not sent", async () => {
    const at = await open();
    at.mac["/conversation/send"] = () => answered(posted(HELD, "Go on."));
    at.talking.write("Go on.");
    await at.talking.send();
    at.says(quiet, [REFUSED]);
    await at.clock.pass(1000);
    await at.clock.pass(60_000);
    expect(at.sent).toHaveLength(1);
    at.talking.write("Another.");
    at.mac["/conversation/send"] = () => answered(posted({ ...HELD, id: "s2" }, "Go on."));
    await at.talking.again("s1");
    expect(at.sent[1]?.body).toMatchObject({ text: "Go on.", about: null });
    expect([at.state().draft, mineOf(at)]).toEqual(["Another.", [["Go on.", "Sending"]]]);
    at.says(quiet, [REFUSED, { ...HELD, id: "s2" }]);
    await at.clock.pass(1000);
    expect(at.state().mine.map((one) => one.sent.id)).toEqual(["s2"]);
  });
  it("says when nobody knows any more what became of one", async () => {
    const at = await open();
    at.talking.write("Go on.");
    await at.talking.send();
    at.says(quiet);
    await at.clock.pass(1000);
    expect(at.state().mine[0]).toMatchObject({ isLost: true });
  });
  it("stops what the agent does now, once, and leaves what is typed", async () => {
    const at = await open(BUSY);
    at.talking.write("Wait.");
    await at.talking.halt();
    await at.talking.halt();
    expect(at.sent).toEqual([{ to: "/conversation/stop", body: { of: TALK, turn: "turn-1" } }]);
    expect([at.state().draft, at.state().mine[0]?.sent.says]).toEqual(["Wait.", "Stopping"]);
    at.mac["/conversation/undo"] = () => answered({ ...TAKEN_BACK, kind: "interrupt" });
    await at.talking.undo("s1");
    expect(at.state().mine[0]?.sent.says).toBe(TAKEN_BACK.says);
  });
});

describe("answering a question in the conversation", () => {
  it("sends what is picked once, and leaves it picked for an Undo", async () => {
    const at = await open({ ...ASKS_QUESTION, asks: TWO_QUESTIONS });
    await at.talking.answer();
    expect(at.sent).toEqual([]);
    at.talking.pick(0, { choices: [1] });
    at.talking.pick(1, { choices: [2] });
    at.mac["/conversation/answer"] = () => answered({ ...HELD, kind: "question" });
    await at.talking.answer();
    expect(at.sent[0]).toMatchObject({ to: "/conversation/answer", body: { answers: [{ choices: [1], other: null }, { choices: [2], other: null }] } });
    expect(mineOf(at)).toEqual([["The short one\nAmount", "Sending"]]);
    await at.talking.answer();
    expect(at.sent).toHaveLength(1);
    at.mac["/conversation/undo"] = () => answered({ ...TAKEN_BACK, kind: "question" });
    await at.talking.undo("s1");
    expect([at.state().mine, at.state().picks[0]?.choices]).toEqual([[], [1]]);
  });
  it("keeps what is picked for the same question, and starts afresh for another", async () => {
    const at = await open(ASKS_QUESTION);
    at.talking.pick(0, { isOwn: true, own: "The year" });
    at.says({ ...ASKS_QUESTION, ...quiet, asks: { ...ONE_QUESTION } });
    await at.clock.pass(2000);
    expect(at.state().picks[0]?.own).toBe("The year");
    at.says({ ...ASKS_QUESTION, ...quiet, asks: TWO_QUESTIONS });
    await at.clock.pass(2000);
    expect(at.state().picks.map(({ own }) => own)).toEqual(["", ""]);
  });
  it("sends nothing where another one is asked by now", async () => {
    const at = await open(ASKS_QUESTION);
    at.talking.pick(0, { choices: [1] });
    await at.clock.pass(500);
    at.says({ ...ASKS_QUESTION, asks: TWO_QUESTIONS });
    await at.exchange.look();
    await at.talking.answer();
    expect(at.sent).toEqual([]);
    expect(at.state().fault).toEqual({ kind: "question", why: { kind: "changed" } });
  });
});

describe("answering a permission", () => {
  async function asked() {
    const at = await open(ASKS_PERMISSION);
    const allowing = createAllowing({ of: TALK, reader: at.reader, exchange: at.exchange, onSent: at.talking.add });
    return { ...at, allowing };
  }
  const [, always] = PERMIT.choices;

  it("asks what the choice would do, and sends the yes once, with the turn that is for it", async () => {
    const at = await asked();
    const slow = later<typeof ALWAYS>();
    at.mac["/conversation/choice"] = slow.say;
    const asking = at.allowing.ask(always!);
    expect(at.allowing.state()).toMatchObject({ step: "asking" });
    expect(at.sent).toEqual([]);
    slow.come(answered(ALWAYS));
    await asking;
    expect(at.looks.at(-1)).toBe(`/conversation/choice?of=${encodeURIComponent(TALK)}&choice=2`);
    expect(at.allowing.state()).toMatchObject({ step: "asked", asked: ALWAYS });
    await Promise.all([at.allowing.allow(), at.allowing.allow()]);
    expect(at.sent).toEqual([{ to: "POST /conversation/choice", body: { of: TALK, choice: 2, turn: "yes-2" } }]);
    expect(at.allowing.state()).toEqual({ step: "none" });
    expect(mineOf(at)).toEqual([["Yes, and do not ask again for this", "Sending"]]);
  });
  it("sends nothing where the sheet is closed, also while the Mac still thinks", async () => {
    const at = await asked();
    const slow = later<typeof ALWAYS>();
    at.mac["/conversation/choice"] = slow.say;
    const asking = at.allowing.ask(always!);
    at.allowing.close();
    slow.come(answered(ALWAYS));
    await asking;
    expect(at.allowing.state()).toEqual({ step: "none" });
    await at.allowing.allow();
    expect(at.sent).toEqual([]);
  });
  it("says why it cannot be asked or was not sent, and asks anew at a tap", async () => {
    const at = await asked();
    at.mac["/conversation/choice"] = () => refused("The agent does not ask for this any more.");
    await at.allowing.ask(always!);
    expect(at.allowing.state()).toMatchObject({ step: "stopped", why: { kind: "refused" } });
    at.mac["/conversation/choice"] = () => answered(ALWAYS);
    await at.allowing.askAgain();
    at.mac["POST /conversation/choice"] = () => refused("This was for another choice. Nothing was sent.");
    await at.allowing.allow();
    expect(at.allowing.state()).toMatchObject({ step: "stopped", why: { says: "This was for another choice. Nothing was sent." } });
    expect(at.sent).toHaveLength(1);
  });
});

describe("what comes along from the task's screen", () => {
  const told: Mine = { sent: posted(HELD, "About “Open/closed”: I choose “Fix the cause”."), text: "About “Open/closed”: I choose “Fix the cause”.", body: null, since: "t2", place: "t2", turn: null, isLost: false };
  it("is taken once, by the conversation it is for", () => {
    const handing = createHanding();
    handing.give(told);
    expect([handing.take(TALK), handing.take(TALK)]).toEqual([told, null]);
    // Whoever opens another one has not gone where it was for: it waits for nobody.
    handing.give(told);
    expect([handing.take("another"), handing.take(TALK)]).toEqual([null, null]);
    handing.give(told);
    handing.drop();
    expect(handing.take(TALK)).toBeNull();
  });
  it("is followed like any other", async () => {
    const handing = createHanding();
    handing.give(told);
    const at = await open({}, [HELD], handing);
    expect(mineOf(at)).toEqual([[told.text, "Sending"]]);
    await at.talking.undo("s1");
    // The Mac worded it, so it does not go into the field.
    expect([at.state().draft, mineOf(at)[0]?.[1]]).toEqual(["", TAKEN_BACK.says]);
  });
  it("stays at rest once the screen is left", async () => {
    const at = await open({}, [QUEUED]);
    at.talking.stop();
    const before = at.looks.length;
    await at.clock.pass(120_000);
    expect(at.looks).toHaveLength(before);
    expect(NOW).toBeGreaterThan(0);
  });
});
