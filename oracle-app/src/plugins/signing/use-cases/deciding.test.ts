import { describe, expect, it, onTestFinished, vi } from "vitest";
import { aHost, createHandKept, onDeed } from "../../../../tests/a-host";
import { textOf } from "../entities/draft";
import type { Signoff } from "../entities/contract";
import { ASK, ASKED_INSTEAD, DECLINED, ENDED, PLAIN, SIGNED, SIGNOFF, UNREACHED, WAYS, aMacWith, answered, bodies, later, refused, settled } from "../tests/a-desk";
import { createDeciding } from "./deciding";

async function start(first: Signoff = SIGNOFF, before: string | null = null) {
  const at = { ...aMacWith(aHost()), kept: createHandKept(before) };
  at.mac["/request"] = () => answered(first);
  const deciding = createDeciding({ id: SIGNOFF.id, ...at });
  deciding.start();
  await settled();
  return { at, deciding, state: deciding.state };
}

describe("a yes", () => {
  it("asks the passkey in the tap itself, and sends what it gave with the request, once", async () => {
    const { at, deciding, state } = await start();
    const asked: unknown[] = [];
    const { assert } = at.passkey;
    at.passkey.assert = (...ask: unknown[]) => (asked.push(...ask), assert());
    at.mac["/sign"] = () => answered(SIGNED);
    const first = deciding.sign();
    // Before anything was waited for: a browser takes it only inside the tap.
    expect([asked, at.busy.held(), state().doing]).toEqual([[ASK], true, { what: "sign" }]);
    await Promise.all([first, deciding.sign(), deciding.decline(null), deciding.decline("file")]);
    expect(at.sent).toEqual([
      { to: "/sign", body: { request: ASK.request, key_id: "aw", authenticator_data: "YQ", client_data_json: "Yg", signature: "cw" } },
    ]);
    expect(state()).toMatchObject({ request: SIGNED, doing: null, answered: { what: "sign" } });
    expect(at.busy.held()).toBe(false);
    await deciding.sign();
    expect(at.sent).toHaveLength(1);
  });
  it("is not there where no passkey can be asked", async () => {
    const { at, deciding } = await start(PLAIN);
    await deciding.sign();
    expect(at.sent).toEqual([]);
  });
  it.each(["not-given", "failed"] as const)("that got no passkey says so and may be tried again: %s", async (fault) => {
    const { at, deciding, state } = await start();
    const { assert } = at.passkey;
    at.passkey.assert = async () => fault;
    await deciding.sign();
    expect(state()).toMatchObject({ doing: null, fault: { deed: { what: "sign" }, why: { kind: fault } }, answered: null });
    at.passkey.assert = assert;
    at.mac["/sign"] = () => answered(SIGNED);
    await deciding.sign();
    expect(state()).toMatchObject({ fault: null, answered: { what: "sign" } });
  });
  it("that was refused says why, and looks how the request stands now", async () => {
    const { at, deciding, state } = await start();
    at.mac["/sign"] = () => refused("The request ended.");
    at.mac["/request"] = () => answered(ENDED);
    await deciding.sign();
    await settled();
    expect(state()).toMatchObject({ request: ENDED, fault: { why: { kind: "refused", says: "The request ended." } }, answered: null });
  });
});

describe("an answer nobody confirmed", () => {
  it("is looked for, and found", async () => {
    const { at, deciding, state } = await start();
    at.mac["/request"] = () => UNREACHED;
    void deciding.sign();
    await settled();
    expect(state()).toMatchObject({ unsure: true, doing: { what: "sign" } });
    await at.clock.pass(5000);
    expect(state().unsure).toBe(true);
    at.mac["/request"] = () => answered(SIGNED);
    await at.clock.pass(5000);
    expect(state()).toMatchObject({ unsure: false, doing: null, fault: null, answered: { what: "sign" }, request: SIGNED });
    expect(bodies(at, "/sign")).toHaveLength(1);
  });
  it("is never shown as somebody else's on the way, which would close the row it was asked in", async () => {
    const { at, deciding, state } = await start();
    const seen: boolean[] = [];
    deciding.watch(() => seen.push(state().request?.state !== "open" && state().answered === null));
    at.mac["/request"] = () => answered(ASKED_INSTEAD);
    await deciding.decline("file");
    expect([state().answered, seen.includes(true)]).toEqual([{ what: "decline", way: "file" }, false]);
    const { at: other, deciding: told, state: now } = await start();
    told.watch(() => seen.push(now().request?.state !== "open" && now().answered === null));
    other.mac["/decline"] = () => answered(ASKED_INSTEAD);
    await told.decline("file");
    expect([now().answered, seen.includes(true)]).toEqual([{ what: "decline", way: "file" }, false]);
  });
  it("is offered again where the Mac knows of none", async () => {
    const { deciding, state } = await start();
    deciding.write("file", "Only here.");
    await deciding.decline("file");
    const deed = { what: "decline", way: "file" };
    expect(state()).toMatchObject({ unsure: false, doing: null, fault: { deed, why: { kind: "not-arrived" } } });
    expect(state().draft.more).toEqual({ file: "Only here." });
  });
  it("is not taken for the user's own where somebody else answered meanwhile", async () => {
    const { at, deciding, state } = await start();
    at.mac["/request"] = () => answered(DECLINED);
    await deciding.sign();
    expect(state()).toMatchObject({ request: DECLINED, doing: null, answered: null, fault: null });
  });
  it("ends in the Mac's own words where it does not know the request any more", async () => {
    const { at, deciding, state } = await start();
    at.mac["/request"] = () => refused("There is no such request.", 404);
    await deciding.decline(null);
    expect(state()).toMatchObject({ doing: null, unsure: false, problem: { kind: "refused", says: "There is no such request." } });
  });
});

describe("a no", () => {
  it("takes the note along, or null for none, and nothing of it is kept after that", async () => {
    const { at, deciding, state } = await start();
    at.mac["/decline"] = () => answered(DECLINED);
    deciding.write(null, " Not this month. ");
    expect(at.kept.read()).not.toBeNull();
    await deciding.decline(null);
    expect(bodies(at, "/decline")).toEqual([{ request: SIGNOFF.id, note: "Not this month.", way: null }]);
    expect(state().answered).toEqual({ what: "decline", way: null });
    expect([state().draft.note, at.kept.read()]).toEqual(["", null]);
    const { at: other, deciding: silent } = await start(PLAIN);
    other.mac["/decline"] = () => answered(DECLINED);
    await silent.decline(null);
    expect(bodies(other, "/decline")).toEqual([{ request: SIGNOFF.id, note: null, way: null }]);
  });
  it("may ask for another way, with what was typed to that way, and keeps the ways on the screen", async () => {
    const { at, deciding, state } = await start();
    at.mac["/decline"] = () => answered(ASKED_INSTEAD);
    deciding.write(null, "A note of the other field.");
    deciding.write("file", "Only here.");
    await deciding.decline("file");
    expect(bodies(at, "/decline")).toEqual([{ request: SIGNOFF.id, note: "Only here.", way: "file" }]);
    expect(state()).toMatchObject({ answered: { what: "decline", way: "file" }, others: WAYS });
  });
  it("is not sent once the request is over", async () => {
    const { at, deciding } = await start(ENDED);
    await deciding.decline(null);
    await deciding.sign();
    expect(at.sent).toEqual([]);
  });
});

describe("what is typed", () => {
  it("outlives a refresh, a refusal and a reload", async () => {
    const { at, deciding, state } = await start();
    deciding.write(null, "Not now.");
    deciding.write("file", "Only here.");
    await at.clock.pass(5000);
    at.mac["/decline"] = () => refused("That way is not possible any more.", 400);
    await deciding.decline("file");
    expect(state().draft).toEqual({ note: "Not now.", more: { file: "Only here." } });
    const again = await start(SIGNOFF, at.kept.read());
    expect(again.state().draft).toEqual(state().draft);
  });
  it("is there and not sent where the request was answered elsewhere", async () => {
    const { at, deciding, state } = await start(SIGNOFF, textOf({ note: "Not now.", more: {} }));
    at.mac["/request"] = () => answered(SIGNED);
    await at.clock.pass(5000);
    expect(state()).toMatchObject({ request: SIGNED, answered: null, draft: { note: "Not now." } });
    expect(deciding.state().doing).toBeNull();
  });
  it("lets a fault be put away", async () => {
    const { at, deciding, state } = await start();
    at.mac["/decline"] = () => refused("No.");
    await deciding.decline(null);
    expect(state().fault).not.toBeNull();
    deciding.forgive();
    expect(state().fault).toBeNull();
  });
});

describe("the newest", () => {
  it("is never covered by a read that began before it, nor by a read that failed after it", async () => {
    const { at, deciding, state } = await start();
    const slow = later<Signoff>();
    at.mac["/request"] = slow.say;
    void deciding.wake();
    at.mac["/decline"] = () => answered(DECLINED);
    await deciding.decline(null);
    at.mac["/request"] = () => UNREACHED;
    slow.come(answered(SIGNOFF));
    await settled();
    expect(state()).toMatchObject({ request: DECLINED, problem: { kind: "unreached" } });
  });
  it("is asked for no more once the screen is gone", async () => {
    const { at, deciding } = await start();
    at.mac["/request"] = () => UNREACHED;
    void deciding.decline(null);
    await settled();
    deciding.stop();
    const before = at.looks.length;
    await at.clock.pass(60_000);
    expect(at.looks).toHaveLength(before);
  });
});

describe("a sign-off that was open before", () => {
  it("is there at once, and can be answered: the Mac judges it", async () => {
    const { at, deciding } = await start();
    deciding.stop();
    at.mac["/request"] = () => new Promise(() => undefined);
    const again = createDeciding({ id: SIGNOFF.id, ...at });
    expect(again.state()).toMatchObject({ request: SIGNOFF, others: SIGNOFF.others, problem: null });
    again.start();
    at.mac["/sign"] = () => refused("The request ended.");
    void again.sign();
    await settled();
    expect(again.state()).toMatchObject({ fault: { why: { says: "The request ended." } }, answered: null });
  });
  it("goes where the Mac knows it no more, unless it was the answer to what was sent", async () => {
    const { at, deciding } = await start();
    deciding.stop();
    at.mac["/request"] = () => refused("There is no such request.", 404);
    const again = createDeciding({ id: SIGNOFF.id, ...at });
    again.start();
    await settled();
    expect(again.state()).toMatchObject({ request: null, problem: { kind: "refused" } });
  });
  it("tells other screens once something has come of it, and not with each look", async () => {
    const { at, state, deciding } = await start();
    const told = vi.fn();
    onTestFinished(onDeed(told));
    const looks = async (now: Signoff) => {
      at.mac["/request"] = () => answered(now);
      await deciding.wake();
      return told.mock.calls.splice(0).length;
    };
    expect(await looks(SIGNOFF)).toBe(0);
    expect(await looks(SIGNED)).toBe(1);
    expect(await looks(SIGNED)).toBe(0);
    // What was signed has run: it stands as before, and more is said of it.
    expect(await looks({ ...SIGNED, said: { ...SIGNED.said!, says: ["It is done."] } })).toBe(1);
    expect(state().request?.state).toBe("signed");
  });
});
