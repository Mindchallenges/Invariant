import { expect, it, vi } from "vitest";
import { aHost } from "../../../../tests/a-host";
import { DEVICES, LISTS, PERMISSIONS, SETTINGS, UNREACHED, aMacWith, answered, refused, settled } from "../tests/a-mac";
import { createChanging } from "./changing";
import { createDevices } from "./devices";
import { createListing } from "./listing";
import { createTrusting } from "./trusting";

/** What stands on a screen of the settings that was open before. */

const LATER = new Promise<never>(() => undefined);
const [FIRST, SECOND] = [LISTS.billing.project as string, LISTS.website.project as string];

async function listed() {
  const at = aMacWith(aHost(), SETTINGS.cap);
  const listing = createListing(at.reader, at.clock, FIRST);
  listing.start();
  await settled();
  await at.clock.pass(20_000);
  at.mac.list = answered(LISTS.website);
  listing.show(SECOND);
  await settled();
  return { at, listing };
}

it("a project that was looked at stands there at once when it is picked again, as old as it is, and never another's", async () => {
  const { at, listing } = await listed();
  await at.clock.pass(4000);
  at.mac.list = LATER as never;
  const asked = at.clock.now();
  listing.show(FIRST);
  expect(listing.state().data?.project).toBe(FIRST);
  // It was read every five seconds up to the pick of the other one.
  expect(listing.state().readAt).toBe(asked - 4000);
  listing.stop();
  const again = createListing(at.reader, at.clock, SECOND);
  expect(again.state().data?.project).toBe(SECOND);
});

it("a device's list is there at once and goes where the Mac refuses it", async () => {
  const at = aMacWith(aHost(), SETTINGS.cap);
  at.mac.devices = answered(DEVICES.some);
  const first = createDevices(at);
  first.start();
  await settled();
  first.stop();
  at.mac.devices = refused("No.", 409);
  const again = createDevices(at);
  expect(again.state().data).toEqual(DEVICES.some);
  again.start();
  await settled();
  expect(again.state()).toMatchObject({ data: null, problem: { kind: "refused" } });
  again.stop();
});

it("a permission that was taken back stays away where the next read gets no answer", async () => {
  const at = aMacWith(aHost(), SETTINGS.cap);
  at.mac.devices = answered(DEVICES.some);
  const devices = createDevices(at);
  devices.start();
  await settled();
  at.mac.permission = () => answered(PERMISSIONS.newest);
  devices.ask(PERMISSIONS.newest.permission.id);
  await settled();
  const left = DEVICES["one-taken-back"];
  at.mac.takeBack = () => answered(left);
  at.mac.devices = UNREACHED;
  await devices.takeBack();
  expect(devices.state().data).toEqual(left);
  await at.clock.pass(5000);
  expect(devices.state()).toMatchObject({ data: left, problem: { kind: "unreached" } });
  devices.stop();
});

it("trusting one more is asked about without emptying what other screens are drawn from: a plan writes nothing", async () => {
  const at = aMacWith(aHost(), SETTINGS.cap);
  const send = vi.spyOn(at.sender, "send");
  const trusting = createTrusting({ ...at, onChanged: () => undefined });
  trusting.start();
  await settled();
  expect(send.mock.calls.map(([{ path }, , sending]) => [path, sending?.changes])).toEqual([["/api/v1/devices/plan", []]]);
  trusting.stop();
});

it("a setting is there at once, and a pick on it is asked about: the Mac makes the plan", async () => {
  const at = aMacWith(aHost(), SETTINGS.cap);
  const { project, key } = SETTINGS.cap;
  const make = () => createChanging({ ...at, project, key, onChanged: () => undefined });
  const first = make();
  first.start();
  await settled();
  first.stop();
  at.mac.setting = LATER as never;
  const again = make();
  expect(again.state().data).toEqual(SETTINGS.cap);
  const send = vi.spyOn(at.sender, "send");
  again.start();
  again.pick("60");
  await settled();
  expect(at.sent.map(({ to }) => to)).toEqual(["plan"]);
  // It writes nothing, so no other screen is emptied by it.
  expect(send.mock.lastCall?.[2]).toMatchObject({ changes: [] });
  again.stop();
});
