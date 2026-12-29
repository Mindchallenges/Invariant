import { expect, it } from "vitest";
import type { Reader } from "../../../sdk/use-cases";
import { aHost, remembering } from "../../../../tests/a-host";
import { LISTS, SETTINGS, aMacWith, answered, settled } from "../tests/a-mac";
import { createListing } from "./listing";

it("reads the first project's, then the one that is picked, at once", async () => {
  const at = aMacWith(aHost(), SETTINGS.cap);
  const listing = createListing(at.reader, at.clock, null);
  listing.start();
  await settled();
  expect(listing.state().data?.project).toBe(LISTS.billing.project);
  at.mac.list = answered(LISTS.website);
  const { key } = LISTS.website.projects[1] ?? { key: "" };
  listing.show(key);
  listing.show(key);
  await settled();
  expect(listing.state().data?.project).toBe(key);
  expect(at.looks).toEqual(["/settings?", `/settings?${new URLSearchParams({ project: key }).toString()}`]);
  listing.stop();
});

it("never shows an answer about the project before", async () => {
  const at = aMacWith(aHost(), SETTINGS.cap);
  const waits: ((project: string) => void)[] = [];
  const reader = {
    read: (_route: unknown, asked?: { query?: Record<string, string> }) =>
      new Promise((done) =>
        waits.push(() => done(answered({ ...LISTS.billing, project: asked?.query?.["project"] ?? "first" }))),
      ),
  } as unknown as Reader;
  const listing = createListing(remembering(reader, at.clock), at.clock, null);
  listing.start();
  listing.show("second");
  waits[0]?.("");
  await settled();
  expect(listing.state().data).toBeNull();
  waits[1]?.("");
  await settled();
  expect(listing.state().data?.project).toBe("second");
  listing.stop();
});
