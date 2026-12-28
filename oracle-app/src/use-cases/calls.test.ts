import { expect, it, vi } from "vitest";
import { createBusy } from "./busy";
import { type Call, createCalls } from "./calls";

const SCREENS = ["", "task", "signoff"];

const HERE = { screen: "task", query: { key: "a" } };

function calls({ typing = false } = {}) {
  const busy = createBusy();
  const page = { typing: () => typing };
  const go = vi.fn();
  return { busy, page, go, calls: createCalls({ busy, page, screens: SCREENS, at: () => HERE, go }) };
}

it("goes to the screen a notice names, with what it is to show", () => {
  const { calls: one, go } = calls();
  one.came("/signoff/?id=0a");
  one.came("/");
  expect(go.mock.calls).toEqual([["signoff", { id: "0a" }], ["", {}]]);
  expect(one.state()).toBeNull();
});

it.each([
  ["today's page", "/old?open=detail"],
  ["another origin's look-alike", "//example.org/task/"],
  ["another origin with a screen's name", "//task/?key=b"],
  ["a screen this app was built without", "/leftovers/"],
  ["something that only begins like it", "/apple/task/"],
  ["the screen that is open", "/task/?key=a"],
  ["no address at all", ""],
])("stays where it is for %s", (_what, address) => {
  const { calls: one, go } = calls();
  one.came(address);
  expect([go.mock.calls, one.state()]).toEqual([[], null]);
});

it("stays while something is signed or typed, and keeps what asks until it is opened or put away", () => {
  const { calls: one, go, busy } = calls();
  const release = busy.hold();
  one.came("/task/?key=b");
  one.came("/signoff/?id=0a");
  expect(go).not.toHaveBeenCalled();
  expect(one.state()).toEqual({ screen: "signoff", query: { id: "0a" } });
  release();
  one.open();
  expect([go.mock.calls, one.state()]).toEqual([[["signoff", { id: "0a" }]], null]);
  one.open();
  expect(go).toHaveBeenCalledOnce();

  const typed = calls({ typing: true });
  typed.calls.came("/task/?key=b");
  expect(typed.calls.state()).toEqual({ screen: "task", query: { key: "b" } });
  typed.calls.forget();
  expect([typed.go.mock.calls, typed.calls.state()]).toEqual([[], null]);
});

it("has nothing left to say once its screen was opened in another way", () => {
  let at: Call = { screen: "", query: {} };
  const go = vi.fn();
  const one = createCalls({ busy: createBusy(), page: { typing: () => true }, screens: SCREENS, at: () => at, go });
  one.came("/task/?key=b");
  one.moved();
  expect(one.state()).not.toBeNull();
  at = { screen: "task", query: { key: "b" } };
  one.moved();
  expect(one.state()).toBeNull();
});
