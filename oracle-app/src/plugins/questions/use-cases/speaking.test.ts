import { describe, expect, it } from "vitest";
import { createHandClock, settled } from "../../../../tests/hand-clock";
import { aHost } from "../../../../tests/a-host";
import { type Answer, answered, failed } from "../../../sdk/entities";
import { aHearing } from "../tests/a-question";
import type { Spoken } from "./answering";
import type { Recorded, Recorder, RecorderFault, Voice } from "./ports";
import { createSpeaking } from "./speaking";

const SPEECH = "/api/v1/questions/q1/speech";
const LINES = ["How should they be drawn?", "1: Smaller."];
const working = aHearing({ state: "working", text: "", says: null, choices: [], words: "" });

function start(says: Record<string, Answer<unknown>> = {}, { voice = true, fault = null as RecorderFault | null } = {}) {
  const { reader, sender, sent } = aHost(says);
  const clock = createHandClock();
  const said: string[] = [];
  let over: (() => void) | null = null;
  const speaker: Voice = {
    has: async () => voice,
    say: (lines) => (said.push(...lines), new Promise((done) => (over = done))),
    stop: () => (over?.(), void (over = null)),
  };
  const asked: { most: number; word: boolean }[] = [];
  let give: ((sound: Recorded) => void) | null = null;
  const open = { mic: false };
  const recorder: Recorder = {
    async start(how) {
      asked.push(how);
      if (fault !== null) return fault;
      open.mic = true;
      const sound = new Promise<Recorded>((done) => (give = (what) => (open.mic = false, done(what))));
      return { sound, stop: () => give?.(new Blob(["RIFF"], { type: "audio/wav" })) };
    },
  };
  const answers: Spoken[] = [];
  const speaking = createSpeaking({
    id: "q1", language: "en", reader, sender, clock, voice: speaker, recorder,
    send: async (heard) => (answers.push(heard), true),
  });
  return {
    speaking, clock, said, asked, answers, sent, open, says, state: speaking.state,
    give: async (what: Recorded) => (give?.(what), await settled()),
    readOut: async () => (over?.(), await settled()),
  };
}

async function heard(says: Record<string, Answer<unknown>> = {}, how = {}) {
  const one = start({ [`POST ${SPEECH}?of=answer`]: answered(aHearing()), ...says }, how);
  await one.speaking.ready();
  void one.speaking.speak();
    await settled();
  one.speaking.finish();
  await settled();
  return one;
}

describe("reading aloud", () => {
  it("makes no sound before Listen, and opens no microphone after it", async () => {
    const one = start();
    await one.speaking.ready();
    expect([one.state().step, one.state().voice, one.said]).toEqual(["ready", "there", []]);
    void one.speaking.listen(LINES);
    expect([one.state().step, one.said]).toEqual(["reading", LINES]);
    await one.readOut();
    expect([one.state().step, one.asked, one.open.mic]).toEqual(["ready", [], false]);
  });
  it("says where the device has no voice of its own, and reads nothing", async () => {
    const one = start({}, { voice: false });
    await one.speaking.ready();
    await one.speaking.listen(LINES);
    expect([one.state().voice, one.said]).toEqual(["none", []]);
  });
  it("stops when somebody speaks, or stops it", async () => {
    const one = start();
    await one.speaking.ready();
    void one.speaking.listen(LINES);
    one.speaking.quiet();
    await settled();
    expect(one.state().step).toBe("ready");
    void one.speaking.listen(LINES);
    void one.speaking.speak();
    await settled();
    expect(one.state().step).toBe("listening");
  });
});

describe("speaking", () => {
  it("records until it is stopped, and says what it understood before anything counts", async () => {
    const one = start({ [`POST ${SPEECH}?of=answer`]: answered(working), [`GET ${SPEECH}/h1`]: answered(working) });
    await one.speaking.ready();
    void one.speaking.speak();
    await settled();
    expect([one.state().step, one.asked]).toEqual(["listening", [{ most: 120, word: false }]]);
    one.speaking.finish();
    await settled();
    expect(one.state().step).toBe("writing");
    await one.clock.pass(3000);
    expect(one.state().step).toBe("writing");
    one.says[`GET ${SPEECH}/h1`] = answered(aHearing());
    await one.clock.pass(1000);
    expect(one.state()).toMatchObject({ step: "understood", heard: { text: "The first one, but in grey." } });
    expect([one.said, one.answers]).toEqual([["Smaller. But in grey."], []]);
  });
  it.each(["refused", "missing", "unable"] as const)("says why there is no microphone: %s", async (fault) => {
    const one = start({}, { fault });
    void one.speaking.speak();
    await settled();
    expect(one.state()).toMatchObject({ step: "ready", fault: { kind: fault } });
  });
  it.each(["interrupted", "unreadable"] as const)("says that a recording was %s, and sends none of it", async (what) => {
    const one = start();
    void one.speaking.speak();
    await settled();
    await one.give(what);
    expect(one.state()).toMatchObject({ step: "ready", fault: { kind: what } });
    expect(one.sent).toEqual([]);
  });
  it("says why nothing was heard, and why the Mac took nothing", async () => {
    const nothing = aHearing({ state: "nothing", why: "Nothing was heard. Say it again, closer to the phone.", says: null });
    const one = await heard({ [`POST ${SPEECH}?of=answer`]: answered(nothing) });
    expect(one.state()).toMatchObject({ step: "ready", fault: { kind: "nothing", says: nothing.why } });
    const two = await heard({ [`POST ${SPEECH}?of=answer`]: failed({ kind: "refused", says: "Another recording is still being written down.", status: 409 }) });
    expect(two.state()).toMatchObject({ step: "ready", fault: { kind: "refused-by-mac", says: "Another recording is still being written down." } });
    const three = await heard({ [`POST ${SPEECH}?of=answer`]: failed({ kind: "unreached" }) });
    expect(three.state()).toMatchObject({ step: "ready", fault: { kind: "unreached" } });
  });
  it("asks again where the Mac is silent for a while, and gives up in the end", async () => {
    const one = await heard({ [`POST ${SPEECH}?of=answer`]: answered(working) });
    await one.clock.pass(20_000);
    expect(one.state().step).toBe("writing");
    await one.clock.pass(120_000);
    expect(one.state()).toMatchObject({ step: "ready", fault: { kind: "unreached" } });
  });
  it("lets everything go when it is left", async () => {
    const one = start({ [`POST ${SPEECH}?of=answer`]: answered(aHearing()) });
    void one.speaking.speak();
    await settled();
    one.speaking.leave();
    await settled();
    expect([one.open.mic, one.sent, one.state().step]).toEqual([false, [], "ready"]);
  });
  it("lets a microphone go that is given only after it was left", async () => {
    const one = start();
    const asked = one.speaking.speak();
    one.speaking.leave();
    await asked;
    await settled();
    expect([one.open.mic, one.state().step, one.sent]).toEqual([false, "ready", []]);
  });
});

describe("the yes", () => {
  it("is listened for once it was read back, and a whole yes sends just what was heard", async () => {
    const one = await heard({ [`POST ${SPEECH}?of=yes`]: answered(aHearing({ id: "h2", yes: true, says: null })) });
    expect(one.state()).toMatchObject({ step: "understood", yes: "reading" });
    await one.readOut();
    expect(one.state().yes).toBe("listening");
    expect(one.asked[1]).toEqual({ most: 10, word: true });
    one.speaking.finish();
    await settled();
    expect(one.answers).toEqual([{ id: "h1", choices: [1], words: "but in grey." }]);
  });
  it.each([
    aHearing({ id: "h2", yes: false, says: null }),
    aHearing({ id: "h2", state: "nothing", why: "Nothing was heard.", says: null }),
  ])("is none where it was anything else, and nothing is sent", async (second) => {
    const one = await heard({ [`POST ${SPEECH}?of=yes`]: answered(second) });
    await one.readOut();
    one.speaking.finish();
    await settled();
    expect(one.state()).toMatchObject({ step: "understood", yes: "unclear" });
    expect(one.answers).toEqual([]);
    void one.speaking.sayYes();
    await settled();
    expect(one.state().yes).toBe("listening");
  });
  it("is a tap just as well, and closes the microphone", async () => {
    const one = await heard();
    await one.readOut();
    expect(await one.speaking.yes()).toBe(true);
    await settled();
    expect([one.answers.length, one.open.mic]).toEqual([1, false]);
    expect(one.sent.filter((each) => each.address.endsWith("of=yes"))).toEqual([]);
  });
  it("is none before anything was understood", async () => {
    const one = start();
    expect(await one.speaking.yes()).toBe(false);
    await one.speaking.sayYes();
    expect([one.answers, one.asked]).toEqual([[], []]);
  });
  it("is not listened for where nothing could be read back", async () => {
    const one = await heard({}, { voice: false });
    expect(one.state()).toMatchObject({ step: "understood", yes: "asked" });
    expect(one.asked).toHaveLength(1);
  });
  it("is asked anew after it was said again", async () => {
    const one = await heard();
    void one.speaking.speak();
    await settled();
    expect(one.state()).toMatchObject({ step: "listening", heard: null });
  });
  it("leaves the tap where the microphone is gone by then", async () => {
    const one = await heard();
    await one.readOut();
    await one.give("interrupted");
    expect(one.state()).toMatchObject({ step: "understood", yes: "unclear" });
  });
});
