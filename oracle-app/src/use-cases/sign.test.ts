import { describe, expect, it, vi } from "vitest";
import { type Answer, answered, failed } from "../entities/answer";
import type { Assertion, PasskeyFault, Signed } from "../entities/passkey";
import { createBusy } from "./busy";
import { createPlaces } from "./places";
import { createSigning } from "./sign";

const ask = { request: "r1", challenge: "Yw", keys: ["aw"], rp_id: "mac.example" };
const assertion: Assertion = { key_id: "aw", authenticator_data: "YQ", client_data_json: "Yg", signature: "cw" };

describe("signing", () => {
  const make = (given: Assertion | PasskeyFault | Error, answer: Answer<string> = answered("written"), can = true) => {
    const busy = createBusy();
    const send = vi.fn(async (_signed: Signed) => answer);
    const assert = vi.fn(async () => {
      if (given instanceof Error) throw given;
      return given;
    });
    return { assert, busy, send, signing: createSigning({ passkey: { can: () => can, assert }, busy, send }) };
  };

  it("asks the passkey in the tap itself, before anything is waited for", () => {
    const { assert, busy, signing } = make(assertion);
    void signing.sign(ask);
    expect(assert).toHaveBeenCalledWith(ask);
    expect([signing.state().step, busy.held()]).toEqual(["asking", true]);
  });
  it("sends what it was given, with the request it is for, and once", async () => {
    const { assert, busy, send, signing } = make(assertion);
    const steps: string[] = [];
    signing.watch(() => steps.push(signing.state().step));
    await Promise.all([signing.sign(ask), signing.sign(ask)]);
    await signing.sign(ask);
    expect(assert).toHaveBeenCalledTimes(1);
    expect(send.mock.calls).toEqual([[{ request: "r1", ...assertion }]]);
    expect(signing.state()).toEqual({ step: "signed", data: "written" });
    expect([steps, busy.held()]).toEqual([["asking", "sending", "signed"], false]);
  });
  it.each([
    ["not given", "not-given" as const, "not-given"],
    ["a browser that breaks", new Error("no"), "failed"],
  ])("sends nothing without an assertion: %s", async (_name, given, kind) => {
    const { busy, send, signing } = make(given);
    await signing.sign(ask);
    expect(signing.state()).toEqual({ step: "not-signed", why: { kind } });
    expect([send.mock.calls, busy.held()]).toEqual([[], false]);
  });
  it("does not ask where there is no passkey to ask", async () => {
    const { assert, signing } = make(assertion, answered("written"), false);
    await signing.sign(ask);
    expect(signing.state()).toEqual({ step: "not-signed", why: { kind: "unavailable" } });
    expect(assert).not.toHaveBeenCalled();
  });
  it("may be tried again after a refusal", async () => {
    const no = { kind: "refused" as const, says: "It ended.", status: 409 };
    const { assert, signing } = make(assertion, failed(no));
    await signing.sign(ask);
    expect(signing.state()).toEqual({ step: "not-signed", why: no });
    await signing.sign(ask);
    expect(assert).toHaveBeenCalledTimes(2);
  });
});

describe("a few places for many", () => {
  const guests = (count: number, most = 2) => {
    const places = createPlaces(most);
    const has = new Map<number, boolean>();
    const all = Array.from({ length: count }, (_none, at) => places.enter((mine) => has.set(at, mine)));
    const seated = () => [...has].filter(([, mine]) => mine).map(([at]) => at).sort();
    return { all, seated };
  };
  it("are given to who is near, in turn, and never more than there are", () => {
    const { all, seated } = guests(4);
    all[0]?.want(true);
    all[1]?.want(true);
    all[2]?.want(true);
    expect(seated()).toEqual([0, 1]);
    all[0]?.want(false);
    expect(seated()).toEqual([1, 2]);
  });
  it("stay with who went away until somebody needs one", () => {
    const { all, seated } = guests(3);
    all[0]?.want(true);
    all[0]?.want(false);
    all[1]?.want(true);
    expect(seated()).toEqual([0, 1]);
    all[0]?.want(true);
    all[1]?.want(false);
    all[2]?.want(true);
    expect(seated()).toEqual([0, 2]);
  });
  it("are free again when somebody leaves, waiting or not", () => {
    const { all, seated } = guests(4, 1);
    for (const one of all) one.want(true);
    all[1]?.leave();
    all[0]?.leave();
    expect(seated().at(-1)).toBe(2);
    all[2]?.leave();
    expect(seated().at(-1)).toBe(3);
  });
});
