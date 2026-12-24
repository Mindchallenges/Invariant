// The build: generate, check the types, export, write each page's policy and
// the record, and put the result into the package in place of what is there.
import { cpSync, existsSync, mkdirSync, rmSync, writeFileSync } from "node:fs";
import { dirname, join } from "node:path";
import { digestOf } from "./digest.mjs";
import { writeFrame } from "./frame.mjs";
import { generate } from "./generate.mjs";
import { steadyJson } from "./lib/files.mjs";
import { RECORD, recordOf } from "./lib/record.mjs";
import { runTool } from "./lib/tools.mjs";
import { installedIn } from "./registry.mjs";

/** Next.js writes the page nobody asked for three times. One is served. */
const TWICE = ["404", "_not-found"];

/**
 * @param {import("./lib/places.mjs").Places} places
 * @param {import("./lib/tools.mjs").Run} run
 */
export function build(places, run = runTool, { tests = false } = {}) {
  const { app, target } = places;
  const exported = join(app, "out");
  // Leftovers of an earlier export would change the bytes of this one.
  for (const old of [".next", "out"]) rmSync(join(app, old), { recursive: true, force: true });
  const digest = generate(places);
  for (const tool of tests ? ["types", "tests", "export"] : ["types", "export"]) {
    const status = run(tool, places);
    if (status !== 0) throw new Error(`the build stops: ${tool} ended with ${status}`);
  }
  if (!existsSync(exported)) throw new Error("the export wrote nothing");
  if (digestOf(places) !== digest) throw new Error("the build changed its own source: look at git diff");
  for (const twice of TWICE) rmSync(join(exported, twice), { recursive: true, force: true });
  const framed = [writeFrame(places, exported)];
  const record = recordOf(exported, { digest, plugins: installedIn(places), framed });
  writeFileSync(join(exported, RECORD), steadyJson(record));
  rmSync(target, { recursive: true, force: true });
  mkdirSync(dirname(target), { recursive: true });
  cpSync(exported, target, { recursive: true });
  return record;
}
