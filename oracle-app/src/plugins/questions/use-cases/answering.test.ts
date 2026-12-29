import { describe, expect, it } from "vitest";
import { createHandClock, settled } from "../../../../tests/hand-clock";
import { aHost, createHandKept, remembering } from "../../../../tests/a-host";
import { type Answer, answered, failed } from "../../../sdk/entities";
import type { Sender } from "../../../sdk/use-cases";
import { aQuestion, anAnswer } from "../tests/a-question";
import type { Question } from "../entities/contract";
import { createAnswering } from "./answering";

const AT = "/api/v1/questions/q1";
const OPEN = aQuestion();
const GIVEN = aQuestion({ state: "answered", answer: anAnswer(), turn: "t2" });
const unreached = failed({ kind: "unreached" });
const conflict = (says: string) => failed({ kind: "refused", says, status: 409 });

/** A question on a Mac that says what the test wrote down. */
async function start(first: Question = OPEN, kept: string | null = null) {
  const says: Record<string, Answer<unknown>> = { [`GET ${AT}`]: answered(first) };
  const { reader, sender, sent } = aHost(says);
  const [clock, drafts] = [createHandClock(), createHandKept(kept)];
  const held: (() => void)[] = [];
  let slow = false;
  const slowly: Sender = {
    async send(...asked) {
      if (slow) await new Promise<void>((go) => held.push(go));
      return sender.send(...asked);
    },
  };
  const answering = createAnswering({ id: "q1", reader, sender: slowly, clock, kept: drafts });
  answering.start();
  await settled();
  return {
    answering, says, sent, clock, drafts,
    state: answering.state,
    hold: () => void (slow = true),
    letGo: async () => { slow = false; held.splice(0).forEach((go) => go()); await settled(); },
  };
}

describe("what is typed and picked", () => {
  it("is touched by no answer from the Mac, and is there after a reload", async () => {
    const one = await start();
    one.answering.pick([2]);
    one.answering.write("In grey.");
    one.answering.ask("Why?");
    one.says[`GET ${AT}`] = answered(aQuestion({ talk: [{ at: 1, by: "agent", words: "Because." }] }));
    await one.clock.pass(5000);
    expect(one.state().question?.talk).toHaveLength(1);
    expect(one.state().draft).toMatchObject({ choices: [2], words: "In grey.", asking: "Why?" });
    const again = await start(OPEN, one.drafts.read());
    expect(again.state().draft).toEqual(one.state().draft);
  });
  it("leaves nothing behind once it is empty again", async () => {
    const one = await start();
    one.answering.write("In grey.");
    expect(one.drafts.read()).not.toBeNull();
    one.answering.write("");
    expect(one.drafts.read()).toBeNull();
  });
  it("holds pictures, each once, and gives them back", async () => {
    const one = await start();
    one.answering.add({ file: "f", kind: "photo" });
    one.answering.add({ file: "f", kind: "photo" });
    expect(one.state().draft.files).toHaveLength(1);
    one.answering.takeAway("f");
    expect(one.state().draft.files).toEqual([]);
  });
  it("stays, and is said not to be sent, where it was answered elsewhere", async () => {
    const one = await start();
    one.answering.write("In grey.");
    one.says[`GET ${AT}`] = answered(aQuestion({ state: "answered", answer: anAnswer({ where: "Answered at the Mac", choices: [2] }) }));
    await one.clock.pass(5000);
    expect(one.state().question?.answer?.where).toBe("Answered at the Mac");
    expect(one.state().draft.words).toBe("In grey.");
    expect(one.state().sent).toBe(false);
  });
});

describe("sending an answer", () => {
  it("is said to be sent only when it was kept, and is sent once however often it is tapped", async () => {
    const one = await start();
    one.says[`POST ${AT}/answer`] = answered(GIVEN);
    one.answering.pick([1]);
    one.hold();
    void one.answering.send();
    void one.answering.send();
    void one.answering.putOff("hour");
    await settled();
    expect([one.state().sending, one.state().sent]).toEqual(["answer", false]);
    await one.letGo();
    expect(one.sent).toEqual([
      { address: `${AT}/answer`, body: { choices: [1], words: "", files: [], spoken: null, turn: "t1" } },
    ]);
    expect(one.state()).toMatchObject({ sending: null, sent: true, fault: null, question: GIVEN });
    expect(one.drafts.read()).toBeNull();
  });
  it("keeps what was typed while it was on its way", async () => {
    const one = await start();
    one.says[`POST ${AT}/answer`] = answered(GIVEN);
    one.answering.write("In grey.");
    one.hold();
    void one.answering.send();
    one.answering.write("In grey. And smaller.");
    await one.letGo();
    expect(one.state().draft.words).toBe("In grey. And smaller.");
  });
  it("sends nothing where there is nothing", async () => {
    const one = await start();
    expect(await one.answering.send()).toBe(false);
    expect(one.sent).toEqual([]);
  });
  it("keeps every word and takes the new turn where the question moved", async () => {
    const one = await start();
    one.answering.write("In grey.");
    one.says[`POST ${AT}/answer`] = conflict("This question has changed.");
    one.says[`GET ${AT}`] = answered(aQuestion({ turn: "t9" }));
    expect(await one.answering.send()).toBe(false);
    expect(one.state()).toMatchObject({ sending: null, sent: false, draft: { words: "In grey." } });
    expect(one.state().fault).toEqual({ what: "answer", why: { kind: "refused", says: "This question has changed.", status: 409 } });
    one.says[`POST ${AT}/answer`] = answered(GIVEN);
    expect(await one.answering.send()).toBe(true);
    expect(one.sent[1]?.body).toMatchObject({ turn: "t9", words: "In grey." });
  });
  it("knows its own answer where the Mac kept it and nobody said so", async () => {
    const one = await start();
    one.says[`POST ${AT}/answer`] = unreached;
    one.answering.pick([1]);
    void one.answering.send();
    one.says[`GET ${AT}`] = answered(GIVEN);
    await settled();
    expect(one.state()).toMatchObject({ sent: true, sending: null, draft: { choices: [] } });
    expect(one.sent).toHaveLength(1);
  });
  it("says that it is not known, looks again, and says when it did not arrive", async () => {
    const one = await start();
    one.says[`POST ${AT}/answer`] = unreached;
    one.says[`GET ${AT}`] = unreached;
    one.answering.pick([1]);
    void one.answering.send();
    await settled();
    expect(one.state()).toMatchObject({ sending: "answer", unsure: true, sent: false });
    void one.answering.send();
    one.says[`GET ${AT}`] = answered(OPEN);
    await one.clock.pass(60_000);
    expect(one.state()).toMatchObject({ sending: null, unsure: false, sent: false, draft: { choices: [1] } });
    expect(one.state().fault?.why).toEqual({ kind: "not-arrived" });
    expect(one.sent).toHaveLength(1);
  });
  it("does not look for ever where the question itself is gone", async () => {
    const one = await start();
    one.says[`POST ${AT}/answer`] = unreached;
    one.says[`GET ${AT}`] = failed({ kind: "refused", says: "This question is not here any more.", status: 404 });
    one.answering.pick([1]);
    expect(await one.answering.send()).toBe(false);
    expect(one.state()).toMatchObject({ sending: null, unsure: false, draft: { choices: [1] }, fault: { why: { kind: "not-arrived" } } });
  });
  it("takes a second refusal of the same answer for its own", async () => {
    const one = await start();
    one.answering.pick([1]);
    one.says[`POST ${AT}/answer`] = conflict("It was answered in Oracle first.");
    one.says[`GET ${AT}`] = answered(GIVEN);
    expect(await one.answering.send()).toBe(true);
    expect(one.state()).toMatchObject({ sent: true, fault: null });
  });
  it("lets no answer that was asked for before it take it back", async () => {
    const one = await start();
    let late = () => {};
    const slow = new Promise<void>((go) => (late = go));
    const reader = remembering({ read: async () => (await slow, answered(OPEN)) as never }, one.clock);
    const { sender } = aHost({ [`POST ${AT}/answer`]: answered(GIVEN) });
    const answering = createAnswering({ id: "q1", reader, sender, clock: one.clock, kept: createHandKept() });
    answering.start();
    late();
    await settled();
    answering.pick([1]);
    const sent = answering.send();
    await sent;
    expect(answering.state().question?.state).toBe("answered");
  });
});

describe("changing it within the minute", () => {
  it("begins from what was said, and is sent like any other", async () => {
    const one = await start(aQuestion({ state: "answered", turn: "t2", answer: anAnswer({ choices: [2], words: "In grey.", files: ["f"] }) }));
    one.answering.change();
    expect(one.state()).toMatchObject({ changing: true, sent: false, draft: { choices: [2], words: "In grey.", files: [{ file: "f" }] } });
    one.answering.write("In red.");
    const red = aQuestion({ state: "answered", turn: "t3", answer: anAnswer({ choices: [2], words: "In red.", files: ["f"] }) });
    one.says[`POST ${AT}/answer`] = answered(red);
    await one.answering.send();
    expect(one.state()).toMatchObject({ changing: false, sent: true, question: red });
  });
  it("leaves the user's unsent words before those of the answer", async () => {
    const one = await start(GIVEN, JSON.stringify({ words: "Mine." }));
    one.answering.change();
    expect(one.state().draft).toMatchObject({ words: "Mine.", choices: [1] });
  });
  it("is over with the minute, and what was typed stays", async () => {
    const one = await start(GIVEN);
    one.answering.change();
    one.answering.write("In red.");
    one.says[`GET ${AT}`] = answered({ ...GIVEN, answer: anAnswer({ until: null }) });
    await one.clock.pass(5000);
    expect(one.state()).toMatchObject({ changing: false, draft: { words: "In red." } });
    one.answering.change();
    expect(one.state().changing).toBe(false);
  });
  it("can be left alone again, and what was not sent before is still there", async () => {
    const one = await start(GIVEN, JSON.stringify({ words: "Mine." }));
    one.answering.change();
    one.answering.write("In red.");
    one.answering.leaveIt();
    expect(one.state()).toMatchObject({ changing: false, draft: { choices: [], words: "Mine." } });
  });
});

describe("asking back and later", () => {
  it("keeps the question open and empties its own field alone", async () => {
    const one = await start();
    one.answering.write("In grey.");
    one.answering.ask(" Why? ");
    const asked = aQuestion({ turn: "t2", talk: [{ at: 1, by: "you", words: "Why?" }] });
    one.says[`POST ${AT}/ask-back`] = answered(asked);
    expect(await one.answering.askBack()).toBe(true);
    expect(one.sent).toEqual([{ address: `${AT}/ask-back`, body: { words: "Why?", turn: "t1" } }]);
    expect(one.state().draft).toMatchObject({ words: "In grey.", asking: "" });
    expect(await one.answering.askBack()).toBe(false);
  });
  it("finds what it asked where nobody said that it arrived", async () => {
    const one = await start(aQuestion({ talk: [{ at: 1, by: "you", words: "Why?" }] }));
    one.answering.ask("Why?");
    one.says[`POST ${AT}/ask-back`] = unreached;
    expect(await one.answering.askBack()).toBe(false);
    expect(one.state()).toMatchObject({ fault: { what: "ask", why: { kind: "not-arrived" } }, draft: { asking: "Why?" } });
    one.says[`GET ${AT}`] = answered(aQuestion({ talk: [1, 2].map((at) => ({ at, by: "you" as const, words: "Why?" })) }));
    expect(await one.answering.askBack()).toBe(true);
    expect(one.state().draft.asking).toBe("");
  });
  it("is put off, and taken back", async () => {
    const one = await start();
    const off = aQuestion({ state: "put_off", put_off: "You asked to be reminded this evening.", turn: "t2" });
    one.says[`POST ${AT}/later`] = answered(off);
    expect(await one.answering.putOff("evening")).toBe(true);
    expect(one.sent[0]?.body).toEqual({ when: "evening", turn: "t1" });
    one.says[`POST ${AT}/later`] = unreached;
    one.says[`GET ${AT}`] = answered(aQuestion({ turn: "t3" }));
    expect(await one.answering.putOff("now")).toBe(true);
    one.says[`POST ${AT}/later`] = conflict("It is evening already. Pick another time.");
    expect(await one.answering.putOff("evening")).toBe(false);
    expect(one.state().fault?.what).toBe("later");
    one.answering.forgive();
    expect(one.state().fault).toBeNull();
  });
});

describe("an answer that was spoken", () => {
  it("is sent as it was heard, with the pictures, and leaves typed words alone", async () => {
    const one = await start();
    one.answering.write("Typed before.");
    one.answering.add({ file: "f", kind: "photo" });
    one.says[`POST ${AT}/answer`] = answered(aQuestion({ state: "answered", answer: anAnswer({ where: "Answered by speaking", words: "but in grey.", files: ["f"] }) }));
    expect(await one.answering.sendSpoken({ id: "h1", choices: [1], words: "but in grey." })).toBe(true);
    expect(one.sent[0]?.body).toEqual({ choices: [1], words: "but in grey.", files: ["f"], spoken: "h1", turn: "t1" });
    expect(one.state().draft).toMatchObject({ words: "Typed before.", choices: [], files: [] });
  });
  it("can be corrected by typing, behind what was typed before", async () => {
    const one = await start();
    one.answering.correct({ choices: [2], words: "but in grey." });
    expect(one.state().draft).toMatchObject({ choices: [2], words: "but in grey." });
    one.answering.correct({ choices: [], words: "Or red." });
    expect(one.state().draft).toMatchObject({ choices: [2], words: "but in grey.\nOr red." });
  });
});

it("says why there is no question, and stops asking when it is left", async () => {
  const one = await start();
  one.says[`GET ${AT}`] = failed({ kind: "refused", says: "This question is not here any more.", status: 404 });
  await one.clock.pass(5000);
  expect(one.state().problem).toMatchObject({ says: "This question is not here any more." });
  let told = 0;
  one.answering.watch(() => (told += 1));
  one.answering.stop();
  await one.clock.pass(600_000);
  expect(told).toBe(0);
  expect(await one.answering.send()).toBe(false);
});

it("asks for nothing before it has the question", async () => {
  const { reader, sender, sent } = aHost({});
  const answering = createAnswering({ id: "q1", reader, sender, clock: createHandClock(), kept: createHandKept('{"words":"x","asking":"y"}') });
  expect([await answering.send(), await answering.askBack(), await answering.putOff("hour")]).toEqual([false, false, false]);
  answering.change();
  expect([sent, answering.state().changing]).toEqual([[], false]);
});

describe("a question that was open before", () => {
  /** Read once, left, and made anew over the same Mac, which has more to say or nothing yet. */
  async function again(says: Answer<unknown> | Promise<Answer<unknown>>) {
    const recorded: Record<string, Answer<unknown>> = { [`GET ${AT}`]: answered(OPEN) };
    const { reader, sender, sent, clock } = aHost(recorded);
    const make = () => createAnswering({ id: "q1", reader, sender, clock, kept: createHandKept(null) });
    const first = make();
    first.start();
    await settled();
    first.stop();
    recorded[`GET ${AT}`] = says as Answer<unknown>;
    return { answering: make(), recorded, sent, clock };
  }

  it("is there at once, and nothing is sent from it until the Mac has said it again: its agent may have replied", async () => {
    let come: (answer: Answer<unknown>) => void = () => undefined;
    const { answering, recorded, sent } = await again(new Promise((then) => (come = then)));
    expect(answering.state()).toMatchObject({ question: OPEN, problem: null, fault: null });
    answering.start();
    answering.pick([1]);
    answering.ask("Why?");
    recorded[`POST ${AT}/answer`] = answered(GIVEN);
    const why = { kind: "not-looked" };
    expect(await answering.send()).toBe(false);
    expect(answering.state()).toMatchObject({ fault: { what: "answer", why }, draft: { choices: [1], asking: "Why?" } });
    expect(await answering.sendSpoken({ id: "h1", choices: [1], words: "" })).toBe(false);
    expect(await answering.askBack()).toBe(false);
    expect(answering.state().fault).toEqual({ what: "ask", why });
    expect(await answering.putOff("hour")).toBe(false);
    expect(answering.state().fault).toEqual({ what: "later", why });
    expect(sent).toEqual([]);
    const replied = aQuestion({ talk: [{ at: 1, by: "agent", words: "Because." }] });
    come(answered(replied));
    await settled();
    expect(answering.state()).toMatchObject({ question: replied, fault: null });
    expect(await answering.send()).toBe(true);
    expect(sent.at(-1)?.body).toMatchObject({ choices: [1], turn: OPEN.turn });
    expect(answering.state().question).toEqual(GIVEN);
    answering.stop();
  });
  it("is one from before again where its screen was put away and begun anew", async () => {
    const { answering, recorded, sent } = await again(answered(aQuestion()));
    answering.start();
    await settled();
    answering.pick([1]);
    answering.stop();
    recorded[`GET ${AT}`] = new Promise(() => undefined) as never;
    answering.start();
    expect(await answering.send()).toBe(false);
    expect([answering.state().fault?.why.kind, sent]).toEqual(["not-looked", []]);
    answering.stop();
  });
  it("goes with the first read that is told it is gone, whatever was tapped while that was on its way", async () => {
    let come: (answer: Answer<unknown>) => void = () => undefined;
    const { answering } = await again(new Promise((then) => (come = then)));
    answering.start();
    answering.write("In grey.");
    await answering.send();
    come(failed({ kind: "refused", says: "It is gone.", status: 404 }));
    await settled();
    expect(answering.state()).toMatchObject({ question: null, problem: { kind: "refused" }, draft: { words: "In grey." } });
    answering.stop();
  });
  it("goes where it is not there any more, with the Mac's words in its place", async () => {
    const { answering } = await again(failed({ kind: "refused", says: "It is gone.", status: 404 }));
    answering.start();
    await settled();
    expect(answering.state()).toMatchObject({ question: null, problem: { kind: "refused", says: "It is gone." } });
    answering.stop();
  });
  it("stays as the Mac answered it when something was sent on it, whatever it says after that", async () => {
    const { answering, recorded, clock } = await again(answered(aQuestion()));
    answering.start();
    await settled();
    answering.pick([1]);
    recorded[`POST ${AT}/answer`] = answered(GIVEN);
    await answering.send();
    recorded[`GET ${AT}`] = failed({ kind: "unpaired" });
    await clock.pass(60_000);
    expect(answering.state()).toMatchObject({ question: GIVEN, problem: { kind: "unpaired" } });
    answering.stop();
  });
  it("stays where nobody answers, and once the Mac has said it again", async () => {
    const { answering, recorded, clock } = await again(unreached);
    answering.start();
    await settled();
    expect(answering.state()).toMatchObject({ question: OPEN, problem: { kind: "unreached" } });
    recorded[`GET ${AT}`] = answered(aQuestion());
    await clock.pass(10_000);
    recorded[`GET ${AT}`] = failed({ kind: "unpaired" });
    await clock.pass(5000);
    expect(answering.state()).toMatchObject({ question: aQuestion(), problem: { kind: "unpaired" } });
    answering.stop();
  });
});
