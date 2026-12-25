import { describe, expect, it } from "vitest";
import { createHandKept } from "../../../../tests/a-host";
import { createHandClock, settled as once } from "../../../../tests/hand-clock";
import type { Sent } from "../entities/contract";
import {
  DELIVERED, FILE, FIX, HELD, HELD_UP, KEY, QUEUED, REFUSED, STOPPED, TAKEN_BACK, TALK, TASK, UNREACHED, aMac, aPage, answered, conversation, later, refused, sent,
} from "../tests/a-task";
import type { Mine } from "../entities/mine";
import { createExchanges } from "./exchange";
import { createPresence } from "./presence";
import { createTelling } from "./telling";

/** What is asked here goes through one place, one after the other: that takes a few more turns. */
const settled = async () => {
  await once();
  await once();
};

const FIXING = { rule: STOPPED.rule, way: FIX.id };
const PASSING = { rule: STOPPED.rule, way: FILE.id };

async function open(at = aMac(HELD_UP), kept = createHandKept()) {
  const clock = createHandClock();
  const told: Mine[] = [];
  const page = aPage();
  const presence = createPresence({ sight: page.sight, clock });
  presence.start();
  const exchanges = createExchanges({ reader: at.reader, sender: at.sender, clock, presence });
  let gone = 0;
  const telling = createTelling({ key: KEY, reader: at.reader, clock, kept, exchanges, presence, onTold: (mine) => told.push(mine), onLetGo: () => (gone += 1) });
  telling.start();
  await settled();
  return { ...at, clock, kept, telling, told, state: telling.state, exchanges, looked: page.looked, gone: () => gone };
}
const talks = (looks: readonly string[]) => looks.filter((one) => one.startsWith("/conversation"));

describe("telling the agent which way to take", () => {
  it("asks for a turn in the tap, sends the choice by its ids with what was typed, and follows it", async () => {
    const at = await open();
    at.telling.write(FIXING, " Only the export. ");
    await at.telling.tell(FIXING);
    expect(at.sent).toEqual([{ to: "/conversation/send", body: { of: TALK, turn: "turn-1", text: "Only the export.", about: { ...FIXING, note: null } } }]);
    expect(at.state()).toMatchObject({ doing: null, told: { ...FIXING, id: "s1", title: FIX.title }, sent: HELD, isFromBefore: false });
    // While it can be undone what was typed is still there.
    expect(at.state().typed).toHaveLength(1);
    at.mac["/conversation"] = () => answered(conversation([QUEUED], { turns: [], joins: "t9" }));
    await at.clock.pass(1000);
    expect(at.state().sent).toBe(QUEUED);
    expect(talks(at.looks).at(-1)).toBe(`/conversation?of=${encodeURIComponent(TALK)}&after=t9&mark=m1`);
    const before = talks(at.looks).length;
    await at.clock.pass(4000);
    expect(talks(at.looks)).toHaveLength(before);
    at.mac["/conversation"] = () => answered(conversation([DELIVERED]));
    const reads = at.looks.filter((one) => one.startsWith("/task")).length;
    await at.clock.pass(1000);
    expect([at.state().sent, at.state().typed]).toEqual([DELIVERED, []]);
    expect(at.looks.filter((one) => one.startsWith("/task")).length).toBeGreaterThan(reads);
    const after = talks(at.looks).length;
    await at.clock.pass(60_000);
    expect(talks(at.looks)).toHaveLength(after);
  });
  it("sends one at a time, however often it is tapped", async () => {
    const at = await open();
    const slow = later<Sent>();
    at.mac["/conversation/send"] = slow.say;
    const first = at.telling.tell(FIXING);
    await at.telling.tell(FIXING);
    await at.telling.tell(PASSING);
    expect(at.state().doing).toEqual(FIXING);
    slow.come(answered(HELD));
    await first;
    await at.telling.tell(PASSING);
    expect(at.sent).toHaveLength(1);
  });
  it("may tell another way once the first has arrived", async () => {
    const at = await open();
    at.mac["/conversation/send"] = () => answered(DELIVERED);
    await at.telling.tell(FIXING);
    await at.telling.tell(PASSING);
    expect(at.sent).toHaveLength(2);
    expect(at.state().told?.way).toBe(FILE.id);
  });
  it("sends nothing past a rule that is gone, or without a conversation", async () => {
    const free = await open(aMac(TASK));
    await free.telling.tell(FIXING);
    const closed = await open(aMac({ ...HELD_UP, conversation: null }));
    await closed.telling.tell(FIXING);
    const unread = aMac();
    unread.mac["/task"] = () => UNREACHED;
    const at = await open(unread);
    await at.telling.tell(FIXING);
    expect([free.sent, closed.sent, at.sent]).toEqual([[], [], []]);
  });
  it("says what the Mac refused, reads the task again and keeps what was typed", async () => {
    const at = await open();
    at.telling.write(FIXING, "Only the export.");
    at.mac["/conversation/send"] = () => refused("This has changed. Look again.");
    at.mac["/task"] = () => answered(TASK);
    await at.telling.tell(FIXING);
    await settled();
    expect(at.state()).toMatchObject({ doing: null, told: null, fault: { choice: FIXING, why: { says: "This has changed. Look again." } } });
    expect(at.state().task.data).toBe(TASK);
    expect(at.state().typed).toHaveLength(1);
  });
  it("says why nothing can be written there now", async () => {
    const at = await open();
    at.mac["/conversation"] = () => answered(conversation([], { turn: null, may: { write: false, stop: false, answer: false, why_not: "It is closed.", hint: "" } }));
    await at.telling.tell(FIXING);
    expect(at.state().fault?.why).toEqual({ kind: "closed", says: "It is closed." });
    at.mac["/conversation"] = () => UNREACHED;
    await at.telling.tell(FIXING);
    expect(at.state().fault?.why).toEqual({ kind: "unreached" });
    expect(at.sent).toEqual([]);
  });
});

describe("where a choice goes on to be followed", () => {
  it("is handed on once with what the Mac worded, as soon as it is there and not before", async () => {
    const at = await open();
    const worded = `About “Open/closed”: I choose “${FIX.title}”.\n\nOnly the export.`;
    at.mac["/conversation/send"] = () => refused("This has changed. Look again.");
    await at.telling.tell(FIXING);
    expect(at.told).toEqual([]);
    at.telling.write(FIXING, "Only the export.");
    at.mac["/conversation/send"] = () => answered({ ...HELD, text: worded });
    await at.telling.tell(FIXING);
    expect(at.told).toEqual([
      { sent: { ...HELD, text: worded }, text: worded, body: { kind: "message", text: "Only the export.", about: { ...FIXING, note: null } }, since: "t9", place: "t9", turn: null, isLost: false },
    ]);
  });
});

describe("a choice nobody confirmed", () => {
  it("is looked for among what this device sent, and never sent again by itself", async () => {
    const at = await open();
    const old = { ...DELIVERED, id: "s0" };
    at.mac["/conversation"] = () => answered(conversation([old]));
    at.mac["/conversation/send"] = () => {
      at.mac["/conversation"] = () => UNREACHED;
      return UNREACHED;
    };
    const telling = at.telling.tell(FIXING);
    await settled();
    expect(at.state()).toMatchObject({ doing: FIXING, unsure: true });
    at.mac["/conversation"] = () => answered(conversation([old, { ...HELD, id: "x", kind: "interrupt" }, QUEUED]));
    await at.clock.pass(5000);
    await telling;
    expect(at.state()).toMatchObject({ doing: null, unsure: false, fault: null, told: { id: "s1" }, sent: QUEUED });
    expect(at.sent).toHaveLength(1);
  });
  it("is said not to have arrived where the Mac knows of none, or no longer says", async () => {
    const at = await open();
    at.mac["/conversation/send"] = () => UNREACHED;
    await at.telling.tell(FIXING);
    expect(at.state()).toMatchObject({ doing: null, unsure: false, told: null, fault: { why: { kind: "not-arrived" } } });
    at.mac["/conversation/send"] = () => {
      at.mac["/conversation"] = () => refused("This conversation is not here any more.", 404);
      return UNREACHED;
    };
    await at.telling.tell(FIXING);
    expect(at.state().fault?.why).toMatchObject({ kind: "refused" });
  });
  it("is looked for no longer once the screen is left", async () => {
    const at = await open();
    at.mac["/conversation/send"] = () => {
      at.mac["/conversation"] = () => UNREACHED;
      return UNREACHED;
    };
    const telling = at.telling.tell(FIXING);
    await settled();
    at.telling.stop();
    await at.clock.pass(5000);
    await telling;
    const looks = at.looks.length;
    await at.clock.pass(60_000);
    expect(at.looks).toHaveLength(looks);
  });
});

describe("a choice that was sent", () => {
  it("can be taken back, once, and may be told again with what was typed", async () => {
    const at = await open();
    at.telling.write(FIXING, "Only the export.");
    await at.telling.undo();
    await at.telling.tell(FIXING);
    const slow = later<Sent>();
    at.mac["/conversation/undo"] = slow.say;
    const undoing = at.telling.undo();
    await at.telling.undo();
    expect(at.state().undoing).toBe(true);
    slow.come(answered(TAKEN_BACK));
    await undoing;
    expect(at.sent.filter(({ to }) => to === "/conversation/undo").map(({ body }) => body)).toEqual([{ id: "s1" }]);
    expect([at.state().sent, at.state().undoing, at.state().typed.length]).toEqual([TAKEN_BACK, false, 1]);
    // Nothing of it is news after a reload.
    expect(JSON.parse(at.kept.read()!).told).toBeNull();
    await at.telling.undo();
    await at.telling.tell(FIXING);
    expect(at.sent.filter(({ to }) => to === "/conversation/send")).toHaveLength(2);
  });
  it("is looked at where it was too late to take it back", async () => {
    const at = await open();
    await at.telling.tell(FIXING);
    at.mac["/conversation/undo"] = () => refused("It is on its way already and cannot be taken back.");
    at.mac["/conversation"] = () => answered(conversation([sent("typed", "Sent, checking that it arrived")]));
    await at.telling.undo();
    expect(at.state()).toMatchObject({ undoing: false, sent: { state: "typed" } });
  });
  it("is found again after a reload, and forgotten where the Mac has let it go", async () => {
    const first = await open();
    await first.telling.tell(FIXING);
    first.telling.stop();
    const at = aMac(HELD_UP);
    at.mac["/conversation"] = () => answered(conversation([DELIVERED]));
    const again = await open(at, first.kept);
    expect(again.state()).toMatchObject({ isFromBefore: true, told: { id: "s1" }, sent: DELIVERED });
    again.telling.stop();
    const gone = await open(aMac(HELD_UP), first.kept);
    expect([gone.state().told, gone.kept.read()]).toEqual([null, null]);
  });
  it("says that no more is known where the Mac started again or the conversation is gone", async () => {
    const at = await open();
    await at.telling.tell(FIXING);
    await at.clock.pass(1000);
    expect(at.state()).toMatchObject({ sent: HELD, lost: { kind: "forgotten" } });
    // Nothing waits for it any more: another way can be told.
    await at.telling.tell(PASSING);
    expect(at.sent).toHaveLength(2);
    const other = await open();
    await other.telling.tell(FIXING);
    other.mac["/conversation"] = () => refused("This conversation is not here any more.", 404);
    await other.clock.pass(1000);
    expect(other.state().lost).toMatchObject({ kind: "refused" });
  });
  it("is looked at again after a while where the Mac does not answer, and at once when somebody is back", async () => {
    const at = await open();
    await at.telling.tell(FIXING);
    at.mac["/conversation"] = () => UNREACHED;
    await at.clock.pass(1000);
    at.mac["/conversation"] = () => answered(conversation([REFUSED]));
    await at.telling.wake();
    expect(at.state()).toMatchObject({ sent: REFUSED, typed: [] });
    const looks = talks(at.looks).length;
    await at.telling.wake();
    expect(talks(at.looks)).toHaveLength(looks);
    at.telling.stop();
    await at.clock.pass(60_000);
    expect(talks(at.looks)).toHaveLength(looks);
  });
});

describe("while nobody looks", () => {
  const tasks = (looks: readonly string[]) => looks.filter((one) => one.startsWith("/task"));

  it("asks nothing, lets go of the task after a minute with what was said last, and reads it again", async () => {
    const at = await open();
    at.telling.write(FIXING, "Only the export.");
    at.looked(false);
    const before = at.looks.length;
    await at.clock.pass(59_000);
    expect([at.looks.length, at.state().task.data]).toEqual([before, HELD_UP]);
    await at.clock.pass(600_000);
    expect(at.looks).toHaveLength(before);
    expect(JSON.stringify(at.state())).not.toContain(HELD_UP.last[1]!.text.slice(0, 20));
    // What is typed to a way is the user's, and stays in the tab's own store.
    expect(at.state()).toMatchObject({ task: { data: null, problem: null }, wasRead: true, typed: [{ text: "Only the export." }] });
    expect(at.gone()).toBe(1);
    await at.telling.wake();
    expect(at.looks).toHaveLength(before);
    at.looked(true);
    await settled();
    expect(at.state().task.data).toEqual(HELD_UP);
    const reads = tasks(at.looks).length;
    await at.clock.pass(5000);
    expect(tasks(at.looks)).toHaveLength(reads + 1);
  });
  it("lets an answer that was under way bring nothing back", async () => {
    const at = await open();
    const slow = later<typeof HELD_UP>();
    at.mac["/task"] = slow.say;
    await at.clock.pass(5000);
    at.looked(false);
    await at.clock.pass(60_000);
    slow.come(answered(HELD_UP));
    await settled();
    expect(at.state().task.data).toBeNull();
  });
  it("rests following a choice and the search for one, and goes on with both", async () => {
    const at = await open();
    at.mac["/conversation/send"] = () => answered({ ...HELD, text: "About it." });
    await at.telling.tell(FIXING);
    // The words are the conversation's to show.
    expect(at.state().sent?.text).toBeNull();
    at.looked(false);
    const before = at.looks.length;
    at.mac["/conversation"] = () => answered(conversation([DELIVERED]));
    await at.clock.pass(120_000);
    // The network is back, or an action is over: nobody looks for all that.
    await at.telling.wake();
    expect([at.looks.length, at.exchanges(TALK).newest()]).toEqual([before, null]);
    at.looked(true);
    await settled();
    expect(at.state().sent).toEqual(DELIVERED);
    at.mac["/conversation/send"] = () => ((at.mac["/conversation"] = () => UNREACHED), UNREACHED);
    const telling = at.telling.tell(PASSING);
    await settled();
    at.looked(false);
    const looks = at.looks.length;
    at.mac["/conversation"] = () => answered(conversation([DELIVERED, { ...HELD, id: "s2" }]));
    await at.clock.pass(120_000);
    expect(at.looks).toHaveLength(looks);
    at.looked(true);
    await telling;
    expect(at.state()).toMatchObject({ told: { id: "s2" }, unsure: false });
    expect(at.sent.filter(({ to }) => to === "/conversation/send")).toHaveLength(2);
  });
});
