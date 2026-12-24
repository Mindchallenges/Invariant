import { describe, expect, it } from "vitest";
import { LAPTOP, PHONE, TABLET } from "../tests/a-desk";
import { NOTHING, draftOf, isTouched, saidIn, textOf, written } from "./draft";
import { heldHere, holdersOf, newcomerIn, oneName } from "./keys";

describe("what is typed", () => {
  it("is one note and one text a way, and comes back out of what was kept", () => {
    const draft = written(written(NOTHING, null, "Not now."), "file", " Only here. ");
    expect(draft).toEqual({ note: "Not now.", more: { file: " Only here. " } });
    expect(draftOf(textOf(draft))).toEqual(draft);
    expect([saidIn(draft, null), saidIn(draft, "file"), saidIn(draft, "warn")]).toEqual(["Not now.", "Only here.", null]);
  });
  it("is nothing to keep once it is empty again", () => {
    expect([isTouched(NOTHING), textOf(NOTHING)]).toEqual([false, null]);
    const emptied = written(written(NOTHING, "file", "a"), "file", "");
    expect([isTouched(emptied), textOf(emptied)]).toEqual([false, null]);
    expect(isTouched(written(NOTHING, "file", "a"))).toBe(true);
  });
  it.each([null, "{", "[]", '"a"', "null", '{"note":3}'])("begins anew where nothing readable was kept: %s", (text) => {
    expect(draftOf(text)).toEqual(NOTHING);
  });
});

describe("the passkeys", () => {
  const eve = { ...PHONE, signer: "k9", name: "Eve", here: false };
  it("stand by who signs with them, in their order", () => {
    expect(holdersOf([PHONE, eve, LAPTOP]).map(({ name, keys }) => [name, keys.map((key) => key.signer)])).toEqual([
      ["Ada", ["k1", "k2"]],
      ["Eve", ["k9"]],
    ]);
  });
  it("fill in a name only where there is one", () => {
    expect([oneName([PHONE, LAPTOP]), oneName([PHONE, eve]), oneName([])]).toEqual(["Ada", "", ""]);
  });
  it("say whether this device holds another than the one to be removed", () => {
    expect([heldHere([PHONE, LAPTOP], "k2"), heldHere([PHONE, LAPTOP], "k1")]).toEqual([true, false]);
  });
  it("tell the new one from those that waited before", () => {
    const newer = { ...TABLET, pending: "p2", at: TABLET.at + 9 };
    expect(newcomerIn([newer, TABLET], [])).toBe(newer);
    expect(newcomerIn([newer, TABLET], ["p2"])).toBe(TABLET);
    expect(newcomerIn([TABLET], ["p1"])).toBeNull();
  });
});
