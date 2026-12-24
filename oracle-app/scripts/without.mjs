// The app without some of its plug-ins, or without any: the proof that a
// feature can be taken out (ADR-045 D14, D15).
//
//   node oracle-app/scripts/run.mjs without oracle-queues   without that one
//   node oracle-app/scripts/run.mjs without --all           without any
//   ... --tests                                             and its tests run too
//
// It builds a copy in which the plug-in's folder is gone, so an import that
// still reaches for it fails, and touches neither the app nor the built files.
import { cpSync, mkdirSync, rmSync } from "node:fs";
import { dirname, join } from "node:path";
import { build } from "./build.mjs";
import { isNoSource } from "./digest.mjs";
import { filesUnder } from "./lib/files.mjs";
import { placesOf } from "./lib/places.mjs";
import { folderOf, installedIn, main as writeRegistry } from "./registry.mjs";

/**
 * The copy stands inside the app, so it finds the app's packages, and under
 * `out`, which git, the digest and the checks all leave alone.
 */
const COPY = "out/without/app";
const BUILT = "out/without/built";

/** The app's sources with their tests, which the digest leaves out. */
const isNoPart = (path) => path !== "tests" && !/\.test\.tsx?$/.test(path) && isNoSource(path);

/** Takes the plug-ins out of a copy of the app: their folders and their lines. */
export function copyWithout(gone, places) {
  const installed = installedIn(places);
  const unknown = gone.filter((id) => !installed.includes(id));
  if (unknown.length > 0) throw new Error(`no plug-in of the app: ${unknown.join(", ")}`);
  const copy = placesOf(join(places.app, COPY), join(places.app, BUILT));
  rmSync(dirname(copy.app), { recursive: true, force: true });
  for (const path of filesUnder(places.app, isNoPart)) {
    mkdirSync(dirname(join(copy.app, path)), { recursive: true });
    cpSync(join(places.app, path), join(copy.app, path));
  }
  for (const id of gone) rmSync(join(copy.app, "src/plugins", folderOf(id)), { recursive: true });
  writeRegistry(installed.filter((id) => !gone.includes(id)), copy);
  return copy;
}

/**
 * @param {string[]} argv
 * @param {import("./lib/places.mjs").Places} places
 * @param {import("./lib/tools.mjs").Run} [run]
 */
export function main(argv, places, run = undefined) {
  const gone = argv.includes("--all")
    ? installedIn(places)
    : argv.filter((word) => !word.startsWith("--"));
  if (gone.length === 0 && !argv.includes("--all")) throw new Error("name a plug-in, or --all");
  const copy = copyWithout(gone, places);
  const { pages, plugins } = build(copy, run, { tests: argv.includes("--tests") });
  return { pages: Object.keys(pages), plugins };
}
