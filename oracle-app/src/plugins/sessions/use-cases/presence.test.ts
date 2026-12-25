import { expect, it } from "vitest";
import { createHandClock, settled } from "../../../../tests/hand-clock";
import { aPage } from "../tests/a-task";
import { createPresence } from "./presence";

function open(isSeen = true) {
  const [page, clock] = [aPage(isSeen), createHandClock()];
  const presence = createPresence({ sight: page.sight, clock });
  const said: string[] = [];
  const leave = presence.watch({ left: () => said.push("left"), letGo: () => said.push(`let go ${String(presence.isBare())}`), back: () => said.push("back") });
  presence.watch({ letGo: () => said.push("other") });
  presence.start();
  return { ...page, clock, presence, said, leave };
}

it("says when nobody looks, lets all go after a minute and once, and says when somebody is back", async () => {
  const at = open();
  at.looked(false);
  at.looked(false);
  await at.clock.pass(59_999);
  expect([at.said, at.presence.isHere(), at.presence.isBare(), at.presence.times()]).toEqual([["left"], false, false, 0]);
  await at.clock.pass(1);
  expect([at.presence.isBare(), at.presence.times()]).toEqual([true, 1]);
  await at.clock.pass(600_000);
  at.looked(true);
  expect(at.said).toEqual(["left", "let go true", "other", "back"]);
  expect([at.presence.isHere(), at.presence.isBare(), at.presence.times()]).toEqual([true, false, 1]);
});

it("lets nothing go for less than a minute, and all where the browser stood still meanwhile", async () => {
  const at = open();
  at.looked(false);
  await at.clock.pass(30_000);
  at.looked(true);
  await at.clock.pass(60_000);
  expect(at.said).toEqual(["left", "back"]);
  const { now } = at.clock;
  at.looked(false);
  at.clock.now = () => now() + 61_000;
  at.looked(true);
  expect(at.said.slice(2)).toEqual(["left", "let go true", "other", "back"]);
});

it("keeps who waits until somebody looks or the screen is left", async () => {
  const at = open();
  let came = 0;
  const wait = () => void at.presence.here().then(() => (came += 1));
  wait();
  await settled();
  expect(came).toBe(1);
  at.looked(false);
  wait();
  await settled();
  expect(came).toBe(1);
  at.looked(true);
  await settled();
  expect(came).toBe(2);
  at.looked(false);
  wait();
  at.presence.stop();
  await settled();
  expect([came, at.listening()]).toEqual([3, 0]);
  await at.clock.pass(60_000);
  expect(at.presence.times()).toBe(0);
});

it("knows of a page that was opened where nobody saw it, and tells nobody who has left", async () => {
  const at = open(false);
  expect(at.presence.isHere()).toBe(false);
  at.leave();
  await at.clock.pass(60_000);
  expect(at.said).toEqual(["left", "other"]);
});
