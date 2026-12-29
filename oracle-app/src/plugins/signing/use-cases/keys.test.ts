import { describe, expect, it, vi } from "vitest";
import { aHost } from "../../../../tests/a-host";
import type { Signers } from "../entities/contract";
import {
  APPROVED, ASKS, CHANGE, LAPTOP, MAKING, PHONE, QUIET, REMOVED, SIGNERS, TABLET, UNREACHED,
  aMacWith, answered, bodies, later, refused, settled,
} from "../tests/a-desk";
import { createMaking } from "./making";
import { createRemoving } from "./removing";
import { createKeyRing, createSignersRead } from "./signers";

async function start(first: Signers = SIGNERS) {
  const at = aMacWith(aHost());
  at.mac["/signers"] = () => answered(first);
  const signers = createSignersRead(at.reader, at.clock);
  signers.start();
  await settled();
  return { at, signers };
}

describe("a passkey that waits", () => {
  const ring = async () => {
    const { at, signers } = await start();
    return { at, ring: createKeyRing({ ...at, signers }), signers };
  };
  it("is approved with another one, asked in the tap, once", async () => {
    const { at, ring: keys, signers } = await ring();
    const assert = vi.spyOn(at.passkey, "assert");
    at.mac["/signers/approve"] = () => answered(APPROVED);
    const first = keys.approve(TABLET);
    expect(assert).toHaveBeenCalledWith(TABLET.ask);
    await Promise.all([first, keys.approve(TABLET), keys.refuse(TABLET)]);
    expect(at.sent.map(({ to }) => to)).toEqual(["/signers/approve"]);
    expect(bodies(at, "/signers/approve")).toMatchObject([{ request: "p1", signature: "cw" }]);
    expect(keys.state()).toMatchObject({ doing: null, last: { what: "approve", key: TABLET }, fault: null });
    expect(signers.state().data).toEqual(APPROVED);
  });
  it("is dropped at once, without a passkey", async () => {
    const { at, ring: keys, signers } = await ring();
    at.mac["/signers/refuse"] = () => answered(QUIET);
    await keys.refuse(TABLET);
    expect(bodies(at, "/signers/refuse")).toEqual([{ pending: "p1" }]);
    expect(keys.state().last).toEqual({ what: "refuse", key: TABLET });
    expect(signers.state().data?.waiting).toEqual([]);
  });
  it("says what went wrong beside the one it is about", async () => {
    const { at, ring: keys } = await ring();
    at.passkey.assert = async () => "not-given";
    await keys.approve(TABLET);
    expect(keys.state()).toMatchObject({ fault: { pending: "p1", why: { kind: "not-given" } }, last: null });
    at.mac["/signers/refuse"] = () => refused("It is gone already.", 404);
    await keys.refuse(TABLET);
    expect(keys.state().fault).toMatchObject({ why: { says: "It is gone already." } });
    await keys.approve({ ...TABLET, ask: null });
    expect(bodies(at, "/signers/approve")).toEqual([]);
  });
  it("is looked for where nobody answered, and found approved, gone, or as it was", async () => {
    const { at, ring: keys } = await ring();
    await keys.approve(TABLET);
    expect(keys.state()).toMatchObject({ unsure: false, fault: { why: { kind: "not-arrived" } }, last: null });
    at.mac["/signers"] = () => answered(APPROVED);
    await keys.approve(TABLET);
    expect(keys.state()).toMatchObject({ fault: null, last: { what: "approve" } });
    const { at: other, ring: more } = await ring();
    other.mac["/signers"] = () => answered(QUIET);
    // Somebody else said no to it: this yes came to nothing, and nothing says otherwise.
    await more.approve(TABLET);
    expect(more.state()).toMatchObject({ fault: null, last: null });
    await more.refuse(TABLET);
    expect(more.state().last).toMatchObject({ what: "refuse" });
  });
  it("is told from itself: another that can sign by now is not this one", async () => {
    const { at, ring: keys } = await ring();
    const mac = { ...LAPTOP, signer: "k4", devices: ["Ada’s Mac"] };
    at.mac["/signers"] = () => answered({ ...QUIET, keys: [PHONE, LAPTOP, mac] });
    await keys.approve(TABLET);
    expect(keys.state()).toMatchObject({ doing: null, fault: null, last: null });
  });
  it("can sign by the yes that was sent, also where the list said so before the silence was over", async () => {
    const { at, ring: keys } = await ring();
    const slow = later<Signers>();
    at.mac["/signers/approve"] = slow.say;
    const asked = keys.approve(TABLET);
    await settled();
    at.mac["/signers"] = () => answered(APPROVED);
    await at.clock.pass(5000);
    slow.come(UNREACHED);
    await asked;
    expect(keys.state()).toMatchObject({ fault: null, last: { what: "approve" } });
  });
  it("is not said to be gone where it was approved elsewhere before the no came", async () => {
    const { at, ring: keys } = await ring();
    at.mac["/signers"] = () => answered(APPROVED);
    await keys.refuse(TABLET);
    expect(keys.state()).toMatchObject({ doing: null, fault: null, last: null });
  });
});

describe("a list that was open before", () => {
  /** Read once, left, and made anew over the same Mac, which has more to say or nothing yet. */
  const again = async () => {
    const { at, signers: first } = await start();
    first.stop();
    const slow = later<Signers>();
    at.mac["/signers"] = slow.say;
    const signers = createSignersRead(at.reader, at.clock);
    return { at, slow, signers, ring: createKeyRing({ ...at, signers }) };
  };
  const why = { kind: "not-looked" };
  it("is there at once, and nothing is sent from it, nor a passkey asked, until the Mac has said it again", async () => {
    const { at, slow, signers, ring } = await again();
    const assert = vi.spyOn(at.passkey, "assert");
    signers.start();
    expect(signers.state().data).toEqual(SIGNERS);
    await ring.approve(TABLET);
    expect(ring.state()).toMatchObject({ doing: null, last: null, fault: { pending: "p1", why } });
    await ring.refuse(TABLET);
    expect(ring.state()).toMatchObject({ doing: null, last: null, fault: { pending: "p1", why } });
    expect([at.sent, assert.mock.calls]).toEqual([[], []]);
    slow.come(answered(SIGNERS));
    await settled();
    expect(ring.state().fault).toBeNull();
    at.mac["/signers/approve"] = () => answered(APPROVED);
    await ring.approve(TABLET);
    expect(ring.state().last).toMatchObject({ what: "approve" });
  });
  it("is one from before while nobody answers, and again once its screen was put away", async () => {
    const { at, slow, signers, ring } = await again();
    signers.start();
    await ring.refuse(TABLET);
    slow.come(UNREACHED);
    await settled();
    // A silence says nothing of how it stands.
    expect(ring.state().fault).toMatchObject({ why });
    await ring.refuse(TABLET);
    expect(ring.state().fault).toMatchObject({ why });
    at.mac["/signers"] = () => answered(SIGNERS);
    await at.clock.pass(10_000);
    expect(ring.state().fault).toBeNull();
    signers.stop();
    const slower = later<Signers>();
    at.mac["/signers"] = slower.say;
    signers.start();
    await ring.refuse(TABLET);
    expect([ring.state().fault?.why, at.sent]).toEqual([why, []]);
  });
  it("leaves standing why something else came to nothing when the Mac says it once more", async () => {
    const { at, slow, signers, ring } = await again();
    signers.start();
    slow.come(answered(SIGNERS));
    await settled();
    at.passkey.assert = async () => "not-given";
    await ring.approve(TABLET);
    await signers.wake();
    expect(ring.state().fault).toMatchObject({ why: { kind: "not-given" } });
  });
  it("makes no passkey ready before the Mac has said who waits: one of another device would be taken for this one", async () => {
    const { at, slow, signers } = await again();
    signers.start();
    const one = createMaking({ ...at, signers });
    one.start();
    await settled();
    expect(one.state()).toMatchObject({ step: "preparing", unprepared: null });
    const theirs = { ...TABLET, pending: "p7", device: "Ada’s Mac", at: TABLET.at + 60 };
    const now = { ...SIGNERS, waiting: [TABLET, theirs] };
    slow.come(answered(now));
    await settled();
    expect(one.state().step).toBe("ready");
    at.mac["/signers"] = () => answered(now);
    await one.make("Ada");
    expect(one.state()).toMatchObject({ made: null, fault: { kind: "not-arrived" } });
  });
  it("is said again by whatever the Mac answers with it, not by its own look alone", async () => {
    const { at, slow, signers, ring } = await again();
    signers.start();
    slow.come(UNREACHED);
    await settled();
    expect(signers.isSaid()).toBe(false);
    at.mac["/signers"] = () => answered(SIGNERS);
    const one = createMaking({ ...at, signers });
    one.start();
    await settled();
    expect(one.state().step).toBe("ready");
    at.mac["/signers/refuse"] = () => answered(QUIET);
    await ring.refuse(TABLET);
    expect(ring.state()).toMatchObject({ fault: null, last: { what: "refuse" } });
  });
  it("begins nothing for a sheet that was closed meanwhile", async () => {
    const { at, slow, signers } = await again();
    signers.start();
    const one = createMaking({ ...at, signers });
    one.start();
    await settled();
    one.stop();
    slow.come(answered(SIGNERS));
    await settled();
    expect(one.state().step).toBe("preparing");
    await at.clock.pass(300_000);
    expect(bodies(at, "/signers/begin")).toHaveLength(1);
  });
});

describe("making one", () => {
  const making = async (first: Signers = QUIET) => {
    const { at, signers } = await start(first);
    const one = createMaking({ ...at, signers });
    one.start();
    await settled();
    return { at, signers, making: one };
  };
  it("is made in the tap itself, from what was fetched before it, and waits then", async () => {
    const { at, making: one, signers } = await making();
    const create = vi.spyOn(at.passkey, "create");
    at.mac["/signers/add"] = () => answered(SIGNERS);
    expect(one.state().step).toBe("ready");
    const first = one.make("Ada");
    expect(create).toHaveBeenCalledWith({ challenge: "Yw", rp_id: "mac.example", user_id: "dQ", name: "Ada" });
    expect([one.state().step, at.busy.held()]).toEqual(["asking", true]);
    await Promise.all([first, one.make("Ada")]);
    expect(bodies(at, "/signers/add")).toEqual([{ challenge_id: "c1", name: "Ada", attestation_object: "YQ", client_data_json: "Yg" }]);
    expect(one.state()).toMatchObject({ step: "made", made: TABLET, fault: null });
    expect([signers.state().data, at.busy.held()]).toEqual([SIGNERS, false]);
  });
  it("makes nothing without a name, nor before the Mac has said from what", async () => {
    const { at, making: one } = await making();
    const create = vi.spyOn(at.passkey, "create");
    await one.make("  ");
    const slow = later<typeof MAKING>();
    at.mac["/signers/begin"] = slow.say;
    await at.clock.pass(120_000);
    expect(one.state().step).toBe("preparing");
    await one.make("Ada");
    expect(create).not.toHaveBeenCalled();
    slow.come(answered({ ...MAKING, challenge_id: "c2" }));
    await settled();
    expect(one.state().step).toBe("ready");
  });
  it("fetches anew before it runs out, however wrong this device's clock is", async () => {
    const { at } = await making();
    await at.clock.pass(119_000);
    expect(bodies(at, "/signers/begin")).toHaveLength(1);
    await at.clock.pass(1000);
    expect(bodies(at, "/signers/begin")).toHaveLength(2);
    const behind = await making();
    behind.at.mac["/signers/begin"] = () => answered({ ...MAKING, expires: 1 });
    await behind.at.clock.pass(120_000);
    const before = bodies(behind.at, "/signers/begin").length;
    await behind.at.clock.pass(19_000);
    expect(bodies(behind.at, "/signers/begin")).toHaveLength(before);
    await behind.at.clock.pass(1000);
    expect(bodies(behind.at, "/signers/begin")).toHaveLength(before + 1);
  });
  it("looks whether it still holds when somebody is back", async () => {
    const { at, making: one } = await making();
    one.wake();
    expect(bodies(at, "/signers/begin")).toHaveLength(1);
    const now = at.clock.now() + 200_000;
    // A phone in a pocket: its clock went on, and no timer did.
    at.clock.now = () => now;
    one.wake();
    expect(bodies(at, "/signers/begin")).toHaveLength(2);
  });
  it.each(["not-given", "failed", "unavailable"] as const)("says why there is none, and is ready again: %s", async (fault) => {
    const { at, making: one } = await making();
    at.passkey.create = async () => fault;
    await one.make("Ada");
    await settled();
    expect(one.state()).toMatchObject({ step: "ready", fault: { kind: fault }, made: null });
    expect(bodies(at, "/signers/add")).toEqual([]);
  });
  it("says what the Mac refused, and begins with a new challenge", async () => {
    const { at, making: one } = await making();
    at.mac["/signers/add"] = () => refused("It took too long. Try again.", 400);
    await one.make("Ada");
    await settled();
    expect(one.state()).toMatchObject({ step: "ready", fault: { says: "It took too long. Try again." } });
    expect(bodies(at, "/signers/begin")).toHaveLength(2);
  });
  it("looks for the new one where nobody answered", async () => {
    const { at, making: one } = await making();
    at.mac["/signers"] = () => UNREACHED;
    void one.make("Ada");
    await settled();
    expect(one.state()).toMatchObject({ step: "sending", unsure: true });
    at.mac["/signers"] = () => answered(SIGNERS);
    await at.clock.pass(5000);
    expect(one.state()).toMatchObject({ step: "made", made: TABLET, unsure: false });
    const { making: other } = await making();
    await other.make("Ada");
    expect(other.state()).toMatchObject({ fault: { kind: "not-arrived" }, made: null });
  });
  it("says so while it cannot be prepared, and tries again by itself where nobody answers", async () => {
    const { at, signers } = await start(QUIET);
    at.mac["/signers/begin"] = () => UNREACHED;
    const one = createMaking({ ...at, signers });
    one.start();
    await settled();
    expect(one.state()).toMatchObject({ step: "preparing", unprepared: { kind: "unreached" } });
    at.mac["/signers/begin"] = () => refused("Signing needs a secure connection.");
    await at.clock.pass(5000);
    expect(one.state().unprepared).toMatchObject({ says: "Signing needs a secure connection." });
    const before = at.sent.length;
    await at.clock.pass(60_000);
    expect(at.sent).toHaveLength(before);
    one.stop();
  });
  it("begins nothing any more once its sheet is gone", async () => {
    const { at, making: one } = await making();
    const slow = later<never>();
    at.passkey.create = async () => (await slow.say(), "not-given" as const);
    const asked = one.make("Ada");
    one.stop();
    slow.come(UNREACHED);
    await asked;
    await at.clock.pass(300_000);
    expect(bodies(at, "/signers/begin")).toHaveLength(1);
  });
  it("keeps the name over a reload until it is made", async () => {
    const { at, signers, making: one } = await making();
    one.write("Eve");
    expect(createMaking({ ...at, signers }).state().name).toBe("Eve");
    at.mac["/signers/add"] = () => answered(SIGNERS);
    await one.make("Eve");
    expect(at.kept.read()).toBeNull();
  });
});

describe("removing one", () => {
  const removing = async () => {
    const { at, signers } = await start(QUIET);
    const one = createRemoving({ ...at, signers, signer: LAPTOP.signer });
    one.start();
    await settled();
    return { at, signers, removing: one };
  };
  it("is asked for once the sheet is there, signed in the tap, and then read anew", async () => {
    const { at, signers, removing: one } = await removing();
    expect(bodies(at, "/signers/remove")).toEqual([{ signer: "k2" }]);
    expect(one.state().change?.state).toBe("working");
    await at.clock.pass(1000);
    expect(at.looks.at(-1)).toBe("/signers/removal?turn=t1");
    expect(one.state().change?.state).toBe("asks");
    const assert = vi.spyOn(at.passkey, "assert");
    at.mac["/signers/removal/sign"] = () => answered(REMOVED);
    at.mac["/signers"] = () => answered({ ...QUIET, keys: [PHONE] });
    const signing = one.sign();
    expect(assert).toHaveBeenCalledWith(ASKS.ask);
    await signing;
    await settled();
    expect(one.state().change?.state).toBe("done");
    expect(signers.state().data?.keys).toEqual([PHONE]);
    one.leave();
    expect(bodies(at, "/signers/removal/stop")).toEqual([]);
  });
  it("says no more than it has: nothing to weigh up, and no waking, since it looks by itself", async () => {
    const { removing: one } = await removing();
    expect(one.state().run).toEqual({ turn: LAPTOP.signer, locked: true });
    expect("wake" in one).toBe(false);
  });
  it("ends on the Mac with a step back, also one the Mac was still beginning", async () => {
    const { at, removing: one } = await removing();
    one.leave();
    await settled();
    expect(bodies(at, "/signers/removal/stop")).toEqual([{ turn: "t1" }]);
    const { at: other, signers } = await start(QUIET);
    const slow = later<typeof CHANGE>();
    other.mac["/signers/remove"] = slow.say;
    const two = createRemoving({ ...other, signers, signer: "k2" });
    two.start();
    await settled();
    two.leave();
    two.stop();
    slow.come(answered({ ...CHANGE, turn: "t7" }));
    await settled();
    expect(bodies(other, "/signers/removal/stop")).toEqual([{ turn: "t7" }]);
  });
  it("says why it was not begun, and begins again only when it is asked to", async () => {
    const { at, signers } = await start(QUIET);
    at.mac["/signers/remove"] = () => refused("Another device has to sign this, and there is none.");
    const one = createRemoving({ ...at, signers, signer: "k2" });
    one.start();
    await settled();
    expect(one.state()).toMatchObject({ run: null, why: { says: "Another device has to sign this, and there is none." } });
    await at.clock.pass(10_000);
    expect(bodies(at, "/signers/remove")).toHaveLength(1);
    at.mac["/signers/remove"] = () => answered(ASKS);
    one.again();
    await settled();
    expect(one.state()).toMatchObject({ why: null, change: { state: "asks" } });
  });
  it("that nobody confirmed was not begun, as far as anybody can sign it", async () => {
    const { at, signers } = await start(QUIET);
    at.mac["/signers/remove"] = () => UNREACHED;
    const one = createRemoving({ ...at, signers, signer: "k2" });
    one.start();
    await settled();
    expect(one.state()).toMatchObject({ run: null, why: { kind: "not-arrived" } });
  });
});
